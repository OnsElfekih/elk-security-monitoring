# KAN-56 — Évaluation et intégration Redis pour les KPI

Date : 04/12/2026

## 1. Objectif

Évaluer l'intérêt de Redis pour le cache des KPI du Dashboard
Flask et vérifier la cohérence des données Elasticsearch.

## 2. Environnement

- Ubuntu
- Elasticsearch 8.19.23
- Redis 7.4
- Flask 3.1.2
- redis-py 6.4.0
- Docker Compose

Endpoint :
GET /api/dashboard/summary

## 3. Benchmark HTTP

20 requêtes sans cache et 20 requêtes avec cache Redis.

| Métrique | Sans cache | Avec Redis |
|---|---:|---:|
| Moyenne | 7.483 ms | 2.036 ms |
| Médiane P50 | 7.454 ms | 1.944 ms |
| P95 | 8.188 ms | 2.547 ms |
| Minimum | 6.498 ms | 1.749 ms |
| Maximum | 8.801 ms | 2.610 ms |

Gain moyen observé : 72.80 %.

Cache HIT : 20/20.
Cache MISS pendant les mesures : 0/20.
KPI identiques : True.

Le gain concerne les réponses déjà présentes en cache.

## 4. Configuration

- Cache Redis activé par défaut.
- Désactivation possible avec cache=0.
- TTL : 15 secondes.
- Repli vers Elasticsearch si Redis est indisponible.
- Invalidation des clés Dashboard lors des imports et
  suppressions complètes.

## 5. Tests fonctionnels

| Test | Résultat |
|---|---|
| Connexion Flask vers Redis | Validé |
| Stockage et lecture des KPI | Validé |
| Expiration TTL | MISS / HIT / MISS |
| Panne Redis | HTTP 200, repli Elasticsearch |
| Cache par défaut | MISS puis HIT |
| Désactivation cache=0 | NONE |
| Filtre JSON | 1029 événements |
| Filtre TXT | 1032 événements |
| Filtre temporel 28/11 | 55 événements |
| Cohérence des filtres | 3 tests validés |

## 6. Test d'import et de suppression

Fichier : auth_jsonl_020.jsonl

Import :
- 20 événements acceptés.
- 20 événements indexés dans Elasticsearch.
- Invalidation Redis confirmée.

KPI avant import :
- Total : 2061
- Succès : 1442
- Échecs : 619

KPI après import :
- Total : 2081
- Succès : 1456
- Échecs : 625

Suppression complète :
- 20 événements supprimés.
- Elasticsearch : count = 0 pour le lot.
- Clé Redis supprimée.
- Historique MongoDB : HTTP 404.
- KPI revenus aux valeurs initiales.

## 7. Limites

- Les mesures concernent un environnement local.
- L'amélioration dépend du taux de succès du cache.
- L'indexation Logstash est asynchrone.
- Le TTL peut conserver temporairement des KPI antérieurs
  à une ingestion encore en cours.

## 8. Résultat

Redis apporte un gain mesuré sur les réponses en cache.
La cohérence des KPI, l'expiration, le repli et
l'invalidation ont été testés.

KAN-56 : développement et validation technique réalisés.
