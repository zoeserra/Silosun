from pathlib import Path
"""
Paramètres centralisés du pipeline IRVE (Projet Silosun).

Contient les chemins des dossiers, le seuil de filtrage des bornes hors AC,
les colonnes conservées et les règles de déduplication, afin d'éviter de les
dupliquer dans les différents scripts.
"""

# Racine du projet (calculée automatiquement depuis config/parametres.py)
RACINE_PROJET: Path = Path(__file__).resolve().parent.parent

# Dossiers de travail
DOSSIER_HISTORIQUE: Path = RACINE_PROJET / "historique"
DOSSIER_JOURNALIER: Path = RACINE_PROJET / "journalier"
DOSSIER_REFERENTIEL: Path = RACINE_PROJET / "referentiel"

# Référentiel statique IRVE et fichier de suivi
CHEMIN_REFERENTIEL_STATIQUE: Path = DOSSIER_REFERENTIEL / "bornes_dc_statique.parquet"
FICHIER_SUIVI_TRAITES: Path = DOSSIER_JOURNALIER / ".fichiers_traites.txt"

# Périmètre métier : exclusion des bornes AC (on conserve la recharge rapide / DC)
PUISSANCE_MIN_KW: float = 22.0
EXCLURE_BORNES_AC: bool = True
SEUIL_OBSOLESCENCE_HEURES_DEFAUT = 24.0 * 30

# Colonnes conservées dans les données dynamiques et le référentiel statique
COLONNES_DYNAMIQUES: list[str] = [
    "id_pdc_itinerance",
    "etat_pdc",
    "occupation_pdc",
    "horodatage",
    "date_collecte",
]

COLONNES_REFERENTIEL: list[str] = [
    "id_pdc_itinerance",
    "puissance_nominale",
    "coordonneesXY",
    "nom_operateur",
    "implantation_station",
    "consolidated_code_postal",
    "consolidated_commune",
]

# Clés de déduplication des observations dynamiques
CLES_DEDUPLICATION: list[str] = [
    "id_pdc_itinerance",
    "horodatage",
    "date_collecte",
]

# Paramètres d'extraction (10 minutes) et de traitement journalier
INTERVALLE_EXTRACTION_MINUTES: int = 10
COMPRESSION_SORTIE: str = "gzip"
SUPPRIMER_BRUTS_APRES_FUSION: bool = False
INCLURE_JOUR_EN_COURS: bool = False

# Créneaux d'heures de pointe (0h à 23h) pour l'analyse de tension
HEURES_POINTE: list[int] = [8, 9, 12, 13, 17, 18, 19]

import os

# URL de la source dynamique IRVE
URL_API_DYNAMIQUE: str = os.getenv(
    "URL_API_DYNAMIQUE",
    "https://www.data.gouv.fr/api/1/datasets/r/89185b1f-f958-4c5b-9282-399a66ecee97",
)
