import csv
import io
import re
import math
import os
import yaml
import json
from elasticsearch import Elasticsearch, NotFoundError
from flask import Flask, jsonify, request, render_template_string, Response, stream_with_context
from pathlib import Path
from uuid import uuid4
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from datetime import datetime
import time
from datetime import timezone
from pymongo import MongoClient
from pymongo.errors import PyMongoError
# ============================================================
# 1. INITIALISATION FLASK ET ELASTICSEARCH
# ============================================================

app = Flask(__name__)
from dashboard_routes import bp_dashboard
app.register_blueprint(bp_dashboard)
from kibana_routes import bp_kibana
app.register_blueprint(bp_kibana)
from imports_routes import bp_imports
app.register_blueprint(bp_imports)
from imports_delete_routes import bp_imports_delete
app.register_blueprint(bp_imports_delete)
from search_routes import bp_search
app.register_blueprint(bp_search)
from alertes_routes import bp_alertes
app.register_blueprint(bp_alertes)
from auth import init_app
init_app(app)
from admin import init_admin
init_admin(app)

# No application-level file size limit: the user explicitly requested this.
# Large uploads still depend on available memory, disk and upstream limits.

@app.errorhandler(RequestEntityTooLarge)
def handle_file_too_large(error):
    return jsonify({"error": "Requête trop volumineuse pour le serveur"}), 413

UPLOAD_DIR = Path("/data/inbox")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"csv", "json", "jsonl", "txt"}

CSV_COLUMNS = [
    "event_id", "event_type", "event_category",
    "source_dataset", "is_duplicate", "destination_port",
    "network_protocol", "flow_duration",
    "total_forward_packets", "total_backward_packets",
    "total_forward_bytes", "total_backward_bytes",
    "flow_bytes_per_second", "flow_packets_per_second",
    "syn_flag_count", "rst_flag_count", "attack_label"
]

CSV_INTEGER_FIELDS = [
    "destination_port", "network_protocol", "flow_duration",
    "total_forward_packets", "total_backward_packets",
    "total_forward_bytes", "total_backward_bytes",
    "syn_flag_count", "rst_flag_count"
]

CSV_FLOAT_FIELDS = [
    "flow_bytes_per_second", "flow_packets_per_second"
]

TXT_PATTERN = re.compile(
    r"^(\S+) (\S+) sshd\[(\d+)\]: "
    r"(Accepted|Failed) password for (\w+) from "
    r"(\d{1,3}(?:\.\d{1,3}){3}) port (\d+) ssh2 "
    r"event_id=(\S+) source_dataset=simulated_auth_txt "
    r"scenario=(\S+)$"
)


def validate_csv(content):
    try:
        reader = csv.DictReader(io.StringIO(content))
        if reader.fieldnames != CSV_COLUMNS:
            return "En-tête CSV invalide"

        count = 0
        for row in reader:
            count += 1

            if None in row or any(
                value is None or not value.strip()
                for value in row.values()
            ):
                return f"Ligne CSV {count + 1} invalide"

            if row["source_dataset"] != "cicids2018_ssh_bruteforce":
                return f"Source CSV invalide à la ligne {count + 1}"

            try:
                for field in CSV_INTEGER_FIELDS:
                    int(row[field])
                for field in CSV_FLOAT_FIELDS:
                    float(row[field])
            except ValueError:
                return f"Valeur numérique invalide à la ligne {count + 1}"

        if count == 0:
            return "CSV sans données"

        return None

    except (csv.Error, UnicodeError):
        return "Contenu CSV invalide"


def validate_txt(content):
    lines = content.splitlines()

    if not lines:
        return "TXT sans données"

    for number, line in enumerate(lines, start=1):
        match = TXT_PATTERN.fullmatch(line)

        if not match:
            return f"Format SSH invalide à la ligne {number}"

        try:
            datetime.fromisoformat(match.group(1))
        except ValueError:
            return f"Date invalide à la ligne {number}"

    return None


