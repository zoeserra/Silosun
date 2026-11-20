import os
os.environ["TZ"] = "Europe/Paris"

from datetime import datetime
from io import StringIO
import tempfile
import time
import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# Force le script à travailler dans son propre dossier, peu importe d'où il est lancé
# os.chdir('/Users/Zoe/Desktop/Centrale_2/3A/Projet_Silosun')

URL_API_DYNAMIQUE = "https://www.data.gouv.fr/api/1/datasets/r/89185b1f-f958-4c5b-9282-399a66ecee97"

def creer_session_robuste(retries: int = 5, backoff_factor: float = 2.0) -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        status=retries,
        backoff_factor=backoff_factor,  # 2s, 4s, 8s, 16s, 32s
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (compatible; Silosun-IRVE-Bot/1.0)"
    })
    return session

def telecharger_texte_avec_reprise(
    url: str,
    tentatives_externes: int = 4,
    timeout: tuple[int, int] = (15, 120),
) -> str:
    """
    Télécharge le contenu texte d'une URL avec retries automatiques et streaming
    pour éviter les coupures SSL/TCP (ConnectionResetError 104) et les fichiers tronqués.
    """
    dernier_err = None
    for essai in range(1, tentatives_externes + 1):
        session = creer_session_robuste()
        tmp_path = None
        try:
            with session.get(url, stream=True, timeout=timeout) as response:
                response.raise_for_status()

                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False) as tmp_file:
                    tmp_path = tmp_file.name
                    for chunk in response.iter_content(chunk_size=1024 * 256, decode_unicode=True):
                        if chunk:
                            tmp_file.write(chunk)

            with open(tmp_path, "r", encoding="utf-8") as f:
                return f.read()

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.HTTPError,
            requests.exceptions.ChunkedEncodingError,
        ) as e:
            dernier_err = e
            pause = 5 * essai
            print(
                f"[Tentative {essai}/{tentatives_externes}] Échec de téléchargement : {e}. "
                f"Nouvelle tentative dans {pause}s..."
            )
            time.sleep(pause)
        finally:
            session.close()
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    if dernier_err is not None:
        raise dernier_err
    raise RuntimeError(f"Échec du téléchargement après {tentatives_externes} tentatives sur {url}")

def collecter_et_fusionner():
    maintenant = datetime.now()
    print(f"[{maintenant}] Récupération des données dynamiques IRVE...")

    try:
        # 1. Téléchargement du CSV dynamique via l'API
        contenu_csv = telecharger_texte_avec_reprise(URL_API_DYNAMIQUE)

        df_dynamique = pd.read_csv(StringIO(contenu_csv), low_memory=False)
        df_dynamique["date_collecte"] = maintenant

        # Nettoyage du fichier : selection des colonnes utiles
        colonnes_utiles = [
            'id_pdc_itinerance', 'etat_pdc', 'occupation_pdc', 
            'horodatage', 'date_collecte'
        ]
        colonnes_existantes = [c for c in colonnes_utiles if c in df_dynamique.columns]
        df_dynamique = df_dynamique[colonnes_existantes]
        
        # Supression des lignes sans identifiant de point de charge
        df_dynamique = df_dynamique.dropna(subset=['id_pdc_itinerance'])

        # 2. Sauvegarde du snapshot compressé
        os.makedirs("historique", exist_ok=True)
        timestamp_str = maintenant.strftime('%Y-%m-%d_%H-%M-%S')
        fichier_historique_horaire = f"historique/irve_{timestamp_str}.csv.gz"
            
        df_dynamique.to_csv(
            fichier_historique_horaire, index=False, encoding="utf-8", compression="gzip"
        )
        print(f"-> Snapshot historique enregistré : {fichier_historique_horaire} ({len(df_dynamique)} lignes)")

    except Exception as e:
        print(f"Erreur lors de la récupération : {e}")
        raise e  # Important pour que GitHub Actions détecte si la collecte échoue

if __name__ == "__main__":
    collecter_et_fusionner()