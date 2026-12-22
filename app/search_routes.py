"""KAN-75 : page Recherche et suggestions Elasticsearch pour les filtres."""
import re
from flask import Blueprint, current_app, jsonify, render_template, request

bp_search = Blueprint("search", __name__)


@bp_search.get("/recherche")
def page_search():
    return render_template("search.html")


@bp_search.get("/api/search/options")
def search_options():
    """Suggestions et valeurs présentes dans les sources sélectionnées.

    La réponse est limitée pour rester utilisable sur l'index réseau volumineux.
    """
    # Import différé : le Blueprint est importé depuis app.py au démarrage.
    from app import INDICES, es

    source = request.args.get("source", "").strip().lower()
    prefix = request.args.get("ip_prefix", "").strip()[:100]
    if source and source not in INDICES:
        return jsonify({"error": "Source invalide"}), 400
    indices = [INDICES[source]] if source else list(INDICES.values())

    try:
        keyword_prefix = request.args.get("q_prefix", "").strip()[:100]
        fields = es.field_caps(
            index=indices,
            fields=["source_ip", "source_ip.keyword", "attack_label", "attack_label.keyword",
                    "level", "level.keyword", "service", "service.keyword",
                    "username", "username.keyword", "event_type", "event_type.keyword"],
        ).get("fields", {})

        def pick_field(name):
            for field in (f"{name}.keyword", name):
                types = fields.get(field, {})
                if any(spec.get("aggregatable") for typ, spec in types.items()
                       if typ in ("keyword", "constant_keyword", "ip")):
                    return field
            return f"{name}.keyword"

        ip_terms = {
            "field": pick_field("source_ip"),
            "size": 60,
            "order": {"_key": "asc"},
        }
        if prefix:
            ip_terms["include"] = re.escape(prefix) + ".*"
        def keyword_terms(field, max_count):
            result = {"field": pick_field(field), "size": max_count,
                      "order": {"_count": "desc"}}
            if keyword_prefix:
                # Filter suggestions by their prefix; the user can always type freely.
                result["include"] = re.escape(keyword_prefix) + ".*"
            return {"terms": result}

        response = es.search(
            index=indices,
            size=0,
            track_total_hits=False,
            aggs={
                "ips": {"terms": ip_terms},
                "levels": {"terms": {"field": pick_field("level"), "size": 100}},
                "services": {"terms": {"field": pick_field("service"), "size": 100}},
                "attacks": {"terms": {
                    "field": pick_field("attack_label"),
                    "size": 100,
                    "order": {"_key": "asc"},
                }},
                "usernames": keyword_terms("username", 60),
                "event_types": keyword_terms("event_type", 25),
            },
        )
        aggs = response.get("aggregations", {})
        return jsonify({
            "ips": [b["key"] for b in aggs.get("ips", {}).get("buckets", [])],
            "attacks": [b["key"] for b in aggs.get("attacks", {}).get("buckets", [])],
            "levels": [b["key"] for b in aggs["levels"]["buckets"]],
            "services": [b["key"] for b in aggs["services"]["buckets"]],
            "ip_prefix": prefix,
            "keywords": list(dict.fromkeys(
                [b["key"] for b in aggs.get("usernames", {}).get("buckets", [])]
                + [b["key"] for b in aggs.get("event_types", {}).get("buckets", [])]
                + [b["key"] for b in aggs.get("attacks", {}).get("buckets", [])
                   if not keyword_prefix or str(b["key"]).lower().startswith(keyword_prefix.lower())]
            ))[:80],
        })
    except Exception:
        current_app.logger.exception("Impossible de charger les suggestions")
        return jsonify({"error": "Suggestions Elasticsearch indisponibles"}), 503


@bp_search.post("/api/search/history/delete")
def delete_selected_history():
    """Delete only explicitly selected MongoDB search-history documents."""
    from bson import ObjectId
    from pymongo.errors import PyMongoError
    from app import search_history_collection

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or not isinstance(payload.get("ids"), list):
        return jsonify({"error": "Fournissez la liste ids."}), 400
    ids = payload["ids"]
    if not ids or len(ids) > 100 or not all(isinstance(v, str) and ObjectId.is_valid(v) for v in ids):
        return jsonify({"error": "Sélection invalide (1 à 100 identifiants MongoDB)."}), 400
    ids = list(set(ids))
    try:
        result = search_history_collection.delete_many({"_id": {"$in": [ObjectId(v) for v in ids]}})
        return jsonify({"status": "success", "deleted": result.deleted_count}), 200
    except PyMongoError:
        current_app.logger.exception("Erreur suppression historique")
        return jsonify({"error": "MongoDB indisponible."}), 503


@bp_search.post("/api/search/history/clear")
def clear_search_history():
    """Clear search history only; Elasticsearch documents are untouched."""
    from pymongo.errors import PyMongoError
    from app import search_history_collection

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or payload.get("confirmation") != "SUPPRIMER TOUT":
        return jsonify({"error": "Confirmation explicite requise."}), 400
    try:
        result = search_history_collection.delete_many({})
        return jsonify({"status": "success", "deleted": result.deleted_count}), 200
    except PyMongoError:
        current_app.logger.exception("Erreur suppression totale de l'historique")
        return jsonify({"error": "MongoDB indisponible."}), 503