@app.route("/api/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "Aucun fichier fourni"}), 400

    if len(list(request.files.items(multi=True))) != 1:
        return jsonify(error="Sélectionnez un seul fichier."), 400

    file = request.files["file"]

    if not file.filename:
        return jsonify({"error": "Nom de fichier vide"}), 400

    filename = secure_filename(file.filename)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({"error": "Format non autorisé"}), 400

    file.stream.seek(0, 2)
    file_size = file.stream.tell()
    file.stream.seek(0)

    if file_size == 0:
        return jsonify({"error": "Fichier vide"}), 400

    subdirectories = {
        "csv": "network",
        "json": "json",
        "jsonl": "json",
        "txt": "txt"
    }

    target_dir = UPLOAD_DIR / subdirectories[extension]
    target_dir.mkdir(parents=True, exist_ok=True)

    stored_extension = "jsonl" if extension == "json" else extension
    stored_name = f"upload_{uuid4().hex}.{stored_extension}"
    destination = target_dir / stored_name

    if extension == "json":
        try:
            data = json.load(file.stream)

            if isinstance(data, dict):
                events = [data]
            elif isinstance(data, list):
                events = data
            else:
                return jsonify({
                    "error": "Le JSON doit contenir un objet ou un tableau d'objets"
                }), 400

            if not events or not all(isinstance(event, dict) for event in events):
                return jsonify({
                    "error": "Le JSON doit contenir au moins un objet valide"
                }), 400

            with destination.open("w", encoding="utf-8") as output:
                for event in events:
                    output.write(json.dumps(event, ensure_ascii=False) + "\n")

        except (ValueError, UnicodeDecodeError):
            return jsonify({"error": "Contenu JSON invalide"}), 400

    else:
        if extension in {"csv", "txt"}:
            try:
                content = file.stream.read().decode("utf-8")
            except UnicodeDecodeError:
                return jsonify({
                    "error": "Encodage UTF-8 invalide"
                }), 400

            if extension == "csv":
                validation_error = validate_csv(content)
            else:
                validation_error = validate_txt(content)

            if validation_error:
                return jsonify({
                    "error": validation_error
                }), 400

            file.stream.seek(0)

        file.save(destination)

    return jsonify({
        "message": "Fichier reçu",
        "filename": filename,
        "stored_name": stored_name,
        "status": "uploaded",
        "converted_to_jsonl": extension == "json"
    }), 201


# Chargement de la documentation OpenAPI 3
with open("/app/docs/api/openapi.yaml", "r", encoding="utf-8") as file:
    openapi_spec = yaml.safe_load(file)


# Spécification OpenAPI
@app.get("/openapi.json")
def openapi_json():
    return jsonify(openapi_spec)


# Interface Swagger UI
@app.get("/swagger/")
def swagger_ui():
    return render_template_string("""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <title>ELK Security Monitoring API</title>
        <link rel="stylesheet"
              href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
    </head>
    <body>
        <div id="swagger-ui"></div>

        <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>

        <script>
            window.onload = function() {
                SwaggerUIBundle({
                    url: "/openapi.json",
                    dom_id: "#swagger-ui",
                    deepLinking: true,
                    presets: [
                        SwaggerUIBundle.presets.apis
                    ],
                    layout: "BaseLayout"
                });
            };
        </script>
    </body>
    </html>
    """)


ES_URL = os.getenv(
    "ELASTICSEARCH_URL",
    "http://elasticsearch:9200"
)

es = Elasticsearch(ES_URL)

# ============================================================
# CONNEXION MONGODB - HISTORIQUE DES RECHERCHES
# ============================================================

MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://mongo:27017/elksecurity"
)

mongo_client = MongoClient(
    MONGO_URI,
    serverSelectionTimeoutMS=2000
)

mongo_db = mongo_client.get_default_database()
app.extensions["mongo_db"] = mongo_db
search_history_collection = mongo_db["search_history"]


def save_search_history(
    source,
    attack_label,
    status,
    source_ip,
    keyword,
    total,
    duration_ms,
    extra_filters,
    full_text=""
):
    document = {
        "searched_at": datetime.now(timezone.utc),
        "source": source,
        "filters": {
            "attack_label": attack_label,
            "status": status,
            "source_ip": source_ip,
            **extra_filters
        },
        "keyword": keyword,
        "full_text": full_text,
        "total": total,
        "duration_ms": round(duration_ms, 2)
    }

    try:
        search_history_collection.insert_one(document)
    except PyMongoError as error:
        app.logger.warning(
            "Historique MongoDB non enregistré : %s",
            error
        )


# ============================================================
# 2. CONFIGURATION DES INDEX
# ============================================================

INDICES = {
    "network": "security-network",
    "json": "security-auth-json",
    "txt": "security-auth-txt"
}

SEARCH_FIELDS = [
    "username",
    "source_ip",
    "message",
    "event.original",
    "event_type",
    "attack_label"
]

ALLOWED_SIZES = [10, 20, 50]
MAX_RESULT_WINDOW = 10000


