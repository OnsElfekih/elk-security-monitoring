# KAN-53 — Catalogue des KPI de sécurité

Projet : ELK Security Monitoring
Phase : EPIC 5 — KPI Elasticsearch et dashboards Kibana
Date de validation : 26 novembre 2026

## 1. Objectif

Définir les indicateurs de sécurité à partir des événements
indexés dans Elasticsearch.

Sources utilisées :
- security-network
- security-auth-json
- security-auth-txt

## 2. Volumétrie des données

| Source | Événements |
|---|---:|
| security-network | 500806 |
| security-auth-json | 1004 |
| security-auth-txt | 1002 |
| Total | 502812 |

Période couverte : du 7 au 14 novembre 2026.

## 3. KPI réseau

### KPI-01 — Total des événements

Formule : nombre de documents dans les trois index.

Résultat : 502812.

### KPI-02 — Événements bénins

Filtre : attack_label.keyword = Benign

Résultat : 406758.

### KPI-03 — Attaques SSH-Bruteforce

Filtre : attack_label.keyword = SSH-Bruteforce

Résultat : 94048.

### KPI-04 — Taux d'attaques réseau

Formule :
Nombre d'attaques SSH-Bruteforce / Total des événements réseau * 100

Résultat de référence : environ 18,78 %.

## 4. KPI d'authentification

Sources :
- security-auth-json
- security-auth-txt

### KPI-05 — Authentifications réussies

Filtre : status.keyword = success

Résultat : 1405.

### KPI-06 — Authentifications échouées

Filtre : status.keyword IN [failure, failed]

Résultat : 601.

Les valeurs failure et failed doivent être regroupées.

### KPI-07 — Taux de réussite

Formule :
Authentifications réussies / Total des authentifications * 100

Résultat : 70,04 %.

### KPI-08 — Taux d'échec

Formule :
Authentifications échouées / Total des authentifications * 100

Résultat : 29,96 %.

## 5. KPI des adresses IP

### KPI-09 — Nombre d'IP associées aux échecs

Agrégation : cardinality sur source_ip.keyword.

Résultat : 125 IP distinctes estimées.

### KPI-10 — Top 10 des IP suspectes

Agrégation : terms sur source_ip.keyword,
avec filtre status.keyword IN [failure, failed].

Résultat :
Les dix premières IP retournées comptent chacune 10 échecs.

Validation :
- doc_count_error_upper_bound = 0
- 600 échecs possèdent une adresse IP
- 1 échec ne possède pas d'adresse IP

Événement sans IP :
- Index : security-auth-json
- Identifiant : TEST-JSON-002
- Statut : failed

Cet événement reste inclus dans le taux d'échec,
mais est exclu du classement des IP.

## 6. KPI temporels

### KPI-11 — Attaques SSH par jour

Agrégation Elasticsearch :
date_histogram sur @timestamp,
avec calendar_interval = day.

Résultat :
- 2026-11-12 : 94048 attaques SSH-Bruteforce.

Limite :
Les attaques SSH du dataset sont concentrées sur une seule journée.
Le résultat ne permet pas d'évaluer une tendance sur plusieurs jours.

## 7. Règles de calcul

- Utiliser uniquement les index du projet.
- Éviter les index internes Elasticsearch et Kibana.
- Regrouper failure et failed.
- Conserver les événements avec valeurs manquantes
  dans les totaux lorsqu'ils répondent aux filtres.
- Exclure les IP absentes des classements par IP.
- Utiliser la période des événements, pas la date d'exécution.
- Utiliser track_total_hits lorsque le nombre exact
  de résultats d'une recherche est nécessaire.

## 8. Validation

- Trois index accessibles.
- Total de 502812 événements confirmé.
- Répartition des attaques validée.
- Statuts d'authentification contrôlés par source.
- Comptage des IP vérifié avec une erreur de comptage nulle.
- Événement sans adresse IP identifié.
- Agrégation temporelle testée.

## 9. Prochaine étape

KAN-54 — Construire les agrégations Elasticsearch.

Travaux prévus :
- Implémenter les requêtes des KPI.
- Centraliser leur exécution.
- Préparer leur exploitation dans Kibana.
- Tester les résultats avec les valeurs de référence.
