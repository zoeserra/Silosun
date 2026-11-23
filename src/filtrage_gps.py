from pathlib import Path
import re
import numpy as np
import pandas as pd

from config.parametres import (
    CHEMIN_REFERENTIEL_STATIQUE,
    EXCLURE_BORNES_AC,
    PUISSANCE_MIN_KW,
)

"""
Filtrage hors bornes AC et rattachement des coordonnées GPS.

Charge le référentiel statique IRVE (bornes non-AC), filtre les snapshots
dynamiques sur `id_pdc_itinerance`, associe les coordonnées GPS et fournit
les fonctions de recherche/proximité autour d'un point GPS.
"""

def extraireLatLonDepuisXY(df: pd.DataFrame) -> pd.DataFrame:
    if "latitude" in df.columns and "longitude" in df.columns:
        return df
    if "coordonneesXY" not in df.columns:
        return df

    longitudes: list[float] = []
    latitudes: list[float] = []

    for values in df["coordonneesXY"]:

