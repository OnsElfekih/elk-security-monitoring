# ELK Security

Plateforme académique de supervision et de détection
des événements de sécurité.

Le projet repose sur Elasticsearch, Logstash, Kibana,
Flask, MongoDB, Redis et un Detection Worker Python.

## Fonctionnalités

- Ingestion des fichiers CSV, TXT, JSON et JSONL.
- Validation et normalisation des événements.
- Dashboard de supervision.
- Visualisations Kibana.
- Recherche multicritère, plein texte et fuzzy.
- Pagination, historique et export CSV.
- Détection des attaques par règles métier.
- Détection des anomalies par Machine Learning.
- Gestion des alertes et suivi de leur traitement.
- Détection automatique toutes les 120 secondes.

## Préparer

Docker Engine et Compose doivent fonctionner sur Ubuntu.
Depuis ce dossier, copier .env.example vers .env puis valider le Compose.
Le kit utilise Elasticsearch, Kibana et Logstash à la même version 8.19.23.
Les services sont limités au poste local. La sécurité Elastic est
désactivée pour ce laboratoire local.

    cp .env.example .env
    docker compose config --quiet
    docker compose up -d elasticsearch mongo redis app
    docker compose ps

Attendre qu'Elasticsearch soit healthy. Les commandes HTTP ci-dessous
utilisent les ports par défaut du fichier .env.

    curl -fsS http://localhost:19200
    curl -fsS -X PUT http://localhost:19200/_index_template/security-events-template       -H 'Content-Type: application/json'       --data-binary @config/elasticsearch/security-template.json
    docker compose up -d logstash kibana
    python3 scripts/generate_sample.py
    curl -fsS http://localhost:5800/health
    curl -fsS 'http://localhost:19200/security-events/_count?pretty'
    docker compose exec mongo mongosh --quiet --eval 'db.adminCommand({ping:1})'
    docker compose exec redis redis-cli ping

L'index apparaît après lecture du fichier par Logstash, pas avant.
Le premier _count peut renvoyer 404 pendant l'ingestion.
Dans Kibana sur http://localhost:15601, créer la data view security-events*
avec @timestamp puis ouvrir Discover et choisir les 15 dernières minutes.

## Arrêter et reprendre

    docker compose stop
    docker compose start

## Validation

Les services et les fonctionnalités ont été testés
sur Ubuntu avec Docker Compose.

Les preuves de validation sont disponibles dans
docs/preuves et reports/validation.

### Template de recherche plein texte JSON

Avant la creation de l'index security-auth-json :

    curl -fsS -X PUT http://localhost:19200/_index_template/security-auth-json-template -H 'Content-Type: application/json' --data-binary @config/elasticsearch/security-auth-json-template.json

Le sous-champ event.original.search_words utilise l'analyseur simple pour separer les mots composes et permettre la recherche approximative.


## Détection hybride

Le moteur combine les règles métier R01 et R02
avec le modèle One-Class SVM V2.

Les événements SSH sont regroupés par source,
adresse IP et fenêtre de cinq minutes pour le ML.

Les règles métier utilisent des fenêtres glissantes.

Les alertes sont enregistrées dans MongoDB avec
un identifiant déterministe pour éviter les doublons.

## Reconstruction du modèle ML

Depuis la racine du dépôt :

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements-ml.txt
    bash reproducibility/ml/rebuild.sh

Après reconstruction réussie :

    WORK=$(cat data/temp/ml_rebuild_path.txt)
    mkdir -p models/ml
    cp -n "$WORK/models/ml/one_class_svm_v2.joblib" models/ml/

Consulter [la documentation ML](reproducibility/ml/README.md).

Cette reconstruction utilise des datasets synthétiques
préparés et des résultats intermédiaires conservés.
Elle ne réalise aucune ingestion dans Elasticsearch.

## Démarrage du Detection Worker

Prérequis : Elasticsearch et MongoDB disponibles,
index security-auth-json et security-auth-txt alimentés,
modèle One-Class SVM V2 installé.

    docker compose build detection-worker
    docker compose run --rm --no-deps detection-worker --once
    docker compose up -d detection-worker

Vérification :

    docker compose logs --tail=50 detection-worker
    curl -fsS http://localhost:5800/api/ml/status

## Interfaces

| Interface | URL |
|---|---|
| Application | http://localhost:5800 |
| Dashboard | http://localhost:5800/dashboard |
| Imports | http://localhost:5800/imports |
| Recherche | http://localhost:5800/recherche |
| Alertes et ML | http://localhost:5800/alertes |
| Kibana | http://localhost:15601 |
| Swagger | http://localhost:5800/swagger/ |

## Limites

Le système est un prototype académique.

Le modèle ML a été évalué sur des données synthétiques.
Les anomalies détectées nécessitent une validation humaine.
Le worker effectue une lecture complète des deux index
d'authentification à chaque cycle.

La sécurité Elasticsearch est désactivée dans ce
laboratoire local. Cette configuration ne convient
pas à un déploiement en production.
