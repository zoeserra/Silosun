from pathlib import Path
import re
import numpy as np
import pandas as pd

from config.parametres import (
    CHEMIN_REFERENTIEL_STATIQUE,
    EXCLURE_BORNES_AC,
    PUISSANCE_MIN_KW, COLONNES_REFERENTIEL,
)

"""
Filtrage hors bornes AC et rattachement des coordonnées GPS.

Charge le référentiel statique IRVE (bornes non-AC), filtre les snapshots
dynamiques sur `id_pdc_itinerance`, associe les coordonnées GPS et fournit
les fonctions de recherche/proximité autour d'un point GPS.
"""

_patternCoord = re.compile(r"[-+]?\d+(?:[.,]\d+)?")

def extraireLatLonDepuisXY(df: pd.DataFrame) -> pd.DataFrame:
    if "latitude" in df.columns and "longitude" in df.columns:
        return df
    if "coordonneesXY" not in df.columns:
        return df

    longitudes: list[float] = []
    latitudes: list[float] = []

    for value in df["coordonneesXY"]:
        if pd.isna(value):
            longitudes.append(np.nan)
            latitudes.append(np.nan)
            continue
        Tuple = _patternCoord.findall(str(value))
        if len(Tuple) == 2:
            longitudes.append(float(Tuple[0].replace(",",".")))
            latitudes.append(float(Tuple[1].replace(",",".")))
        else:
            longitudes.append(np.nan)
            latitudes.append(np.nan)
    df = df.copy()
    df["longitude"] = longitudes
    df["latitude"] = latitudes
    return df

def chargerReferentielStatique(cheminReferentiel : Path = CHEMIN_REFERENTIEL_STATIQUE, puissanceMin: float = PUISSANCE_MIN_KW, exclureAc: bool = EXCLURE_BORNES_AC) -> pd.DataFrame:
    """
    Charge le référentiel statique IRVE (.parquet, .csv ou .csv.gz),
    exclut les bornes AC (`puissance_nominale > puissance_min_kw`) avant
    déduplication et retourne un DataFrame propre avec coordonnées GPS.
    """
    
    chemin = Path(cheminReferentiel)
    if not(chemin.exists()):
        raise FileNotFoundError(f"Fichier statique introuvable : {chemin}")
    
    dfRef = pd.read_parquet(chemin)

    colsDisponibles = [
        c for c in COLONNES_REFERENTIEL if c in dfRef.columns
    ]
    dfRef = dfRef[colsDisponibles].copy()
    dfRef["id_pdc_itinerance"] = dfRef["id_pdc_itinerance"].astype(str).str.strip()
    dfRef = dfRef[
        dfRef["id_pdc_itinerance"].notna()
        & (dfRef["id_pdc_itinerance"] != "")
        & (dfRef["id_pdc_itinerance"].str.lower() != "null")
        ]

    dfRef["puissance_nominale"] = pd.to_numeric(
        dfRef["puissance_nominale"]
        .astype(str)
        .str.replace(",", ".", regex=False),
        errors="coerce",
        )

    # Trier par puissance décroissante pour garder la plus élevée en cas de doublon
    dfRef = dfRef.sort_values("puissance_nominale", ascending=False)
    if exclureAc:
        dfRef = dfRef[dfRef["puissance_nominale"] > puissanceMin]

    dfRef = extraireLatLonDepuisXY(dfRef)
    
    dfRef = dfRef.drop_duplicates(subset=["id_pdc_itinerance"])

    return dfRef.reset_index(drop=True)

def filtrerEtJoindreGps(dfDynamique: pd.DataFrame, dfStatique: pd.DataFrame) -> pd.DataFrame:
    if dfDynamique.empty:
        return dfDynamique.copy()

    dfDyn = dfDynamique.copy()
    dfDyn["idc_pdc_itinerance"] = dfDyn["idc_pdc_itinerance"].astype(str).str.strip()

    return dfDyn.merge(dfStatique, on="idc_pdc_itinerance", how="inner") # inner permet de ne garder que les idc_pdc_itinerance qui sont présents dans les deux dataFrames

"""
def distance_haversine_km(
        lat1: float,
        lon1: float,
        lat2: pd.Series | np.ndarray,
        lon2: pd.Series | np.ndarray,
) -> np.ndarray:
    Calcule la distance orthodromique (en km) entre un point GPS et un ensemble de points.


lat1_rad = np.radians(lat1)
lon1_rad = np.radians(lon1)
lat2_rad = np.radians(np.asarray(lat2, dtype=float))
lon2_rad = np.radians(np.asarray(lon2, dtype=float))

dlat = lat2_rad - lat1_rad
dlon = lon2_rad - lon1_rad

a = (
        np.sin(dlat / 2.0) ** 2
        + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0) ** 2
)
c = 2.0 * np.arcsin(np.minimum(1.0, np.sqrt(a)))
return RAYON_TERRE_KM * c


def bornes_proches_point_gps(
        df_bornes: pd.DataFrame,
        latitude: float,
        longitude: float,
        rayon_km: float | None = None,
        limite: int = 10,
) -> pd.DataFrame:
  
    Retourne les bornes les plus proches d'un point GPS `(latitude, longitude)`,
    optionnellement filtrées dans un rayon en kilomètres.
  
    if "latitude" not in df_bornes.columns or "longitude" not in df_bornes.columns:
        raise ValueError("Les colonnes 'latitude' et 'longitude' sont requises.")

    valides = df_bornes.dropna(subset=["latitude", "longitude"]).copy()
    if valides.empty:
        return valides

    valides["distance_km"] = distance_haversine_km(
        latitude, longitude, valides["latitude"], valides["longitude"]
    )
    if rayon_km is not None:
        valides = valides[valides["distance_km"] <= rayon_km]

    valides = valides.sort_values("distance_km", ascending=True)
    return valides.head(limite).reset_index(drop=True)
    """












