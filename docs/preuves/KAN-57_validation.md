# KAN-57 — Validation des KPI et du cache Redis

Date : 04/12/2026

## 1. Objectif

Vérifier la cohérence des KPI entre Elasticsearch,
Flask et Kibana.

Contrôler la gestion des erreurs et le fonctionnement
du cache Redis.

## 2. Environnement

- Ubuntu 24.04
- Docker Compose
- Elasticsearch 8.19.23
- Kibana 8.19.23
- Redis 7.4
- Flask
- MongoDB 7.0

Index analysés :
- security-auth-json
- security-auth-txt

API :
GET /api/dashboard/summary

## 3. Cohérence des KPI

Comparaison directe Elasticsearch / Flask avec cache=0,
puis vérification dans Kibana Discover.

Période Kibana : Last 1 year.
Vue de données : Security Authentication.

| KPI | Elasticsearch | Flask | Kibana |
|---|---:|---:|---:|
| Total | 2061 | 2061 | 2061 |
| Succès | 1442 | 1442 | 1442 |
| Échecs | 619 | 619 | 619 |
| Source JSON | 1029 | 1029 | 1029 |
| Source TXT | 1032 | 1032 | 1032 |

Résultat : cinq contrôles validés.

## 4. Tests des erreurs

| Test | Scénario | Résultat |
|---|---|---|
| E01 | Source csv invalide | HTTP 400 |
| E02 | Date invalide | HTTP 400 |
| E03 | Dates inversées | HTTP 400 |
| E04 | Période sans données | HTTP 200, KPI à zéro |
| E05 | Expiration Redis | MISS, HIT, MISS |
| E06 | Panne Redis | HTTP 200, repli Elasticsearch |
| E07 | Champs manquants | Aucun champ manquant |
| E08 | Index vide | HTTP 200, KPI à zéro |

Résultat : huit tests validés.

## 5. Contrôle des champs obligatoires

Total analysé : 2061 événements.

| Champ | Valeurs manquantes |
|---|---:|
| @timestamp | 0 |
| status | 0 |
| source_dataset | 0 |

Les 2061 événements contiennent les champs contrôlés.

## 6. Test d'un index vide

Index temporaire :
kan57-empty-c3e3bcefd9fc

- Documents : 0
- HTTP Flask : 200
- Total : 0
- Succès : 0
- Échecs : 0
- Taux d'échec : 0
- Timeline : []
- Top IP : []

L'index temporaire a été supprimé.

Le test utilise le client Flask de test et remplace
temporairement la variable AUTH_INDEX dans ce processus.
L'application déployée reste inchangée.

## 7. Validation Redis

TTL : 15 secondes.

- Premier appel : MISS
- Deuxième appel : HIT
- Après 16 secondes : MISS
- Résultats KPI identiques : True

Test de panne :
- Arrêt du conteneur Redis.
- API Flask : HTTP 200.
- Repli vers Elasticsearch.
- KPI identiques : True.
- Redémarrage Redis : PONG.

## 8. Performances

Benchmark réalisé dans KAN-56.

| Mesure | Sans cache | Avec Redis |
|---|---:|---:|
| Moyenne | 7.483 ms | 2.036 ms |
| P50 | 7.454 ms | 1.944 ms |
| P95 | 8.188 ms | 2.547 ms |

Gain moyen observé sur les réponses en cache :
72.80 %.

Référence :
docs/preuves/KAN-56_validation.md

## 9. Limites

Les mesures proviennent d'un environnement local.

L'indexation Logstash est asynchrone.

Le cache peut présenter des résultats antérieurs à
une indexation récente pendant la durée du TTL.

Les tests d'index vide ont été effectués avec
un index temporaire.

## 10. Commandes de reproduction

Vérifier les services :
docker compose ps

Vérifier Elasticsearch :
curl http://localhost:19200/_cluster/health

Vérifier Flask :
curl http://localhost:5800/health

Vérifier Kibana :
curl http://localhost:5800/api/kibana/status

Vérifier le Dashboard sans Redis :
curl "http://localhost:5800/api/dashboard/summary?source=all&cache=0"

Vérifier Redis :
docker compose exec -T redis redis-cli PING

## 11. Conclusion

Les cinq contrôles Kibana et les huit tests
fonctionnels ont réussi.

La cohérence des KPI entre Elasticsearch, Flask
et Kibana est confirmée pour les données analysées.

La gestion des erreurs et le fonctionnement de Redis
ont été vérifiés.

KAN-57 : validation technique réalisée.
