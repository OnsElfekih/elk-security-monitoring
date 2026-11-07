
# Rapport de qualité des données — ELK Security Monitoring

## 1. Objectif

Contrôler la qualité de trois sources de données avant leur ingestion dans Elasticsearch.

Les sources sont indépendantes et représentent deux catégories de données :
- Trafic réseau issu de CSE-CIC-IDS2018.
- Événements d'authentification simulés au format JSONL.
- Événements d'authentification simulés au format TXT.

## 2. Sources analysées

| Source | Fichier | Enregistrements |
|---|---|---:|
| CSV réseau | data/processed/network/ssh_bruteforce_final.csv | 500804 |
| JSONL | data/simulated/json/auth_events.jsonl | 1000 |
| TXT | data/simulated/txt/security_events.txt | 1000 |

Total : 502804 événements.

## 3. Contrôles réalisés

Les scripts vérifient :
- Le volume des données.
- La présence des champs obligatoires.
- Les identifiants dupliqués.
- Les valeurs manquantes sur les champs contrôlés.
- Les formats des horodatages.
- Les valeurs des statuts.
- La distribution des classes et scénarios.
- La cohérence entre les scénarios et les résultats d'authentification.
- La validité des adresses IP JSON.
- La séparation des identifiants JSON et TXT.

## 4. Résultats du CSV réseau

Le fichier contient 500804 événements et 17 colonnes.

Distribution :
- Benign : 406756 événements.
- SSH-Bruteforce : 94048 événements.

Anomalies identifiées :
- flow_packets_per_second : 2411 valeurs vides.
- flow_bytes_per_second : 902 valeurs vides.
- 902 enregistrements possèdent les deux valeurs vides.
- 1509 enregistrements possèdent uniquement le débit de paquets manquant.

Les 2411 événements concernés :
- Appartiennent à la classe Benign.
- Présentent flow_duration = 0.

Décision :
- Conserver les 500804 enregistrements.
- Préserver les valeurs manquantes.
- Représenter les débits absents par null lors de l'ingestion.
- Ne pas remplacer automatiquement les valeurs absentes par zéro.

## 5. Résultats JSON et TXT

Chaque source contient :
- 700 événements normaux.
- 100 échecs isolés.
- 100 événements brute_force.
- 100 événements password_spraying.

Les contrôles réalisés n'ont détecté aucune incohérence entre les scénarios et les statuts d'authentification.

Les deux sources possèdent chacune 1000 identifiants distincts et aucun identifiant commun.

## 6. Limites des contrôles

Les résultats concernent les règles implémentées et les données disponibles.

Les données JSON et TXT sont simulées.

Le CSV réseau ne contient pas les mêmes informations que les journaux d'authentification. Il ne permet pas de reconstituer les utilisateurs ou les tentatives individuelles de connexion.

La validation ne constitue pas une évaluation de la détection sur des journaux réels.

## 7. Scripts et rapports

Scripts :
- scripts/quality/check_sources.py
- scripts/quality/check_business_rules.py

Rapports :
- reports/quality/source_quality_report.json
- reports/quality/business_rules_report.json

## 8. Prochaine étape

Préparer l'ingestion des trois sources dans Elasticsearch.

Définir les mappings et les traitements adaptés à chaque format, puis vérifier les documents indexés dans Kibana.
