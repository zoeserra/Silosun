"""
Nettoyage, enrichissement temporel et déduplication des données dynamiques.

Convertit `horodatage` et `date_collecte` en dates exploitables, ajoute
`heure` et `jour_semaine` (0 à 4 en semaine, 5 à 6 le week-end) et supprime
les doublons pour éviter de fausser les analyses.
"""