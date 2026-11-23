"""
Orchestration du traitement quotidien d'une journée complète.

Repère les snapshots non encore traités via `.fichiers_traites.txt`, enchaîne
`filtrage_gps`, `nettoyage` et `indicateurs` sur une journée terminée,
enregistre les sorties allégées dans `journalier/` et met à jour le suivi.
"""