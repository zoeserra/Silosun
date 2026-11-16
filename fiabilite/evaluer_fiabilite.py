import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Évaluation de la fiabilité des données et génération des graphiques initiaux.
def evaluer_fiabilite(filepath):
    df = pd.read_csv(filepath, compression='gzip' if filepath.endswith('.gz') else None)

    total_lignes = len(df)
    ids_uniques = df['id_pdc_itinerance'].nunique()
    doublons = total_lignes - ids_uniques

    print(f"• Nombre total de lignes : {total_lignes}")
    print(f"• Points de charge uniques : {ids_uniques}")
    print(f"• Doublons détectés sur l'ID : {doublons}")

    print("\n• Valeurs manquantes :")
    print(df.isnull().sum())

    print("\n• Répartition des états (etat_pdc) :")
    print(df['etat_pdc'].value_counts(dropna=False))

    print("\n• Répartition de l'occupation (occupation_pdc) :")
    print(df['occupation_pdc'].value_counts(dropna=False))

    # Représentation graphique initiale
    sns.set_theme(style="whitegrid")
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    etat_counts = df['etat_pdc'].value_counts()
    axes[0].bar(etat_counts.index, etat_counts.values, color=['#2ecc71', '#e74c3c', '#95a5a6'])
    axes[0].set_title('État des points de charge (etat_pdc)')
    axes[0].set_ylabel('Nombre de points')

    occ_counts = df['occupation_pdc'].value_counts()
    axes[1].bar(occ_counts.index, occ_counts.values, color=['#3498db', '#f1c40f', '#e67e22', '#9b59b6'])
    axes[1].set_title('Occupation des bornes (occupation_pdc)')
    axes[1].set_ylabel('Nombre de points')

    plt.tight_layout()
    os.makedirs('fiabilite/resultats_analyses', exist_ok=True)
    plt.savefig('fiabilite/resultats_analyses/etape1_fiabilite_et_occupation.png', dpi=300)
    plt.close()
    print("\n[Graphique sauvegardé] : resultats_analyses/etape1_fiabilite_et_occupation.png")
    return df


if __name__ == "__main__":
    fichier_cible = '/Users/Zoe/Downloads/irve_2026-11-11_21-28-11.csv.gz'
    df_resultat = evaluer_fiabilite(fichier_cible)
