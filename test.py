import pandas as pd

df = pd.read_csv(
    "journalier/fusion_2026-11-26.csv.gz",
    compression="gzip",
    low_memory=False,
)

print("Nombre total de lignes :", len(df))
print("Nombre de id_pdc_itinerance uniques :", df["id_pdc_itinerance"].nunique())
print("\nOccurrences par id_pdc_itinerance (top 10) :")
print(df["id_pdc_itinerance"].value_counts().head(10))

borneTest = df[df["id_pdc_itinerance"] == "FRPY2E002503X1"].sort_values("date_collecte")

print("Dates (date_jour) présentes :", borneTest["date_jour"].value_counts(dropna=False))
print("\nRépartition par heure :", borneTest["heure"].value_counts().sort_index())
print("\nAperçu des lignes :")
print(borneTest[["date_collecte", "heure", "horodatage", "occupation_pdc"]].head(15))