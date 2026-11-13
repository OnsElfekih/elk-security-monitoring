
import os

from flask import Flask, jsonify, request
from elasticsearch import Elasticsearch

# Initialisation de Flask
app = Flask(__name__)

# Connexion Elasticsearch
ES_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://elasticsearch:9200"
)

es = Elasticsearch(ES_URL)

# Index Elasticsearch disponibles
INDICES = {
    "network": "security-network",
    "json": "security-auth-json",
    "txt": "security-auth-txt"
}

# Champs utilisés pour la recherche textuelle
SEARCH_FIELDS = [
    "username",
    "source_ip",
    "message",
    "event.original",
    "event_type",
    "attack_label"
]


# Page d'accueil
@app.get("/")
def index():
    return jsonify({
        "project": "ELK Security",
        "stage": "S1"
    })


# Vérification de Flask
@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "component": "flask"
    }), 200


# Vérification de la connexion Elasticsearch
@app.get("/api/elasticsearch/health")
def elasticsearch_health():
    try:
        info = es.info()

        return jsonify({
            "status": "connected",
            "cluster_name": info["cluster_name"],
            "elasticsearch_version": info["version"]["number"]
        }), 200

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 503


# Recherche des événements
@app.get("/api/events")
def get_events():
    try:
        # Récupération des paramètres
        source = request.args.get(
            "source", ""
        ).strip().lower()

        attack_label = request.args.get(
            "attack_label", ""
        ).strip()

        status = request.args.get(
            "status", ""
        ).strip().lower()

        source_ip = request.args.get(
            "source_ip", ""
        ).strip()

        keyword = request.args.get(
            "q", ""
        ).strip()

        # Validation de la source
        if source and source not in INDICES:
            return jsonify({
                "status": "error",
                "message": "Source invalide",
                "allowed_sources": list(INDICES.keys())
            }), 400

        # Sélection des index
        if source:
            selected_indices = [INDICES[source]]
        else:
            selected_indices = list(INDICES.values())

        # Construction des filtres exacts
        filters = []

        # Filtre par catégorie d'attaque
        if attack_label:
            filters.append({
                "term": {
                    "attack_label.keyword": attack_label
                }
            })

        # Filtre par statut d'authentification
        if status:
            filters.append({
                "term": {
                    "status.keyword": status
                }
            })

        # Filtre par adresse IP
        if source_ip:
            filters.append({
                "term": {
                    "source_ip.keyword": source_ip
                }
            })

        # Construction de la requête Elasticsearch
        if keyword:
            query = {
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": keyword,
                                "fields": SEARCH_FIELDS,
                                "type": "phrase"
                            }
                        }
                    ],
                    "filter": filters
                }
            }

        elif filters:
            query = {
                "bool": {
                    "filter": filters
                }
            }

        else:
            query = {
                "match_all": {}
            }

        # Exécution de la recherche
        response = es.search(
            index=selected_indices,
            query=query,
            size=10,
            track_total_hits=True
        )

        # Préparation des résultats
        events = []

        for hit in response["hits"]["hits"]:
            events.append({
                "id": hit["_id"],
                "index": hit["_index"],
                "data": hit["_source"]
            })

        # Réponse JSON
        return jsonify({
            "status": "success",
            "source": source or "all",
            "keyword": keyword,
            "filters": {
                "attack_label": attack_label,
                "status": status,
                "source_ip": source_ip
            },
            "total": response["hits"]["total"]["value"],
            "count": len(events),
            "events": events
        }), 200

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 503
