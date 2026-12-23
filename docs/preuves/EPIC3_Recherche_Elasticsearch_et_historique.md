# EPIC 3 — Recherche Elasticsearch et historique

## Statut Jira

Terminé.

## Objectifs

- Rechercher les événements Elasticsearch.
- Filtrer les résultats.
- Consulter les détails.
- Exporter les résultats au format CSV.
- Enregistrer les recherches dans MongoDB.

## Réalisations

- Recherche textuelle.
- Recherche exacte.
- Recherche partielle.
- Recherche approximative.
- Filtres par source, statut, adresse IP et attaque.
- Pagination et tri.
- Export CSV.
- Historique des recherches.
- Documentation Swagger/OpenAPI.

## Endpoints

- GET /api/events
- GET /api/events/export
- GET /api/history

## Stockage MongoDB

Collection : search_history.

## Résultats des tests

| Campagne | Réussis | Total |
|---|---:|---:|
| KAN-47 | 19 | 19 |
| Recherche avancée | 13 | 13 |
| Total | 32 | 32 |

## Validation de la recherche avancée

| Mode | Expression testée | Résultats |
|---|---|---:|
| Exact | Failed password | 300 |
| Partiel | Fail | 300 |
| Approximatif | Faield | 300 |

Les exports CSV correspondants contiennent 300 lignes.

## Résilience

- Paramètres invalides : HTTP 400.
- Elasticsearch indisponible : HTTP 503.
- MongoDB indisponible : recherche Elasticsearch maintenue.
- Historique indisponible : HTTP 503.
- Retour à la normale après redémarrage vérifié.

## Preuves

- docs/preuves/KAN-47_validation.md
- docs/preuves/EPIC3_recherche_avancee_validation.md
- docs/api/openapi.yaml
- app/search_routes.py

## Évolutions ultérieures

Les filtres obligatoires supplémentaires et la pagination
de 50 résultats sont traités dans E12.3.

## Conclusion

EPIC terminé sur Jira.
Les 32 contrôles historiques documentés sont conformes.
