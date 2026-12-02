from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

chemin: str = r"C:\Silosun\silosun\journalier\fusion_2026-12-02.csv.gz"
dossier_sortie = Path(r"C:\Silosun\silosun\présentations\reunion-02-12\graphiques")
dossier_sortie.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(chemin, sep=None, engine="python", compression="gzip", low_memory=False)


def preparer_df_irve(data: pd.DataFrame) -> pd.DataFrame:
    out = data.copy()
    horodatage_propre = (
        out["horodatage"]
        .astype(str)
        .str.replace("\u202f", " ", regex=False)
        .str.replace("\xa0", " ", regex=False)
        .str.strip()
    )
    out["horodatage_dt"] = pd.to_datetime(horodatage_propre, errors="coerce")
    out["heure_horodatage"] = out["horodatage_dt"].dt.hour
    return out


def tracer_distribution_horaire(data: pd.DataFrame, sortie: Path) -> None:
    d = preparer_df_irve(data)
    comptage = (
        d["heure_horodatage"]
        .dropna()
        .astype(int)
        .value_counts()
        .reindex(range(24), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(10, 4.5))
    couleurs = ["#d97706" if h == 0 else "#2563eb" for h in range(24)]
    ax.bar(comptage.index, comptage.values, color=couleurs)

    ax.set_title("Volume d'enregistrements par heure d'horodatage")
    ax.set_xlabel("Heure d'horodatage (0–23)")
    ax.set_ylabel("Nombre de lignes")
    ax.set_xticks(range(24))
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(sortie / "01_distribution_heure_horodatage.png", dpi=150)
    plt.close(fig)


def tracer_occupation_par_heure_horodatage(data: pd.DataFrame, sortie: Path) -> None:
    d = preparer_df_irve(data).dropna(subset=["heure_horodatage"]).copy()
    d["heure_horodatage"] = d["heure_horodatage"].astype(int)

    croise = (
        pd.crosstab(
            d["heure_horodatage"],
            d["occupation_pdc"].fillna("manquant"),
        )
        .reindex(range(24), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(11, 4.5))
    croise.plot(kind="bar", stacked=True, ax=ax, colormap="Set2")
    ax.set_title("Occupation par heure d'horodatage")
    ax.set_xlabel("Heure d'horodatage (0–23)")
    ax.set_ylabel("Nombre de lignes")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    fig.savefig(sortie / "02_occupation_par_heure_horodatage.png", dpi=150)
    plt.close(fig)


def tracer_qualite_donnees(data: pd.DataFrame, sortie: Path) -> None:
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
    cols_presentes = [c for c in cols_cles if c in data.columns]

    taux_remplissage = (
        data[cols_presentes]
        .apply(lambda s: s.notna() & (s.astype(str).str.strip() != ""))
        .mean()
        .mul(100)
        .sort_values()
    )

    anomalies = data[(data["etat_pdc"] == "hors_service") & (data["occupation_pdc"] == "occupe")]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))

    axes[0].barh(taux_remplissage.index, taux_remplissage.values, color="#0d9488")
    axes[0].set_xlim(0, 105)
    axes[0].set_xlabel("Taux de complétude (%)")
    axes[0].set_title("Complétude des colonnes clés")
    axes[0].grid(axis="x", linestyle="--", alpha=0.4)

    occupation_counts = data["occupation_pdc"].fillna("manquant").value_counts()
    axes[1].bar(occupation_counts.index, occupation_counts.values, color="#6366f1")
    axes[1].set_title(
        f"Répartition occupation_pdc (anomalies HS+occupé : {len(anomalies)})"
    )
    axes[1].set_ylabel("Nombre de lignes")
    axes[1].grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    fig.savefig(sortie / "03_qualite_donnees.png", dpi=150)
    plt.close(fig)


def tracer_occupation_par_puissance(data: pd.DataFrame, sortie: Path) -> None:
    croise = pd.crosstab(
        data["puissance_nominale"].astype(str) + " kW",
        data["occupation_pdc"].fillna("manquant"),
        )

    fig, ax = plt.subplots(figsize=(9, 4.5))
    croise.plot(kind="bar", stacked=True, ax=ax, colormap="Set2")
    ax.set_title("Occupation par puissance nominale")
    ax.set_xlabel("Puissance nominale")
    ax.set_ylabel("Nombre de lignes")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    fig.savefig(sortie / "04_occupation_puissance.png", dpi=150)
    plt.close(fig)


def tracer_chronologie_borne(data: pd.DataFrame, id_borne: str, sortie: Path) -> None:
    d = preparer_df_irve(data)
    sous_df = (
        d[d["id_pdc_itinerance"] == id_borne]
        .dropna(subset=["horodatage_dt"])
        .sort_values(["horodatage_dt", "date_collecte"] if "date_collecte" in d.columns else ["horodatage_dt"])
    )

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
    fig.autofmt_xdate()
    plt.tight_layout()
    fig.savefig(sortie / f"05_chronologie_{id_borne}.png", dpi=150)
    plt.close(fig)


tracer_distribution_horaire(df, dossier_sortie)
tracer_occupation_par_heure_horodatage(df, dossier_sortie)
tracer_qualite_donnees(df, dossier_sortie)
tracer_occupation_par_puissance(df, dossier_sortie)
tracer_chronologie_borne(df, "ESZUNEFR1801ER20", dossier_sortie)
print("Graphiques enregistrés dans :", dossier_sortie)