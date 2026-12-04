# KAN-59 — Implémentation et validation des règles

Date : 04/12/2026
Projet : ELK Security Monitoring
Ticket : KAN-59
Parent : KAN-6

## 1. Objectif

Implémenter et tester deux règles :
- R01 : Brute force SSH
- R02 : Password spraying

Les règles sont basées sur la spécification KAN-58.

## 2. Fichiers développés

Module Python :
scripts/detection/kan59_rules.py

Tests :
tests/test_kan59_rules.py
tests/test_kan59_spraying.py

Référence :
scripts/detection/validate_scenarios.py

Le script de KAN-41 est conservé sans modification.

## 3. R01 — Brute force SSH

Conditions :
- service = ssh
- status = failure ou failed
- même source_ip
- même username
- au moins 5 échecs
- fenêtre glissante de 120 secondes

La règle retourne les event_id détectés.

## 4. R02 — Password spraying

Conditions :
- service = ssh
- status = failure ou failed
- même source_ip
- au moins 5 usernames distincts
- fenêtre glissante de 300 secondes

La règle retourne les event_id détectés.

## 5. Contrôles de qualité

Les règles :
- vérifient les champs obligatoires
- excluent les événements incomplets
- normalisent les horodatages en UTC
- éliminent les doublons par event_id
- utilisent uniquement les échecs SSH

Le champ scenario ne participe pas
au déclenchement des règles.

## 6. Tests unitaires

Commande :

python3 -m unittest discover -s tests -p "test_kan59*.py" -v

Résultats :
- R01 : 10 tests réussis
- R02 : 12 tests réussis
- Total : 22 tests réussis
- Échecs : 0

Cas vérifiés :
- seuil inférieur
- seuil atteint
- événements hors fenêtre
- limites exactes de 120 et 300 secondes
- statuts failure et failed
- connexions réussies
- événements incomplets
- doublons event_id
- plusieurs adresses IP
- sources JSON et TXT
- service non SSH

## 7. Comparaison avec KAN-41

Données synthétiques :
- JSON : 1000 événements
- TXT : 1000 événements

Résultats :

| Source | Règle | KAN-41 | KAN-59 | Identique |
|---|---|---:|---:|---|
| JSON | R01 | 100 | 100 | Oui |
| JSON | R02 | 100 | 100 | Oui |
| TXT | R01 | 100 | 100 | Oui |
| TXT | R02 | 100 | 100 | Oui |

Comparaisons réussies : 4/4.

Sur le jeu synthétique étiqueté :
- TP : 100 par règle et par source
- FP : 0
- FN : 0
- Précision : 1.0
- Rappel : 1.0
- F1-score : 1.0

## 8. Validation Elasticsearch

Index analysés :
- security-auth-json
- security-auth-txt

Requêtes Elasticsearch en lecture seule.

| Indicateur | JSON | TXT | Total |
|---|---:|---:|---:|
| Documents | 1029 | 1032 | 2061 |
| Échecs | 309 | 310 | 619 |
| Échecs exploitables | 308 | 310 | 618 |
| R01 détectés | 100 | 100 | 200 |
| R02 détectés | 100 | 100 | 200 |

## 9. Analyse globale

R01 :
- 200 événements détectés
- 20 couples IP/utilisateur concernés

R02 :
- 200 événements détectés
- 20 adresses IP concernées

Contrôles complémentaires :
- Doublons inter-index : 0
- Événements R01 et R02 communs : 0
- Échecs exploitables non détectés : 218

Aucune modification des index Elasticsearch.

## 10. Limites

Les résultats de précision et F1-score
proviennent du jeu synthétique KAN-41.

Les 2061 documents Elasticsearch
ne disposent pas tous d'une étiquette
de référence exploitable.

Les détections Elasticsearch ne peuvent
donc pas toutes être considérées
comme des attaques confirmées.

Le nombre d'événements détectés
ne correspond pas nécessairement
au nombre d'attaques distinctes.

Les règles fonctionnent actuellement
dans un module Python.

L'intégration aux alertes et à
l'interface est hors périmètre KAN-59.

## 11. Reproductibilité

Exécuter les tests :

python3 -m unittest discover -s tests -p "test_kan59*.py" -v

Données de référence :

data/simulated/json/auth_events.jsonl
data/simulated/txt/security_events.txt

Rapport KAN-41 :

reports/scenarios/validation_results.json

La validation Elasticsearch utilise
les index security-auth-json et
security-auth-txt avec le module
scripts/detection/kan59_rules.py.

## 12. Conclusion

Les deux règles sont implémentées.

Les 22 tests unitaires ont réussi.

Les quatre comparaisons avec KAN-41
ont produit des résultats identiques.

La validation en lecture seule
sur Elasticsearch a réussi.

KAN-59 : validation technique réalisée.
