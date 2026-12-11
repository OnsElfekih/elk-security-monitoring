# KAN-61 — Intégration du moteur hybride et des alertes

## Architecture

Elasticsearch fournit les événements SSH.

Le Detection Worker assure :

1. Extraction des événements JSON et TXT.
2. Validation et normalisation.
3. Construction des sept features ML.
4. Application des règles R01 et R02.
5. Prédiction One-Class SVM V2.
6. Fusion des détections.
7. Construction des alertes.
8. Enregistrement dans MongoDB.

## Détection hybride

Une observation est signalée si une règle métier
ou le modèle ML détecte une anomalie.

Les origines possibles sont :

- rules
- ml
- hybrid

## Automatisation

Le worker fonctionne dans un conteneur Docker dédié.

Intervalle entre les cycles : 120 secondes.

Les fenêtres ML couvrent cinq minutes avec un délai
de sécurité de 60 secondes avant leur prise en compte.

## Gestion des alertes

Le workflow comprend trois statuts :

- open
- acknowledged
- resolved

Les commentaires et les dates de traitement sont conservés
lors des détections suivantes.

## API

- GET /api/alerts
- GET /api/ml/status
- POST /api/alerts/{alert_id}/acknowledge
- POST /api/alerts/{alert_id}/resolve
- POST /api/alerts/{alert_id}/comments

## Résultats au 11 décembre 2026

- 6599 documents lus.
- 6579 événements analysés.
- 20 événements rejetés.
- 6162 fenêtres analysées.
- 21 fenêtres signalées par R01.
- 21 fenêtres signalées par R02.
- 43 anomalies ML.
- 43 alertes enregistrées.
- 42 alertes ouvertes.
- 1 alerte résolue.
- Aucun doublon observé.

Les alertes représentent des événements à examiner,
et non des attaques toutes confirmées.
