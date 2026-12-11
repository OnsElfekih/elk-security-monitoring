# KAN-62 — Validation finale de l'EPIC 7

Date : 11 décembre 2026.

## Plan de validation

| Référence | Contrôle | Résultat |
|---|---|---|
| V01 | Règles métier | Validé |
| V02 | Évaluation du prototype ML | Validé avec limites |
| V03 | Moteur hybride | Validé |
| V04 | Stockage et déduplication | Validé |
| V05 | Workflow des alertes | Validé |
| V06 | Worker en mode once | Validé |
| V07 | Détection périodique | Validé |
| V08 | Détection de nouveaux événements | Validé |
| V09 | Gestion des fenêtres temporelles | Validé |
| V10 | Redémarrage du worker | Validé |
| V11 | Conservation des données | Validé |
| V12 | Résilience Elasticsearch | Validé |
| V13 | Tests de non-régression | Validé |
| V14 | Reproductibilité ML | Validé |
| V15 | Documentation et publication | Validé techniquement |

## Résultats

- Tests unitaires des règles : 22/22.
- Tests unitaires Flask : 14/14.
- Contrôles API Alertes et ML : 17/17.
- Tests de recherche : 11/11.
- Tests de redémarrage et conservation : 17/17.
- Tests de résilience Elasticsearch : 12/12.
- Tests de reproductibilité : 11/11.
- Reconstruction automatique : 6/6.

## Résilience

Une indisponibilité Elasticsearch a été simulée.

Le worker a enregistré l'erreur et repris automatiquement
la détection après le rétablissement du service.

Les 43 alertes ont été conservées sans doublon.

## Limites

- Validation ML réalisée sur des données synthétiques.
- Faux positif supplémentaire dans la détection hybride V2.
- Validation humaine nécessaire.
- Lecture complète des index à chaque cycle.
- Panne réelle de MongoDB non testée.
- Rendu complet des visualisations Kibana non testé
  dans cette campagne de non-régression.
- Compteur des alertes MongoDB non intégré au Dashboard.
- Reconstruction depuis les journaux bruts non couverte.

## Rapports

Les preuves complémentaires sont disponibles
dans reports/validation et reports/ml.