FULL_TEXT_FIELDS = SEARCH_FIELDS + [
    "event.original.search_words", "service", "status", "scenario",
    "event_category", "action", "hostname", "source_file", "event_id"
]


def full_text_clauses(text):
    """Chaque mot peut être dans un champ différent, une phrase reste dans le même champ."""
    for phrase, word in re.findall(r'"([^"]*)"|([^"\s]+)', text):
        if phrase.strip():
            yield {"multi_match": {
                "query": phrase.strip(), "fields": FULL_TEXT_FIELDS, "type": "phrase"
            }}
        elif re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", word):
            yield {"term": {"source_ip.keyword": word}}
        elif word:
            match = {"query": word, "fields": FULL_TEXT_FIELDS, "operator": "and"}
            alternatives = [{"multi_match": {**match, "type": "bool_prefix"}}]
            # Éviter les corrections approximatives sur les nombres et identifiants.
            if word.isalpha() and len(word) >= 4:
                alternatives.append({"multi_match": {**match, "fuzziness": "AUTO"}})
            yield {"bool": {"should": alternatives, "minimum_should_match": 1}}


def event_filters(args):
    """Filtres communs à la consultation, à l'historique et à l'export."""
    values = {key: args.get(key, "").strip() for key in ("level", "service", "start", "end")}
    bounds = {}
    for key, op in (("start", "gte"), ("end", "lt")):
        if not values[key]:
            continue
        try:
            instant = datetime.fromisoformat(values[key])
            if instant.tzinfo is None:
                raise ValueError
            bounds[op] = instant.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            raise ValueError(f"{key} doit être une date ISO 8601 avec fuseau horaire") from None
        values[key] = bounds[op].isoformat().replace("+00:00", "Z")
    if len(bounds) == 2 and bounds["gte"] >= bounds["lt"]:
        raise ValueError("Le début doit précéder la fin de la période.")

    clauses = []
    key = args.get("import_id", "").strip().lower()
    if key:
        if not re.fullmatch("[a-f0-9]{32}", key):
            raise ValueError("Identifiant d’import invalide.")
        values["import_id"] = key
        clauses.append({"term": {"import_id.keyword": key}})
    if bounds:
        clauses.append({"range": {"@timestamp": {op: dt.isoformat() for op, dt in bounds.items()}}})
    for field in ("level", "service"):
        value = values[field]
        if value == "__missing__":
            clauses.append({"bool": {"must_not": {"exists": {"field": field}}}})
        elif value:
            clauses.append({"term": {f"{field}.keyword": {"value": value, "case_insensitive": True}}})
    return values, clauses


def build_combined_search_query(
    attack_label="",
    status="",
    source_ip="",
    keyword="",
    search_mode="auto",
    extra_clauses=None,
    full_text=""
):
    # Recherche automatique pour l'interface.
    automatic = search_mode == "auto"

    existing_query = build_search_query(
        attack_label=attack_label,
        status=status,
        source_ip=source_ip,
        keyword="" if automatic else keyword,
        search_mode="exact" if automatic else search_mode
    )

    must_queries = [existing_query]

    must_queries.extend(full_text_clauses(full_text))
    if automatic:
        must_queries.extend(full_text_clauses(keyword))

    if len(must_queries) == 1 and not extra_clauses:
        return existing_query

    return {
        "bool": {
            "must": must_queries,
            "filter": extra_clauses or []
        }
    }


def build_search_query(
    attack_label="",
    status="",
    source_ip="",
    keyword="",
    search_mode="exact"
):
    filters = []

    if attack_label:
        filters.append({
            "term": {"attack_label.keyword": attack_label}
        })

    if status:
        if status in ("failure", "failed"):
            filters.append({
                "terms": {
                    "status.keyword": ["failure", "failed"]
                }
            })
        else:
            filters.append({
                "term": {"status.keyword": status}
            })

    if source_ip:
        filters.append({
            "term": {"source_ip.keyword": source_ip}
        })

    if keyword:
        if search_mode == "exact":
            text_query = {
                "multi_match": {
                    "query": keyword,
                    "fields": SEARCH_FIELDS,
                    "type": "phrase"
                }
            }

        elif search_mode == "partial":
            text_query = {
                "multi_match": {
                    "query": keyword,
                    "fields": SEARCH_FIELDS,
                    "type": "bool_prefix"
                }
            }

        elif search_mode == "fuzzy":
            text_query = {
                "multi_match": {
                    "query": keyword,
                    "fields": SEARCH_FIELDS,
                    "type": "best_fields",
                    "fuzziness": "AUTO"
                }
            }

        else:
            raise ValueError("Mode de recherche invalide")

        return {
            "bool": {
                "must": [text_query],
                "filter": filters
            }
        }

    if filters:
        return {
            "bool": {
                "filter": filters
            }
        }

    return {"match_all": {}}


