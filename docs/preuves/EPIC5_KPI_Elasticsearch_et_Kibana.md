# EPIC 5 — KPI Elasticsearch et dashboards Kibana

## Statut Jira

Terminé.

## Tickets de référence

- KAN-53 : catalogue des KPI.
- KAN-54 : agrégations Elasticsearch.
- KAN-55 : dashboards Kibana.

## Objectifs

- Définir les indicateurs de sécurité.
- Implémenter les agrégations Elasticsearch.
- Construire les visualisations Kibana.
- Regrouper les indicateurs dans un dashboard.

## KPI développés

| ID | Indicateur |
|---|---|
| KPI-01 | Total des événements |
| KPI-02 | Événements bénins |
| KPI-03 | Événements SSH-Bruteforce |
| KPI-04 | Taux d'attaques réseau |
| KPI-05 | Authentifications réussies |
| KPI-06 | Authentifications échouées |
| KPI-07 | Taux de réussite |
| KPI-08 | Taux d'échec |
| KPI-09 | Nombre d'IP associées aux échecs |
| KPI-10 | Top 10 des IP suspectes |
| KPI-11 | Attaques SSH par jour |

## Résultats historiques du 26 novembre 2026

| Indicateur | Valeur |
|---|---:|
| Total des événements | 502812 |
| Événements réseau | 500806 |
| Événements bénins | 406758 |
| Événements SSH-Bruteforce | 94048 |
| Taux d'attaques réseau | 18.78 % |
| Authentifications | 2006 |
| Succès | 1405 |
| Échecs | 601 |
| Taux de réussite | 70.04 % |
| Taux d'échec | 29.96 % |
| IP distinctes estimées | 125 |

## Validation des agrégations

| Fichier | Résultat |
|---|---|
| network_kpi.json | PASS |
| auth_kpi.json | PASS |
| ip_kpi.json | PASS |
| temporal_kpi.json | PASS |

Bilan : 4 tests réussis sur 4.

## Kibana

- Visualisations Lens.
- Vues de données Elasticsearch.
- Dashboard Security Monitoring.
- Export des objets enregistrés au format NDJSON.

## Preuves

- docs/kpi/KAN-53_catalogue_kpi.md
- docs/preuves/KAN-54_validation.md
- config/elasticsearch/kpi/
- kibana/exports/KAN-55_security_monitoring.ndjson

## Limites

Les valeurs correspondent au volume historique du dataset.

Le nombre d'IP distinctes est une estimation Elasticsearch.

Les événements SSH-Bruteforce du dataset réseau
sont concentrés sur une journée.

La portabilité du dashboard et les contrôles de rendu
complémentaires sont documentés dans E12.5.

## Conclusion

EPIC terminé sur Jira.
Les 11 KPI sont définis.
Les quatre familles d'agrégations sont validées.
Le dashboard Kibana est disponible.
