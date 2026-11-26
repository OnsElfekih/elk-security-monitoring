# EPIC 3 — Validation des modes de recherche

Projet : ELK Security Monitoring
Date : 26 novembre 2026

## 1. Objectif

Ajouter trois modes de recherche aux API Flask :
- exact : recherche textuelle par expression
- partial : recherche par préfixe
- fuzzy : recherche approximative

Conserver les filtres existants et l'export CSV.

## 2. Implémentation

Fichier : app/app.py

Fonction commune : build_search_query()

Modes Elasticsearch :
- exact : multi_match, type phrase
- partial : multi_match, type bool_prefix
- fuzzy : multi_match, type best_fields,
  fuzziness AUTO

Paramètre : search_mode

Valeurs : exact, partial, fuzzy

Valeur par défaut : exact

Endpoints :
- GET /api/events
- GET /api/events/export

## 3. Tests fonctionnels

| Test | Résultat |
|---|---|
| Recherche exacte : Failed password | 300 résultats |
| Recherche partielle : Fail | 300 résultats |
| Recherche approximative : Faield | 300 résultats |
| Export CSV exact | 300 lignes |
| Export CSV partial | 300 lignes |
| Export CSV fuzzy | 300 lignes |
| Mode invalide sur recherche | HTTP 400 |
| Mode invalide sur export | HTTP 400 |
| Exact avec source et statut | HTTP 200, 300 résultats |
| Partial avec source et statut | HTTP 200, 300 résultats |
| Fuzzy avec source et statut | HTTP 200, 300 résultats |
| OpenAPI : recherche | Validé |
| OpenAPI : export | Validé |

Bilan : 13 contrôles réussis sur 13.

## 4. Documentation Swagger

Fichier : docs/api/openapi.yaml

Le paramètre search_mode est documenté dans :
- /api/events
- /api/events/export

Modes disponibles :
- exact
- partial
- fuzzy

## 5. Compatibilité

Les filtres existants restent disponibles :
- source
- attack_label
- status
- source_ip

Les paramètres de pagination et de tri sont conservés.

Le mode exact reste utilisé par défaut.

## 6. Conclusion

Les trois modes de recherche sont implémentés,
testés et accessibles dans Swagger.

Les résultats de recherche et les exports CSV
sont cohérents sur les scénarios testés.

Prochaine tâche : KAN-55 — Dashboards Kibana.