# ============================================================
# 3. PAGE D'ACCUEIL
# ============================================================

@app.get("/")
def index():
    return jsonify({
        "project": "ELK Security",
        "stage": "S1",
        "api": "Security Events API"
    }), 200


# ============================================================
# 4. HEALTH CHECK FLASK
# ============================================================

@app.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "component": "flask"
    }), 200


# ============================================================
# 5. HEALTH CHECK ELASTICSEARCH
# ============================================================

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


# ============================================================
# 6. RECHERCHE, FILTRES, PAGINATION ET TRI
# ============================================================

@app.get("/api/events")
def get_events():
    try:
        # ----------------------------------------------------
        # Parametres de recherche
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # Parametres de pagination
        # ----------------------------------------------------

        try:
            page = int(request.args.get("page", "1"))
            size = int(request.args.get("size", "50"))

        except ValueError:
            return jsonify({
                "status": "error",
                "message": "page et size doivent etre des entiers"
            }), 400

        if page < 1:
            return jsonify({
                "status": "error",
                "message": "page doit etre superieur ou egal a 1"
            }), 400

        if size not in ALLOWED_SIZES:
            return jsonify({
                "status": "error",
                "message": "size doit etre 10, 20 ou 50"
            }), 400

        offset = (page - 1) * size

        if offset + size > MAX_RESULT_WINDOW:
            return jsonify({
                "status": "error",
                "message": (
                    "Pagination limitee aux 10000 premiers "
                    "resultats. Utiliser search_after pour "
                    "une pagination plus profonde."
                )
            }), 400

        # ----------------------------------------------------
        # Parametres de tri
        # ----------------------------------------------------

    
        search_mode = request.args.get(
            "search_mode", "exact"
        ).strip().lower()

        if search_mode not in ("exact", "partial", "fuzzy"):
            return jsonify({
                "status": "error",
                "message": "search_mode doit etre exact, partial ou fuzzy"
            }), 400

        sort_by = request.args.get(
            "sort_by", "id"
        ).strip().lower()

        order = request.args.get(
            "order", "asc"
        ).strip().lower()

        if sort_by not in ["id", "timestamp"]:
            return jsonify({
                "status": "error",
                "message": "sort_by doit etre id ou timestamp"
            }), 400

        if order not in ["asc", "desc"]:
            return jsonify({
                "status": "error",
                "message": "order doit etre asc ou desc"
            }), 400

        # ----------------------------------------------------
        # Validation de la source
        # ----------------------------------------------------

        if source and source not in INDICES:
            return jsonify({
                "status": "error",
                "message": "Source invalide",
                "allowed_sources": list(INDICES.keys())
            }), 400

        if source:
            selected_indices = [INDICES[source]]
        else:
            selected_indices = list(INDICES.values())

        # ----------------------------------------------------
        # Construction de la requete Elasticsearch
        # ----------------------------------------------------

        try:
            extra_filters, extra_clauses = event_filters(request.args)
        except ValueError as error:
            return jsonify(status="error", message=str(error)), 400

        query = build_combined_search_query(
            extra_clauses=extra_clauses,
            full_text=request.args.get("full_text", "").strip(),
            attack_label=attack_label,
            status=status,
            source_ip=source_ip,
            keyword=keyword,
            search_mode=search_mode if request.args.get("search_mode") else "auto"
        )

        # ----------------------------------------------------
        # Construction du tri
        # ----------------------------------------------------

        if sort_by == "timestamp":
            sort = [
                {
                    "@timestamp": {
                        "order": order
                    }
                },
                {
                    "_index": {
                        "order": "asc"
                    }
                },
                {
                    "event_id.keyword": {
                        "order": order
                    }
                }
            ]

        else:
            sort = [
                {
                    "_index": {
                        "order": "asc"
                    }
                },
                {
                    "event_id.keyword": {
                        "order": order
                    }
                }
            ]
        # ----------------------------------------------------
        # Execution de la recherche
        # ----------------------------------------------------

        start_time = time.perf_counter()

        response = es.search(
            index=selected_indices,
            query=query,
            from_=offset,
            size=size,
            sort=sort,
            track_total_hits=True
        )

        duration_ms = (time.perf_counter() - start_time) * 1000

        # ----------------------------------------------------
        # Preparation des evenements
        # ----------------------------------------------------

        events = []

        for hit in response["hits"]["hits"]:
            events.append({
                "id": hit["_id"],
                "index": hit["_index"],
                "data": hit["_source"]
            })

        # ----------------------------------------------------
        # Calcul de la pagination
        # ----------------------------------------------------


        total = response["hits"]["total"]["value"]

        # Enregistrer la recherche dans MongoDB
        save_search_history(
            source=source or "all",
            attack_label=attack_label,
            status=status,
            source_ip=source_ip,
            keyword=keyword,
            full_text=request.args.get("full_text", "").strip(),
            total=total,
            extra_filters=extra_filters,
            duration_ms=duration_ms
        )

        total_pages = math.ceil(min(total, MAX_RESULT_WINDOW) / size)

        pagination = {
            "page": page,
            "size": size,
            "total_pages": total_pages,
            "window_limit": MAX_RESULT_WINDOW,
            "has_next": page < total_pages,
            "has_previous": page > 1
        }

        # ----------------------------------------------------
        # Reponse JSON
        # ----------------------------------------------------

        return jsonify({
            "status": "success",
            "source": source or "all",
            "keyword": keyword,
            "filters": {
                "attack_label": attack_label,
                "status": status,
                "source_ip": source_ip,
                **extra_filters
            },
            "sorting": {
                "sort_by": sort_by,
                "order": order
            },
            "total": total,
            "count": len(events),
            "pagination": pagination,
            "events": events
        }), 200

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 503


