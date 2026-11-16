import pandas as pd
import glob
import os

def fusion_et_nettoyage(dossier_historique="historique/"):
    """
    Fusion quotidienne, nettoyage à la source et exclusion des bornes AC si besoin.
    """
    print("\n=== ÉTAPE 2 : Fusion quotidienne et nettoyage ===")
    fichiers = glob.glob(os.path.join(dossier_historique, "*.csv.gz"))
    if not fichiers:
        print("Aucun fichier trouvé dans le dossier historique.")
        return None

    dfs = []
    for f in fichiers:
        df = pd.read_csv(f, compression='gzip')
        
        # Nettoyage à la volée : sélection des colonnes utiles pour alléger le fichier
        colonnes_utiles = ['id_pdc_itinerance', 'etat_pdc', 'occupation_pdc', 'horodatage', 'date_collecte']
        df = df[[c for c in colonnes_utiles if c in df.columns]]
        
        # Filtrage optionnel : Exclusion des bornes AC (si colonne de prise/puissance disponible)
        # Exemple : df = df[df['puissance_nominale'] > 22] 
        
        dfs.append(df)
        
    df_global = pd.concat(dfs, ignore_index=True)

    # Conversion de l'horodatage en format datetime
    df_global['horodatage'] = pd.to_datetime(df_global['horodatage'], errors='coerce')
    df_global['heure'] = df_global['horodatage'].dt.hour
    df_global['jour_semaine'] = df_global['horodatage'].dt.dayofweek # 0-4 = Semaine, 5-6 = Week-end

    # Sauvegarde du fichier journalier fusionné
    os.makedirs("journalier", exist_ok=True)
    output_path = "journalier/fusion_journaliere_propre.csv.gz"
    df_global.to_csv(output_path, index=False, compression='gzip')

    print(f"Fusion réussie : {len(df_global)} lignes combinées et enregistrées dans {output_path}.")
    return df_global


if __name__ == "__main__":
    fusion_et_nettoyage()