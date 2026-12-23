# EPIC 2 — Collecte et ingestion des données

## Statut Jira

Terminé.

## Objectifs

- Préparer les sources de données.
- Générer les événements de sécurité.
- Contrôler leur qualité.
- Configurer Logstash et Elasticsearch.
- Indexer les événements.

## Sources de données

| Source | Format | Volume de référence |
|---|---|---:|
| Données réseau | CSV | 500804 |
| Authentification | JSONL | 1000 |
| Authentification SSH | TXT | 1000 |
| Total | | 502804 |

## Réalisations

- Préparation des données réseau.
- Génération des événements SSH synthétiques.
- Validation des structures.
- Configuration des traitements Logstash.
- Indexation dans Elasticsearch.
- Contrôle des identifiants et des doublons.

## Index Elasticsearch

- security-network
- security-auth-json
- security-auth-txt

## Contrôles de qualité

| Contrôle | Résultat |
|---|---|
| Structure CSV | 17 colonnes |
| Volume CSV | Conforme |
| Volume JSONL | Conforme |
| Volume TXT | Conforme |
| Doublons des identifiants | 0 |
| Identifiants communs JSON et TXT | 0 |
| Validation des scénarios synthétiques | Conforme |

## Traitement des valeurs manquantes

2411 événements réseau présentent des valeurs
manquantes dans les indicateurs de débit.

Ces événements correspondent à des flux de durée nulle.

La stratégie retenue consiste à conserver les événements
et à représenter les débits absents par null.

## Validation des scénarios

Pour chaque source synthétique JSON et TXT :

- 700 événements normaux.
- 100 échecs isolés.
- 100 événements brute force.
- 100 événements password spraying.

## Preuves

- reports/quality/source_quality_report.json
- reports/quality/business_rules_report.json
- reports/scenarios/validation_results.json
- config/logstash/
- config/elasticsearch/
- data/simulated/

## Conclusion

EPIC terminé sur Jira.
Les sources de données et les traitements sont disponibles.
Les résultats concernent les jeux de référence historiques.