# ============================================================
# 7. EXPORT CSV DES EVENEMENTS
# ============================================================

@app.get("/api/events/export")
def export_events():
    source = request.args.get("source", "").strip().lower()
    attack_label = request.args.get("attack_label", "").strip()
    status = request.args.get("status", "").strip().lower()
    source_ip = request.args.get("source_ip", "").strip()
    keyword = request.args.get("q", "").strip()


    search_mode = request.args.get(
        "search_mode", "exact"
    ).strip().lower()

    if search_mode not in ("exact", "partial", "fuzzy"):
        return jsonify({
            "status": "error",
            "message": "search_mode doit etre exact, partial ou fuzzy"
        }), 400

    sort_by = request.args.get("sort_by", "id").strip().lower()
    order = request.args.get("order", "asc").strip().lower()

    if source and source not in INDICES:
        return jsonify({
            "status": "error",
            "message": "Source invalide"
        }), 400

    if sort_by not in ("id", "timestamp"):
        return jsonify({
            "status": "error",
            "message": "sort_by doit etre id ou timestamp"
        }), 400

    if order not in ("asc", "desc"):
        return jsonify({
            "status": "error",
            "message": "order doit etre asc ou desc"
        }), 400

    selected_indices = (
        [INDICES[source]] if source else list(INDICES.values())
    )

    try:
        extra_filters, extra_clauses = event_filters(request.args)
    except ValueError as error:
        return jsonify(status="error", message=str(error)), 400

    query = build_combined_search_query(
        extra_clauses=extra_clauses,
        full_text=request.args.get("full_text", "").strip(),
        attack_label=attack_label,
        status=status,
        source_ip=source_ip,
        keyword=keyword,
        search_mode=search_mode if request.args.get("search_mode") else "auto"
    )

    if sort_by == "timestamp":
        sort = [
            {"@timestamp": {"order": order}},
            {"_index": {"order": "asc"}},
            {"event_id.keyword": {"order": order}}
        ]
    else:
        sort = [
            {"_index": {"order": "asc"}},
            {"event_id.keyword": {"order": order}}
        ]

    # Ouverture du point-in-time avant de commencer la reponse.
    try:
        pit = es.open_point_in_time(
            index=selected_indices,
            keep_alive="2m"
        )
        pit_id = pit["id"]
    except Exception:
        return jsonify({
            "status": "error",
            "message": "Elasticsearch indisponible"
        }), 503

    columns = [
        "id",
        "index",
        "@timestamp",
        "event_id",
        "event_type",
        "event_category",
        "source_dataset",
        "attack_label",
        "level",
        "service",
        "status",
        "username",
        "source_ip",
        "destination_port",
        "network_protocol",
        "message"
    ]

    def generate_csv():
        current_pit_id = pit_id
        search_after = None
        output = io.StringIO()
        writer = csv.writer(output)

        try:
            # BOM UTF-8 pour faciliter l'ouverture dans Excel.
            yield "\ufeff"

            writer.writerow(columns)
            yield output.getvalue()
            output.seek(0)
            output.truncate(0)

            while True:
                search_args = {
                    "query": query,
                    "size": 1000,
                    "sort": sort,
                    "pit": {
                        "id": current_pit_id,
                        "keep_alive": "2m"
                    }
                }

                if search_after is not None:
                    search_args["search_after"] = search_after

                response = es.search(**search_args)

                current_pit_id = response.get(
                    "pit_id", current_pit_id
                )

                hits = response["hits"]["hits"]

                if not hits:
                    break

                for hit in hits:
                    data = hit["_source"]

                    row = [
                        hit["_id"],
                        hit["_index"]
                    ]

                    for column in columns[2:]:
                        value = data.get(column, "")

                        if isinstance(value, (dict, list)):
                            value = json.dumps(
                                value,
                                ensure_ascii=False
                            )

                        row.append(value)

                    writer.writerow(row)

                yield output.getvalue()
                output.seek(0)
                output.truncate(0)

                search_after = hits[-1]["sort"]

        finally:
            try:
                es.close_point_in_time(id=current_pit_id)
            except Exception:
                app.logger.exception(
                    "Erreur fermeture PIT Elasticsearch"
                )

    return Response(
        stream_with_context(generate_csv()),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                'attachment; filename="security_events.csv"',
            "Cache-Control": "no-store"
        }
    )


