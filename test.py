from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

chemin_fichier = Path("journalier/fusion_2026-11-26.csv.gz")
dossier_sortie = Path(r"C:\Silosun\silosun\présentations\reunion-02-12\graphiques")
dossier_sortie.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(chemin_fichier, compression="gzip", low_memory=False)


def preparer_horodatage(data: pd.DataFrame) -> pd.DataFrame:
    """Parse `horodatage` et calcule l'heure réelle de l'événement (`heure_horodatage`)."""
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


def tracer_distribution_horaire_horodatage(
        data: pd.DataFrame, sortie: Path
) -> None:
    d = preparer_horodatage(data)
    comptage = (
        d["heure_horodatage"].dropna().astype(int).value_counts().reindex(range(24), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(10, 4.5))
    couleurs = ["#d97706" if h == 0 else "#2563eb" for h in range(24)]
    ax.bar(comptage.index, comptage.values, color=couleurs)
    ax.set_title("Volume par heure d'horodatage (extractions toutes les 10 min)")
    ax.set_xlabel("Heure d'horodatage (0–23)")
    ax.set_ylabel("Nombre de lignes")
    ax.set_xticks(range(24))
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    fig.savefig(sortie / "01_distribution_heure_horodatage.png", dpi=150)
    plt.close(fig)


def tracer_occupation_par_heure_horodatage(
        data: pd.DataFrame, sortie: Path
) -> None:
    d = preparer_horodatage(data).dropna(subset=["heure_horodatage"])
    d["heure_horodatage"] = d["heure_horodatage"].astype(int)

    croise = (
        pd.crosstab(
            d["heure_horodatage"],
            d["occupation_pdc"].fillna("inconnu"),
        )
        .reindex(range(24), fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(11, 4.5))
    croise.plot(kind="bar", stacked=True, ax=ax, colormap="Set2")
    ax.set_title("Répartition de l'occupation par heure d'horodatage")
    ax.set_xlabel("Heure d'horodatage (0–23)")
    ax.set_ylabel("Nombre de lignes")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.xticks(rotation=0)
    plt.tight_layout()
    fig.savefig(sortie / "02_occupation_par_heure_horodatage.png", dpi=150)
    plt.close(fig)


def tracer_chronologie_borne(
        data: pd.DataFrame, id_borne: str, sortie: Path
) -> None:
    d = preparer_horodatage(data)
    sous_df = (
        d[d["id_pdc_itinerance"] == id_borne]
        .dropna(subset=["horodatage_dt"])
        .sort_values(["horodatage_dt", "date_collecte"])
    )

    if sous_df.empty:
        print(f"Aucune ligne valide pour la borne : {id_borne}")
        return

    mapping_occ = {"libre": 1, "inconnu": 2, "occupe": 3}
    y_vals = sous_df["occupation_pdc"].map(mapping_occ).fillna(0)

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.step(
        sous_df["horodatage_dt"], y_vals, where="post", linewidth=2, color="#1d4ed8"
    )
    ax.scatter(sous_df["horodatage_dt"], y_vals, color="#1d4ed8", zorder=3)
    ax.set_yticks([1, 2, 3])
    ax.set_yticklabels(["libre", "inconnu", "occupe"])
    ax.set_ylim(0.5, 3.5)
    ax.set_xlabel("Horodatage")
    ax.set_title(f"Chronologie d'occupation selon horodatage — {id_borne}")
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.autofmt_xdate()
    plt.tight_layout()
    fig.savefig(sortie / f"03_chronologie_{id_borne}.png", dpi=150)
    plt.close(fig)


tracer_distribution_horaire_horodatage(df, dossier_sortie)
tracer_occupation_par_heure_horodatage(df, dossier_sortie)
tracer_chronologie_borne(df, "FRPY2E002503X1", dossier_sortie)
print("Graphiques enregistrés dans :", dossier_sortie)