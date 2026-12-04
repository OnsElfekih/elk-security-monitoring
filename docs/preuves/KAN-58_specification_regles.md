# KAN-58 — Spécification des règles de détection

Date : 04/12/2026
Projet : ELK Security Monitoring
Parent Jira : KAN-6
Ticket suivant : KAN-59

## 1. Objectif

Définir les règles de détection des attaques
brute force SSH et password spraying.

Réutiliser les seuils et scénarios validés
dans KAN-41 avant l'implémentation de KAN-59.

## 2. Sources de données

Index Elasticsearch :
- security-auth-json
- security-auth-txt

Nombre d'événements :
- JSON : 1029
- TXT : 1032
- Total : 2061

Échecs :
- JSON : 309
- TXT : 310
- Total : 619

Échecs exploitables :
- JSON : 308
- TXT : 310
- Total : 618

Deux événements JSON ne disposent pas
de source_ip, username et service.

Ils seront exclus de la détection,
mais conservés dans Elasticsearch.

## 3. Champs nécessaires

Champs obligatoires :
- @timestamp
- source_ip
- username
- status
- event_id
- service

Champs complémentaires :
- source_dataset
- scenario

Le champ scenario est utilisé uniquement
pour évaluer les détections.

Il ne doit jamais déclencher une alerte.

## 4. R01 — Brute force SSH

Objectif :
Détecter les échecs répétés sur un compte.

Conditions :
- service = ssh
- status dans [failure, failed]
- Même source_ip
- Même username
- Au moins 5 échecs
- Fenêtre glissante de 120 secondes

Résultat :
Détection brute_force associée
à l'IP, au compte et à la fenêtre.

Le seuil est inclusif :
5 échecs en 120 secondes déclenchent R01.

4 échecs ne déclenchent pas R01.

## 5. R02 — Password spraying

Objectif :
Détecter les tentatives d'une même IP
contre plusieurs comptes.

Conditions :
- service = ssh
- status dans [failure, failed]
- Même source_ip
- Au moins 5 usernames distincts
- Fenêtre glissante de 300 secondes

Résultat :
Détection password_spraying associée
à l'IP, aux comptes et à la fenêtre.

Le seuil est inclusif :
5 comptes distincts en 300 secondes
déclenchent R02.

5 échecs sur un seul compte ne suffisent pas.

## 6. Fenêtres temporelles

Les événements sont triés par @timestamp.

Les dates sont interprétées en UTC.

R01 :
date_dernier - date_premier <= 120 s

R02 :
date_dernier - date_premier <= 300 s

Utiliser des fenêtres glissantes.

Les événements hors fenêtre ne contribuent
pas au seuil de la fenêtre examinée.

## 7. Qualité et filtrage

Avant la détection :

1. Sélectionner les deux index d'authentification.
2. Conserver uniquement service = ssh.
3. Conserver status = failure ou failed.
4. Vérifier les champs obligatoires.
5. Écarter les événements incomplets.
6. Contrôler les doublons avec event_id.
7. Trier les événements par @timestamp.

Ne pas utiliser les logs CSV réseau.

Ne pas inventer les IP ou utilisateurs absents.

Les événements écartés restent disponibles
pour le Dashboard et le contrôle qualité.

## 8. Doublons

Contrôle Elasticsearch effectué :

- JSON : 0 event_id répété dans l'index.
- TXT : 0 event_id répété dans l'index.

La déduplication doit éviter de compter
plusieurs fois le même événement.

KAN-59 devra vérifier également les
identifiants entre les deux index.

## 9. Scénarios de validation

| Test | Scénario | Attendu |
|---|---|---|
| T01 | 4 échecs même IP et compte en 2 min | Pas R01 |
| T02 | 5 échecs même IP et compte en 2 min | R01 |
| T03 | 5 échecs répartis sur plus de 2 min | Pas R01 si aucune fenêtre de 2 min ne contient 5 échecs |
| T04 | 4 comptes distincts en 5 min | Pas R02 |
| T05 | 5 comptes distincts en 5 min | R02 |
| T06 | 5 comptes ciblés sur plus de 5 min | Pas R02 si aucune fenêtre de 5 min ne contient 5 comptes |
| T07 | 5 échecs sur un seul compte en 5 min | Pas R02 |
| T08 | 5 connexions réussies | Aucune détection |
| T09 | Événement sans IP ou username | Exclu |
| T10 | Même event_id présent plusieurs fois | Compter une fois |
| T11 | Plusieurs IP, chacune sous le seuil | Aucune détection |
| T12 | Événements JSON et TXT | Appliquer les mêmes règles |
| T13 | Service différent de ssh | Exclu |

## 10. Référence KAN-41

Jeu de référence :
- 1000 événements JSON
- 1000 événements TXT

Scénarios par source :
- 700 connexions normales
- 100 échecs isolés
- 100 événements brute force
- 100 événements password spraying

Résultats du script de validation KAN-41 :
- Précision : 1.0
- Rappel : 1.0
- F1-score : 1.0

Ces performances concernent uniquement
les données synthétiques de KAN-41.

Script :
scripts/detection/validate_scenarios.py

Rapport :
reports/scenarios/validation_results.json

## 11. Préparation de KAN-59

KAN-59 devra :

- Implémenter R01 et R02.
- Appliquer les fenêtres glissantes.
- Gérer les événements incomplets.
- Contrôler les doublons.
- Exécuter les scénarios T01 à T13.
- Mesurer les faux positifs.
- Documenter les résultats.

La présente fiche définit les règles.
Elle ne constitue pas une validation
de leur implémentation dans Elasticsearch.

## 12. Conclusion

Les champs nécessaires ont été identifiés.

Les seuils et fenêtres sont définis.

Les scénarios de référence sont disponibles.

KAN-58 : spécification préparée pour validation.