# ============================================================
# 8. CONSULTATION DES DETAILS D'UN EVENEMENT
# ============================================================

@app.get("/api/events/<source>/<event_id>")
def get_event_detail(source, event_id):
    source = source.strip().lower()

    # Validation de la source
    if source not in INDICES:
        return jsonify({
            "status": "error",
            "message": "Source invalide",
            "allowed_sources": list(INDICES.keys())
        }), 400

    index_name = INDICES[source]

    try:
        # Recherche par identifiant Elasticsearch
        response = es.get(
            index=index_name,
            id=event_id
        )

        return jsonify({
            "status": "success",
            "source": source,
            "event": {
                "id": response["_id"],
                "index": response["_index"],
                "data": response["_source"]
            }
        }), 200

    except NotFoundError:
        return jsonify({
            "status": "error",
            "message": "Evenement introuvable",
            "event_id": event_id
        }), 404

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 503


# ============================================================
# 9. CONSULTATION DE L'HISTORIQUE DES RECHERCHES
# ============================================================

@app.get("/api/history")
def get_search_history():
    # Parametres de pagination
    try:
        page = int(request.args.get("page", "1"))
        size = int(request.args.get("size", "10"))
    except ValueError:
        return jsonify({
            "status": "error",
            "message": "page et size doivent etre des entiers"
        }), 400

    if page < 1 or size not in [10, 20, 50]:
        return jsonify({
            "status": "error",
            "message": "page >= 1 et size dans [10, 20, 50]"
        }), 400

    # Filtre facultatif
    source = request.args.get("source", "").strip().lower()

    if source and source not in INDICES and source != "all":
        return jsonify({
            "status": "error",
            "message": "Source invalide",
            "allowed_sources": ["all"] + list(INDICES.keys())
        }), 400

    mongo_filter = {}
    if source:
        mongo_filter["source"] = source

    try:
        total = search_history_collection.count_documents(
            mongo_filter
        )

        cursor = (
            search_history_collection
            .find(mongo_filter)
            .sort([
                ("searched_at", -1),
                ("_id", -1)
            ])
            .skip((page - 1) * size)
            .limit(size)
        )

        history = []

        for document in cursor:
            history.append({
                "id": str(document["_id"]),
                "searched_at": document["searched_at"].replace(tzinfo=timezone.utc).isoformat(),
                "source": document.get("source", ""),
                "filters": document.get("filters", {}),
                "keyword": document.get("keyword", ""),
                "full_text": document.get("full_text", ""),
                "total": document.get("total", 0),
                "duration_ms": document.get("duration_ms", 0)
            })

        total_pages = math.ceil(total / size)

        return jsonify({
            "status": "success",
            "source": source or "all",
            "total": total,
            "count": len(history),
            "pagination": {
                "page": page,
                "size": size,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_previous": page > 1
            },
            "history": history
        }), 200

    except PyMongoError as error:
        app.logger.warning(
            "Erreur consultation historique MongoDB : %s",
            error
        )

        return jsonify({
            "status": "error",
            "message": "Historique MongoDB indisponible"
        }), 503
