import os
from pathlib import Path

os.environ["TZ"] = "Europe/Paris"

from datetime import datetime
from io import StringIO
import tempfile
import time
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from config.parametres import (
    COLONNES_DYNAMIQUES,
    COMPRESSION_SORTIE,
    DOSSIER_HISTORIQUE,
    URL_API_DYNAMIQUE
)

"""
Collecte des données dynamiques IRVE toutes les 10 minutes.

Interroge la source IRVE avec gestion des erreurs et des retries, écrit les
résultats en streaming et enregistre un fichier compressé (.csv.gz) horodaté
dans le dossier `historique/`.
"""

def creerSessionRobuste(nombreRetries: int = 5, facteurBackoff: float = 2.0) -> requests.Session:
    sessionHttp = requests.Session()
    strategieRetry = Retry(
        total=nombreRetries,
        connect=nombreRetries,
        read=nombreRetries,
        status=nombreRetries,
        backoff_factor=facteurBackoff,  # 2s, 4s, 8s, 16s, 32s
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adaptateurHttp = HTTPAdapter(max_retries=strategieRetry)
    sessionHttp.mount("https://", adaptateurHttp)
    sessionHttp.mount("http://", adaptateurHttp)
    sessionHttp.headers.update({"User-Agent": "Mozilla/5.0 (compatible; Silosun-IRVE-Bot/1.0)"})
    return sessionHttp


def telechargerTexteAvecReprise(
        urlSource: str,
        tentativesExternes: int = 4,
        delaiTimeout: tuple[int, int] = (15, 120),
) -> str:
    """
    Télécharge le contenu texte d'une URL avec retries automatiques et streaming
    pour éviter les coupures SSL/TCP (ConnectionResetError 104) et les fichiers tronqués.
    """
    derniereErreur = None
    for numeroEssai in range(1, tentativesExternes + 1):
        sessionHttp = creerSessionRobuste()
        cheminTemporaire = None
        try:
            with sessionHttp.get(
                    urlSource, stream=True, timeout=delaiTimeout
            ) as reponseHttp:
                reponseHttp.raise_for_status()

                with tempfile.NamedTemporaryFile(
                        mode="w", encoding="utf-8", delete=False
                ) as fichierTemporaire:
                    cheminTemporaire = fichierTemporaire.name
                    for blocTexte in reponseHttp.iter_content(
                            chunk_size=1024 * 256, decode_unicode=True
                    ):
                        if blocTexte:
                            fichierTemporaire.write(blocTexte)

            with open(cheminTemporaire, "r", encoding="utf-8") as fichierLu:
                return fichierLu.read()

        except (
                requests.exceptions.ConnectionError,
                requests.exceptions.Timeout,
                requests.exceptions.HTTPError,
                requests.exceptions.ChunkedEncodingError,
        ) as erreurTelechargement:
            derniereErreur = erreurTelechargement
            tempsPause = 5 * numeroEssai
            print(
                f"[Tentative {numeroEssai}/{tentativesExternes}] Échec de téléchargement : "
                f"{erreurTelechargement}. Nouvelle tentative dans {tempsPause}s..."
            )
            time.sleep(tempsPause)
        finally:
            sessionHttp.close()
            if cheminTemporaire and os.path.exists(cheminTemporaire):
                try:
                    os.remove(cheminTemporaire)
                except OSError:
                    pass

    if derniereErreur is not None:
        raise derniereErreur
    raise RuntimeError(
        f"Échec du téléchargement après {tentativesExternes} tentatives sur {urlSource}"
    )


def collecterSnapshotIrve() -> Path:
    dateHeureCollecte = datetime.now()
    print(f"[{dateHeureCollecte}] Récupération des données dynamiques IRVE...")

    try:
        # 1. Téléchargement du CSV dynamique via l'API
        contenuCsv = telechargerTexteAvecReprise(URL_API_DYNAMIQUE)

        dfDynamique = pd.read_csv(StringIO(contenuCsv), low_memory=False)
        dfDynamique["date_collecte"] = dateHeureCollecte

        # Nettoyage du fichier : sélection des colonnes utiles
        colonnesExistantes = [
            colonne for colonne in COLONNES_DYNAMIQUES if colonne in dfDynamique.columns
        ]
        dfDynamique = dfDynamique[colonnesExistantes]

        # Suppression des lignes sans identifiant de point de charge
        dfDynamique = dfDynamique.dropna(subset=["id_pdc_itinerance"])

        # 2. Sauvegarde du snapshot compressé dans historique/
        dossierHistorique = Path(DOSSIER_HISTORIQUE)
        dossierHistorique.mkdir(parents=True, exist_ok=True)
        horodatageFichier = dateHeureCollecte.strftime("%Y-%m-%d_%H-%M-%S")
        cheminSortie = dossierHistorique / f"irve_{horodatageFichier}.csv.gz"

        dfDynamique.to_csv(
            cheminSortie,
            index=False,
            encoding="utf-8",
            compression=COMPRESSION_SORTIE,
        )
        print(
            f"-> Snapshot historique enregistré : {cheminSortie} ({len(dfDynamique)} lignes)"
        )
        return cheminSortie

    except Exception as erreurGlobale:
        print(f"Erreur lors de la récupération : {erreurGlobale}")
        raise

if __name__ == "__main__":
    collecterSnapshotIrve()