# ELK Security

Kit de démarrage de la semaine 1. L'upload web, les dashboards, les alertes
et le modèle ML restent à développer. Les maquettes SVG ne sont pas
un fichier Figma natif. Elles peuvent être importées dans Figma.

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

Les fichiers Python ont été compilés, le générateur exécuté et les formats
YAML/JSON contrôlés pendant la préparation du kit. Aucun démarrage de la
stack Docker n'a été exécuté dans l'environnement de préparation.
Valider les services sur le poste Ubuntu avant de terminer les cartes Jira.

### Template de recherche plein texte JSON

Avant la creation de l'index security-auth-json :

    curl -fsS -X PUT http://localhost:19200/_index_template/security-auth-json-template -H 'Content-Type: application/json' --data-binary @config/elasticsearch/security-auth-json-template.json

Le sous-champ event.original.search_words utilise l'analyseur simple pour separer les mots composes et permettre la recherche approximative.
