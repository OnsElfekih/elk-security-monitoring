"""API de consultation des alertes et anomalies ML."""

import os
from datetime import datetime, timezone

from flask import (
    Blueprint,
    current_app,
    jsonify,
    render_template,
    request
)

from pymongo import MongoClient
from pymongo.errors import PyMongoError


bp_alertes = Blueprint("alertes", __name__)


def get_collection():

    if "alerts_mongo_client" not in current_app.extensions:

        current_app.extensions["alerts_mongo_client"] = MongoClient(
            os.getenv(
                "MONGO_URI",
                "mongodb://mongo:27017/elksecurity"
            ),
            serverSelectionTimeoutMS=5000,
            tz_aware=True
        )

    client = current_app.extensions["alerts_mongo_client"]

    return client.get_default_database()["alerts"]


def serialize(value):

    if isinstance(value, datetime):

        return value.isoformat()

    if isinstance(value, dict):

        return {
            key: serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, list):

        return [serialize(item) for item in value]

    return value


def parse_date(value):

    date = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if date.tzinfo is None:

        raise ValueError("Date UTC requise")

    return date.astimezone(timezone.utc)


@bp_alertes.get("/alertes")
def page_alertes():

    return render_template("alertes.html")


@bp_alertes.get("/api/alerts")
def api_alerts():

    filters = {}

    allowed = {
        "status": {"open", "acknowledged", "resolved"},
        "rule": {"R01", "R02", "ML"},
        "source": {"json", "txt"}
    }

    for field, values in allowed.items():

        value = request.args.get(field, "").strip()

        if value:

            if value not in values:

                return jsonify({
                    "message": f"Filtre invalide : {field}"
                }), 400

            mongo_field = (
                "detected_rules"
                if field == "rule"
                else field
            )

            filters[mongo_field] = value

    source_ip = request.args.get(
        "source_ip", ""
    ).strip()

    if source_ip:

        filters["source_ip"] = source_ip

    try:

        dates = {}

        start = request.args.get("start")
        end = request.args.get("end")

        if start:
            dates["$gte"] = parse_date(start)

        if end:
            dates["$lte"] = parse_date(end)

        if start and end:

            if dates["$gte"] > dates["$lte"]:
                raise ValueError("Periode invalide")

        if dates:

            filters["timestamp"] = dates

        limit = int(
            request.args.get("limit", "100")
        )

        if not 1 <= limit <= 200:
            raise ValueError("Limite invalide")

    except (ValueError, OverflowError):

        return jsonify({
            "message": "Periode ou limite invalide"
        }), 400

    try:

        collection = get_collection()

        total = collection.count_documents(
            filters
        )

        items = list(
            collection.find(
                filters,
                {"_id": 0}
            )
            .sort([
                ("timestamp", -1),
                ("id", 1)
            ])
            .limit(limit)
        )

        return jsonify({
            "available": True,
            "items": serialize(items),
            "total": total,
            "returned": len(items),
            "limit": limit,
            "message": "Alertes enregistrees dans MongoDB"
        }), 200

    except PyMongoError:

        current_app.logger.exception(
            "Erreur consultation des alertes"
        )

        return jsonify({
            "available": False,
            "items": [],
            "total": None,
            "message": "MongoDB indisponible"
        }), 503


