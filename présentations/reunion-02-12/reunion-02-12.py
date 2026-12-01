import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import pandas as pd

chemin: str = r"C:\Silosun\silosun\journalier\fusion_2026-11-30.csv.gz"
df = pd.read_csv(chemin, sep=None, engine="python", compression="gzip")

def preparer_df_irve(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["horodatage_dt"] = pd.to_datetime(out["horodatage"], errors="coerce")
    out["heure"] = pd.to_numeric(out["heure"], errors="coerce")
    return out

def tracer_distribution_horaire(df: pd.DataFrame) -> None:
    d = preparer_df_irve(df)
    comptage = d["heure"].value_counts().reindex(range(24), fill_value=0)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    couleurs = ["#d97706" if h == 0 else "#2563eb" for h in range(24)]
    ax.bar(comptage.index, comptage.values, color=couleurs)

    ax.set_title("Volume d'enregistrements par heure (orange = capture initiale à 00h02)")
    ax.set_xlabel("Heure de la journée (0–23)")
    ax.set_ylabel("Nombre de lignes")
    ax.set_xticks(range(24))
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.show()

def tracer_qualite_donnees(df: pd.DataFrame) -> None:
    cols_cles = [
        "id_pdc_itinerance",
        "etat_pdc",
        "occupation_pdc",
        "puissance_nominale",
        "longitude",
        "latitude",
        "consolidated_code_postal",
        "consolidated_commune",
    ]
    cols_presentes = [c for c in cols_cles if c in df.columns]

    taux_remplissage = (
        df[cols_presentes]
        .apply(lambda s: s.notna() & (s.astype(str).str.strip() != ""))
        .mean()
        .mul(100)
        .sort_values()
    )

    anomalies = df[(df["etat_pdc"] == "hors_service") & (df["occupation_pdc"] == "occupe")]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    axes[0].barh(taux_remplissage.index, taux_remplissage.values, color="#0d9488")
    axes[0].set_xlim(0, 105)
    axes[0].set_xlabel("Taux de complétude (%)")
    axes[0].set_title("Complétude des colonnes clés")
    axes[0].grid(axis="x", linestyle="--", alpha=0.4)

    occupation_counts = df["occupation_pdc"].fillna("manquant").value_counts()
    axes[1].bar(occupation_counts.index, occupation_counts.values, color="#6366f1")
    axes[1].set_title(
        f"Répartition occupation_pdc (anomalies HS+occupé : {len(anomalies)})"
    )
    axes[1].set_ylabel("Nombre de lignes")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    plt.show()

def tracer_chronologie_borne(df: pd.DataFrame, id_borne: str) -> None:
    d = preparer_df_irve(df)
    sous_df = d[d["id_pdc_itinerance"] == id_borne].sort_values("horodatage_dt")

    if sous_df.empty:
        print(f"Aucune ligne trouvée pour la borne : {id_borne}")
        return

    mapping_occ = {"libre": 1, "inconnu": 2, "occupe": 3}
    y_vals = sous_df["occupation_pdc"].map(mapping_occ).fillna(0)

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.step(sous_df["horodatage_dt"], y_vals, where="post", linewidth=2, color="#1d4ed8")
    ax.scatter(sous_df["horodatage_dt"], y_vals, color="#1d4ed8", zorder=3)

    ax.set_yticks([1, 2, 3])
    ax.set_yticklabels(["libre", "inconnu", "occupe"])
    ax.set_ylim(0.5, 3.5)
    ax.set_xlabel("Horodatage")
    ax.set_title(f"Chronologie d'occupation — Borne {id_borne}")
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.gcf().autofmt_xdate()
    plt.tight_layout()
    plt.show()

def tracer_occupation_par_puissance(df: pd.DataFrame) -> None:
    croise = pd.crosstab(
        df["puissance_nominale"].astype(str) + " kW",
        df["occupation_pdc"].fillna("manquant"),
        )

    fig, ax = plt.subplots(figsize=(9, 4.5))
    croise.plot(kind="bar", stacked=True, ax=ax, colormap="Set2")
    ax.set_title("Occupation par puissance nominale")
    ax.set_xlabel("Puissance nominale")
    ax.set_ylabel("Nombre de lignes")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.show()

# Supposons que votre fichier soit chargé dans `df` (ex. pd.read_csv(..., sep="\t"))
tracer_distribution_horaire(df)
tracer_qualite_donnees(df)
tracer_occupation_par_puissance(df)

# Exemple de chronologie sur une borne présente dans votre extrait :
tracer_chronologie_borne(df, "ESZUNEFR1801ER20")