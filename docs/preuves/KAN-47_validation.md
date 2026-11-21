# KAN-47 — Tests et validation

## Objectif

Valider les fonctionnalités de recherche Elasticsearch,
d'export CSV et d'historique MongoDB.

Référence : cahier des charges du professeur,
modules Recherche et Intégration MongoDB.

## Environnement

- Ubuntu
- Docker Compose
- Elasticsearch 8.19.23
- Kibana 8.19.23
- Logstash 8.19.23
- MongoDB 7.0
- Redis 7.4
- API Flask : http://127.0.0.1:5800

## Tableau des tests

| ID | Fonctionnalité | Résultat attendu | Résultat observé | Statut |
|---|---|---|---|---|
| T01 | Services Docker | 6 services actifs | 6 actifs | OK |
| T02 | Recherche Elasticsearch | HTTP 200 | HTTP 200 | OK |
| T03 | Export CSV | HTTP 200 | HTTP 200 | OK |
| T04 | Consultation historique | HTTP 200 | HTTP 200 | OK |
| T05 | Cohérence recherche/export | Totaux identiques | 1 = 1 | OK |
| T06 | Structure CSV | 14 colonnes | 14 colonnes | OK |
| T07 | Paramètres invalides | HTTP 400 | 8/8 HTTP 400 | OK |
| T08 | Enregistrement MongoDB | +1 document | 3 vers 4 | OK |
| T09 | Lecture historique | Dernière recherche retrouvée | TEST-JSON-001 | OK |
| T10 | Documentation OpenAPI | 3 endpoints documentés | 3 endpoints présents | OK |

## Endpoints validés

- GET /api/events
- GET /api/events/export
- GET /api/history

## Tests complémentaires réalisés

| ID | Test | Résultat attendu | Résultat observé | Statut |
|---|---|---|---|---|
| T11 | Identifiants recherche et CSV | Identifiants identiques | TEST-JSON-001 = TEST-JSON-001 | OK |
| T12 | Export CSV sans résultat | HTTP 200, 14 colonnes, 0 ligne | Conforme | OK |
| T13 | Historique sans résultat sur la page | HTTP 200, liste vide | Conforme | OK |
| T14 | Historique sans MongoDB | HTTP 503 | HTTP 503 | OK |
| T15 | Recherche sans MongoDB | HTTP 200 | HTTP 200 | OK |
| T16 | Recherche sans Elasticsearch | HTTP 503 | HTTP 503 | OK |
| T17 | Export sans Elasticsearch | HTTP 503 | HTTP 503 | OK |
| T18 | Retour à la normale | Trois API HTTP 200 | 3/3 HTTP 200 | OK |
| T19 | État des services après redémarrage | 6 services actifs | 6 actifs | OK |

## Documentation Swagger/OpenAPI

Les endpoints suivants sont documentés :

- GET /api/events : 9 paramètres
- GET /api/events/export : 7 paramètres
- GET /api/history : 3 paramètres

Chaque endpoint documente les réponses HTTP 200, 400 et 503.

Documentation accessible :

- http://127.0.0.1:5800/swagger/
- http://127.0.0.1:5800/openapi.json

## État final d'Elasticsearch

- Statut du cluster : yellow
- Nombre de nœuds : 1
- Shards primaires actifs : 44
- Shards primaires indisponibles : 0
- Shards non attribués : 3
- Conteneur Elasticsearch : healthy

## Bilan

- 19 contrôles documentés
- 19 contrôles conformes
- 8 cas de paramètres invalides testés
- Persistance MongoDB vérifiée
- Gestion des indisponibilités MongoDB et Elasticsearch vérifiée
- Retour à la normale confirmé

## Conclusion

Les fonctionnalités de recherche Elasticsearch, d'export CSV
et d'historique MongoDB satisfont les contrôles exécutés.

La documentation OpenAPI est accessible et les erreurs HTTP
sont gérées conformément aux résultats attendus.

Le ticket KAN-47 peut être clôturé après vérification
et enregistrement des preuves dans Git.