@bp_alertes.get("/api/ml/status")
def api_ml_status():

    try:

        collection = get_collection()

        state = collection.database[
            "detection_state"
        ].find_one({
            "_id": "hybrid-worker"
        }) or {}

        latest = collection.find_one(
            {
                "algorithm": {"$exists": True},
                "model_version": {"$exists": True}
            },
            sort=[("last_seen_at", -1)]
        )

        model = state.get("model") or latest

        if not model:

            return jsonify({
                "available": False,
                "algorithm": "One-Class SVM",
                "trained": False,
                "model_version": None,
                "last_training": None,
                "anomaly_count": None,
                "worker_active": False,
                "message": "Aucune detection ML enregistree"
            }), 200

        algorithm = model["algorithm"]
        version = model["model_version"]

        last_attempt = state.get("last_attempt_at")

        interval = state.get(
            "interval_seconds", 120
        )

        worker_status = state.get(
            "status", "not_started"
        )

        worker_mode = state.get(
            "mode", "unknown"
        )

        age = None

        if last_attempt:

            age = (
                datetime.now(timezone.utc)
                - last_attempt
            ).total_seconds()

        worker_active = (
            worker_mode == "periodic"
            and worker_status in ("success", "running")
            and age is not None
            and 0 <= age <= (2 * interval + 60)
        )

        anomaly_count = collection.count_documents({
            "ml_detected": True,
            "algorithm": algorithm,
            "model_version": version
        })

        if worker_active:
            message = (
                "Detection automatique active. "
                "Les anomalies necessitent une analyse humaine."
            )

        elif worker_status == "error":
            message = "Erreur lors de la derniere detection."

        else:
            message = (
                "Resultats ML disponibles. "
                "Detection automatique inactive ou non recente."
            )

        return jsonify({
            "available": True,
            "algorithm": (
                "One-Class SVM"
                if algorithm == "one_class_svm"
                else algorithm
            ),
            "trained": True,
            "model_version": version,
            "threshold": model["threshold"],
            "last_training": None,
            "last_detection_at": serialize(
                state.get("last_success_at")
                or (latest or {}).get("last_seen_at")
            ),
            "anomaly_count": anomaly_count,
            "worker_active": worker_active,
            "worker_status": worker_status,
            "worker_mode": worker_mode,
            "interval_seconds": interval,
            "last_attempt_at": serialize(last_attempt),
            "summary": state.get("summary", {}),
            "message": message
        }), 200

    except PyMongoError:

        current_app.logger.exception(
            "Erreur consultation du statut ML"
        )

        return jsonify({
            "available": False,
            "message": "MongoDB indisponible"
        }), 503


# ==================================================
# KAN-61 - Gestion du cycle de vie des alertes
# ==================================================

from pymongo import ReturnDocument


def update_alert_status(alert_id, previous, target, date_field):

    try:

        collection = get_collection()

        now = datetime.now(timezone.utc)

        updated = collection.find_one_and_update(
            {
                "_id": alert_id,
                "status": previous
            },
            {
                "$set": {
                    "status": target,
                    date_field: now,
                    "updated_at": now
                }
            },
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER
        )

        if updated is None:

            existing = collection.find_one(
                {"_id": alert_id}
            )

            if existing is None:

                return jsonify({
                    "message": "Alerte introuvable"
                }), 404

            return jsonify({
                "message": "Transition de statut non autorisee",
                "current_status": existing["status"]
            }), 409

        return jsonify({
            "success": True,
            "item": serialize(updated)
        }), 200

    except PyMongoError:

        current_app.logger.exception(
            "Erreur modification du statut"
        )

        return jsonify({
            "message": "MongoDB indisponible"
        }), 503


@bp_alertes.post("/api/alerts/<alert_id>/acknowledge")
def acknowledge_alert(alert_id):

    return update_alert_status(
        alert_id,
        "open",
        "acknowledged",
        "acknowledged_at"
    )


@bp_alertes.post("/api/alerts/<alert_id>/resolve")
def resolve_alert(alert_id):

    return update_alert_status(
        alert_id,
        "acknowledged",
        "resolved",
        "resolved_at"
    )


@bp_alertes.post("/api/alerts/<alert_id>/comments")
def add_alert_comment(alert_id):

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):

        return jsonify({
            "message": "Corps JSON requis"
        }), 400

    text = payload.get("comment")

    if not isinstance(text, str):

        return jsonify({
            "message": "Commentaire invalide"
        }), 400

    text = text.strip()

    if not text or len(text) > 1000:

        return jsonify({
            "message": "Le commentaire doit contenir entre 1 et 1000 caracteres"
        }), 400

    now = datetime.now(timezone.utc)

    comment = {
        "text": text,
        "created_at": now
    }

    try:

        collection = get_collection()

        updated = collection.find_one_and_update(
            {"_id": alert_id},
            {
                "$push": {
                    "comments": comment
                },
                "$set": {
                    "updated_at": now
                }
            },
            projection={"_id": 0},
            return_document=ReturnDocument.AFTER
        )

        if updated is None:

            return jsonify({
                "message": "Alerte introuvable"
            }), 404

        return jsonify({
            "success": True,
            "item": serialize(updated)
        }), 200

    except PyMongoError:

        current_app.logger.exception(
            "Erreur ajout commentaire"
        )

        return jsonify({
            "message": "MongoDB indisponible"
        }), 503
