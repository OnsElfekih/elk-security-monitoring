"""KAN-71: controlled deletion of imported batches (MongoDB / Elasticsearch / inbox).

History-only deletes only the MongoDB record. Full deletion first removes the
source from Logstash's watched path, then deletes Elasticsearch documents, and
finally removes MongoDB history. Original ingestion files are never touched.
"""
from __future__ import annotations

import os
import re
import threading
from pathlib import Path

from flask import Blueprint, jsonify, request, current_app
from dashboard_routes import invalidate_dashboard_cache
from auth import require_role

from imports_routes import ROOT, EXTENSIONS, mongo_collection, es_client

bp_imports_delete = Blueprint("imports_delete", __name__)
_ID_RE = re.compile(r"^[a-f0-9]{32}$")
_DELETE_LOCK = threading.Lock()
_SUPPORTED = {index for _, index in EXTENSIONS.values()}


class DeleteProblem(Exception):
    def __init__(self, message, code=409):
        super().__init__(message)
        self.code = code


def _file_for(entry):
    """Construct path from server-side fixed directory and verified UUID only."""
    import_id = entry["import_id"]
    ext = entry["extension"]
    if ext not in EXTENSIONS or entry.get("index") != EXTENSIONS[ext][1]:
        raise DeleteProblem("Métadonnées d'import incohérentes")
    folder = EXTENSIONS[ext][0]
    suffix = "jsonl" if ext == "json" else ext
    return ROOT / folder / f"upload_{import_id}.{suffix}"


def _count(es, entry):
    response = es.count(index=entry["index"], query={"term": {"import_id.keyword": entry["import_id"]}})
    return int(response["count"])


def _delete_one(collection, es, import_id, mode):
    entry = collection.find_one({"import_id": import_id})
    if entry is None:
        raise DeleteProblem("Import introuvable", 404)
    if entry.get("index") not in _SUPPORTED:
        raise DeleteProblem("Index non autorisé")
    original = _file_for(entry)
    count = _count(es, entry)
    expected = int(entry.get("expected") or 0)
    pending = ROOT / "_delete_pending" / original.name
    retrying = pending.exists() and not original.exists()
    if expected < 1 or (count < expected and not (mode == "full" and retrying)):
        raise DeleteProblem(f"Indexation non terminée ({count}/{expected}). Actualisez les statuts avant de supprimer.")

    if mode == "history":
        removed = collection.delete_one({"import_id": import_id})
        if removed.deleted_count != 1:
            raise DeleteProblem("Historique non supprimé, réessayez", 503)
        return {"import_id": import_id, "filename": entry.get("filename"),
                "mode": mode, "deleted_events": 0, "note": "Logs Elasticsearch et fichier conservés"}

    # Stop future Logstash ingestion of the source file before deleting its events.
    # A retry after a partial failure finds the file in _delete_pending.
    pending_dir = ROOT / "_delete_pending"
    pending = pending_dir / original.name
    if original.exists():
        pending_dir.mkdir(parents=True, exist_ok=True)
        if pending.exists():
            raise DeleteProblem("Copie de suppression déjà présente : intervention nécessaire")
        os.replace(original, pending)

    try:
        result = es.delete_by_query(
            index=entry["index"],
            query={"term": {"import_id.keyword": import_id}},
            conflicts="abort", refresh=True, wait_for_completion=True,
            request_timeout=120,
        )
        if result.get("timed_out") or result.get("failures"):
            raise DeleteProblem("Suppression Elasticsearch incomplète ; fichier mis en quarantaine", 503)
        left = _count(es, entry)
        if left:
            raise DeleteProblem(f"Il reste {left} événements Elasticsearch ; historique conservé", 503)
        removed = collection.delete_one({"import_id": import_id})
        if removed.deleted_count != 1:
            raise DeleteProblem("Événements supprimés mais historique MongoDB non supprimé ; réessayez", 503)
        warning = None
        if pending.exists():
            try:
                pending.unlink()
            except OSError:
                warning = "Événements et historique supprimés ; fichier restant dans _delete_pending"
        return {"import_id": import_id, "filename": entry.get("filename"),
                "mode": mode, "deleted_events": int(result.get("deleted", count)),
                **({"warning": warning} if warning else {})}
    except Exception:
        # If ES may have partially deleted events, restoring the source could
        # silently reindex them. Keep it outside the watched directories.
        current_app.logger.exception("Suppression incomplète du lot %s (fichier_en_quarantaine=%s)", import_id, pending.exists())
        raise


def _execute(ids, mode):
    if mode not in ("history", "full"):
        return jsonify(error="mode doit être history ou full"), 400
    if not isinstance(ids, list) or not 1 <= len(ids) <= 25:
        return jsonify(error="Sélectionnez entre 1 et 25 imports"), 400
    if any(not isinstance(x, str) or not _ID_RE.fullmatch(x) for x in ids):
        return jsonify(error="Identifiant d'import invalide"), 400
    if len(set(ids)) != len(ids):
        return jsonify(error="La liste contient un identifiant répété"), 400

    if not _DELETE_LOCK.acquire(blocking=False):
        return jsonify(error="Une suppression est déjà en cours"), 409
    client = es = None
    try:
        client, collection = mongo_collection()
        client.admin.command("ping")
        es = es_client()
        results, errors = [], []
        for import_id in ids:
            try:
                results.append(_delete_one(collection, es, import_id, mode))
            except DeleteProblem as exc:
                errors.append({"import_id": import_id, "error": str(exc), "code": exc.code})
            except Exception:
                current_app.logger.exception("Échec de suppression %s", import_id)
                errors.append({"import_id": import_id, "error": "Erreur de suppression : vérifier les journaux serveur", "code": 503})
        if mode == "full":
            invalidate_dashboard_cache()

        code = 200 if not errors else (207 if results else errors[0]["code"])
        return jsonify(deleted=results, errors=errors, mode=mode,
                       success_count=len(results), error_count=len(errors)), code
    except Exception:
        current_app.logger.exception("Service suppression indisponible")
        return jsonify(error="MongoDB ou Elasticsearch indisponible"), 503
    finally:
        if es is not None:
            es.close()
        if client is not None:
            client.close()
        _DELETE_LOCK.release()


@bp_imports_delete.post("/api/imports/delete")
@require_role("admin")
def delete_multiple():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Corps JSON attendu"), 400
    return _execute(data.get("import_ids"), data.get("mode"))


@bp_imports_delete.delete("/api/imports/<import_id>")
@require_role("admin")
def delete_single(import_id):
    return _execute([import_id], request.args.get("mode", "history"))
