# EPIC 6 — Dashboard Flask et cache Redis

## Statut Jira

Terminé.

## Tickets de référence

- KAN-56 : cache Redis et performances.
- KAN-57 : validation des KPI et du cache.

## Objectifs

- Intégrer les KPI dans Flask.
- Garantir leur cohérence avec Elasticsearch et Kibana.
- Réduire le temps de réponse avec Redis.
- Gérer les indisponibilités du cache.

## Réalisations

- Dashboard des authentifications.
- Nombre total d'authentifications.
- Nombre de succès.
- Nombre d'échecs.
- Taux d'échec.
- Évolution temporelle.
- Classement des adresses IP.
- Filtrage par source et période.
- Cache Redis avec TTL de 15 secondes.
- Repli vers Elasticsearch en cas de panne Redis.

## Endpoint

GET /api/dashboard/summary

## Cohérence des KPI au 4 décembre 2026

| KPI | Elasticsearch | Flask | Kibana |
|---|---:|---:|---:|
| Total | 2061 | 2061 | 2061 |
| Succès | 1442 | 1442 | 1442 |
| Échecs | 619 | 619 | 619 |
| Source JSON | 1029 | 1029 | 1029 |
| Source TXT | 1032 | 1032 | 1032 |

## Performances

| Mesure | Sans cache | Avec Redis |
|---|---:|---:|
| Moyenne | 7.483 ms | 2.036 ms |
| P50 | 7.454 ms | 1.944 ms |
| P95 | 8.188 ms | 2.547 ms |

Gain moyen observé : 72.80 %.

## Validation Redis

| Test | Résultat |
|---|---|
| Premier appel | MISS |
| Deuxième appel | HIT |
| Expiration du TTL | MISS |
| Cohérence des KPI | PASS |
| Panne Redis | PASS |
| Repli Elasticsearch | PASS |
| Redémarrage Redis | PONG |

## Bilan KAN-57

- 5 contrôles de cohérence réussis.
- 8 tests fonctionnels réussis.
- 13 contrôles conformes.

## Preuves

- docs/preuves/KAN-56_validation.md
- docs/preuves/KAN-57_validation.md
- app/dashboard_routes.py

## Limites

Les mesures de performance proviennent
d'un environnement Docker local.

Le cache peut conserver des résultats antérieurs
pendant la durée du TTL.

Les quatre KPI globaux obligatoires sont complétés
dans E12.1.

## Conclusion

EPIC terminé sur Jira.
La cohérence des KPI est confirmée.
Le cache Redis améliore les performances mesurées.
