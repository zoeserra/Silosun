import glob
from pathlib import Path

import pandas as pd

from config.parametres import (
    CLES_DEDUPLICATION,
    COMPRESSION_SORTIE,
    DOSSIER_HISTORIQUE,
    DOSSIER_JOURNALIER, SEUIL_OBSOLESCENCE_HEURES_DEFAUT,
)
from src.filtrage_gps import chargerReferentielStatique, filtrerEtJoindreGps

"""
Nettoyage, enrichissement temporel et déduplication des données dynamiques.

Convertit `horodatage` et `date_collecte` en dates exploitables, ajoute
`heure` et `jour_semaine` (0 à 4 en semaine, 5 à 6 le week-end) et supprime
les doublons pour éviter de fausser les analyses.
"""


def normaliserStatutsIrve(dfDynamique: pd.DataFrame) -> pd.DataFrame:
    dfPropre = dfDynamique.copy()

    for c in ("etat_pdc", "occupation_pdc"):
        if c in dfPropre.columns:
            dfPropre[c] = ((dfPropre[c]
                            .fillna("inconnu")
                            .astype(str)
                            .str.strip()
                            .str.lower())
                           .replace({"": "inconnu", "nan": "inconnu", "null": "inconnu", "none": "inconnu"}))

    return dfPropre


def enrichirColonnesTemporelles(dfDynamique: pd.DataFrame, seuilObsolescenceHeures: float = SEUIL_OBSOLESCENCE_HEURES_DEFAUT,) -> pd.DataFrame:
    dfTemporel = dfDynamique.copy()

    if "date_collecte" in dfTemporel.columns:
        dfTemporel["date_collecte"] = pd.to_datetime(dfTemporel["date_collecte"],
                                                     errors="coerce")  # coerce : toute valeur ne pouvant pas être convertie sera transformée en valeur manquante

    if "horodatage" in dfTemporel.columns:
        dfTemporel["horodatage"] = pd.to_datetime(dfTemporel["horodatage"], errors="coerce", utc=True).dt.tz_convert(
            "Europe/Paris").dt.tz_localize(None)
    else:
        dfTemporel["horodatage"] = pd.NaT

    if "date_collecte" in dfTemporel.columns:
        dfTemporel["horodatage"] = dfTemporel["horodatage"].fillna(dfTemporel["date_collecte"])

    dfTemporel["date_jour"] = dfTemporel["horodatage"].dt.date
    dfTemporel["heure"] = dfTemporel["horodatage"].dt.hour
    dfTemporel["jour_semaine"] = dfTemporel["horodatage"].dt.dayofweek
    dfTemporel["est_weekend"] = dfTemporel["jour_semaine"] >= 5

    ecartTemporel = dfTemporel["date_collecte"] - dfTemporel["horodatage"]
    dfTemporel["anciennete_horodatage_heures"] = (
            ecartTemporel.dt.total_seconds() / 3600.0
    ).round(2)

    dfTemporel["horodatage_obsolete"] = (
            dfTemporel["anciennete_horodatage_heures"].isna()
            | (dfTemporel["anciennete_horodatage_heures"] > seuilObsolescenceHeures)
    )

    return dfTemporel


def dedupliquerObservations(dfDynamique: pd.DataFrame, clesDeduplication: list[str] = CLES_DEDUPLICATION,) -> pd.DataFrame:
    dfDedup = dfDynamique.copy()

    if "date_collecte" in dfDedup.columns:
        dfDedup = dfDedup.sort_values("date_collecte", ascending=True)

    clesExistantes = [col for col in clesDeduplication if col in dfDedup.columns]
    if clesExistantes:
        dfDedup = dfDedup.drop_duplicates(subset=clesExistantes, keep="last")

    return dfDedup.reset_index(drop=True)


def nettoyerDonneesDynamiques(dfDynamique: pd.DataFrame) -> pd.DataFrame:
    if dfDynamique.empty:
        return dfDynamique.copy()

    dfNettoye = normaliserStatutsIrve(dfDynamique)
    dfNettoye = enrichirColonnesTemporelles(dfNettoye)
    dfNettoye = dedupliquerObservations(dfNettoye)
    return dfNettoye


def fusionEtNettoyage(dossierHistorique: Path | str = DOSSIER_HISTORIQUE, dossierJournalier: Path | str = DOSSIER_JOURNALIER,) -> pd.DataFrame | None:
    print("\n=== ÉTAPE 2 : Filtrage DC, fusion et nettoyage ===")
    listeFichiers = sorted(glob.glob(str(Path(dossierHistorique) / "*.csv.gz")))
    if not listeFichiers:
        print("Aucun fichier trouvé dans le dossier historique.")
        return None

    dfReferentielDc = chargerReferentielStatique()
    dataframesFiltres = []

    for cheminFichier in listeFichiers:
        dfSnapshot = pd.read_csv(cheminFichier, compression="gzip", low_memory=False)
        dfDc = filtrerEtJoindreGps(dfSnapshot, dfReferentielDc)
        dataframesFiltres.append(dfDc)

    dfGlobal = pd.concat(dataframesFiltres, ignore_index=True)
    dfGlobal = nettoyerDonneesDynamiques(dfGlobal)

    cheminDossierSortie = Path(dossierJournalier)
    cheminDossierSortie.mkdir(parents=True, exist_ok=True)
    cheminSortie = cheminDossierSortie / "fusion_journaliere_propre.csv.gz"

    dfGlobal.to_csv(
        cheminSortie,
        index=False,
        encoding="utf-8",
        compression=COMPRESSION_SORTIE,
    )
    print(
        f"Fusion et nettoyage terminés : {len(dfGlobal)} lignes DC enregistrées dans {cheminSortie}."
    )
    return dfGlobal


if __name__ == "__main__":
    fusionEtNettoyage()
