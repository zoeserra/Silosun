from datetime import datetime
from io import StringIO
import os
import pandas as pd
import requests

os.environ['TZ'] = 'Europe/Paris' # Optionnel pour forcer l'heure française

# Force le script à travailler dans son propre dossier, peu importe d'où il est lancé
# os.chdir('/Users/Zoe/Desktop/Centrale_2/3A/Projet_Silosun')

URL_API_DYNAMIQUE = "https://www.data.gouv.fr/api/1/datasets/r/89185b1f-f958-4c5b-9282-399a66ecee97"

def collecter_et_fusionner():
    maintenant = datetime.now()
    print(f"[{maintenant}] Récupération des données dynamiques IRVE...")

    try:
        # 1. Téléchargement du CSV dynamique via l'API
        response = requests.get(URL_API_DYNAMIQUE, timeout=60)
        response.raise_for_status()

        df_dynamique = pd.read_csv(StringIO(response.text), low_memory=False)
        df_dynamique["date_collecte"] = maintenant

        # Nettoyage du fichier : selection des colonnes utiles
        colonnes_utiles = [
            'id_pdc_itinerance', 'etat_pdc', 'occupation_pdc', 
            'horodatage', 'date_collecte'
        ]
        colonnes_existantes = [c for c in colonnes_utiles if c in df_dynamique.columns]
        df_dynamique = df_dynamique[colonnes_existantes]
        
        # Supression des lignes sans identifiant de point de charge
        df_dynamique = df_dynamique.dropna(subset=['id_pdc_itinerance'])

        # 2. Sauvegarde du snapshot compressé
        os.makedirs("historique", exist_ok=True)
        timestamp_str = maintenant.strftime('%Y-%m-%d_%H-%M-%S')
        fichier_historique_horaire = f"historique/irve_{timestamp_str}.csv.gz"
            
        df_dynamique.to_csv(
            fichier_historique_horaire, index=False, encoding="utf-8", compression="gzip"
        )
        print(f"-> Snapshot historique enregistré : {fichier_historique_horaire} ({len(df_dynamique)} lignes)")

    except Exception as e:
        print(f"Erreur lors de la récupération : {e}")
        raise e  # Important pour que GitHub Actions détecte si la collecte échoue

if __name__ == "__main__":
    collecter_et_fusionner()