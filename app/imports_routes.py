"""KAN-71: single-file import and indexing status. Existing /api/upload remains unchanged."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import ijson
from elasticsearch import Elasticsearch
from flask import Blueprint, current_app, jsonify, render_template, request
from dashboard_routes import invalidate_dashboard_cache
from pymongo import MongoClient
from werkzeug.utils import secure_filename

bp_imports = Blueprint("imports", __name__)
ROOT = Path("/data/inbox")
STAGING = ROOT / "_staging"
EXTENSIONS = {"csv": ("network", "security-network"),
              "json": ("json", "security-auth-json"),
              "jsonl": ("json", "security-auth-json"),
              "txt": ("txt", "security-auth-txt")}
CSV_COLUMNS = ["event_id", "event_type", "event_category", "source_dataset", "is_duplicate",
               "destination_port", "network_protocol", "flow_duration", "total_forward_packets",
               "total_backward_packets", "total_forward_bytes", "total_backward_bytes",
               "flow_bytes_per_second", "flow_packets_per_second", "syn_flag_count", "rst_flag_count",
               "attack_label"]
INTEGER_FIELDS = {"destination_port", "network_protocol", "flow_duration", "total_forward_packets",
                  "total_backward_packets", "total_forward_bytes", "total_backward_bytes",
                  "syn_flag_count", "rst_flag_count"}
FLOAT_FIELDS = {"flow_bytes_per_second", "flow_packets_per_second"}
TXT_RE = re.compile(r"^(\S+) (\S+) sshd\[(\d+)\]: (Accepted|Failed) password for (\w+) "
                    r"from (\d{1,3}(?:\.\d{1,3}){3}) port (\d+) ssh2 "
                    r"event_id=(\S+) source_dataset=simulated_auth_txt scenario=(\S+)$")


def mongo_collection():
    client = MongoClient(os.getenv("MONGO_URI", "mongodb://mongo:27017/elksecurity"),
                         serverSelectionTimeoutMS=3000)
    return client, client.get_default_database()["file_imports"]


def es_client():
    return Elasticsearch(os.getenv("ELASTICSEARCH_URL", "http://elasticsearch:9200"),
                         request_timeout=8)


def source_stream(upload, chunk=1024 * 1024):
    while True:
        part = upload.stream.read(chunk)
        if not part:
            break
        yield part


def validate_csv_row(row, number):
    if None in row or any(v is None or not str(v).strip() for v in row.values()):
        return f"Ligne {number}: colonne manquante ou vide"
    if row["source_dataset"] != "cicids2018_ssh_bruteforce":
        return f"Ligne {number}: source_dataset invalide"
    try:
        for k in INTEGER_FIELDS:
            int(row[k])
        for k in FLOAT_FIELDS:
            float(row[k])
    except (ValueError, TypeError):
        return f"Ligne {number}: valeur numérique invalide"
    return None


def inspect_file(path: Path, ext: str, output_path=None, import_id=None, filename=None):
    """Validate streaming and optionally write Logstash-compatible enriched output.

    The file is rejected as a whole if any row is invalid. Sample is bounded.
    """
    valid = rejected = 0
    examples = []
    errors = []
    out = open(output_path, "w", encoding="utf-8", newline="") if output_path else None

    def reject(reason):
        nonlocal rejected
        rejected += 1
        if len(errors) < 10:
            errors.append(reason)

    def sample(data):
        if len(examples) < 10:
            examples.append({k: str(v)[:140] for k, v in list(data.items())[:7]})

    try:
        if ext == "csv":
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames != CSV_COLUMNS:
                    reject("En-tête CSV différent des 17 colonnes réseau attendues")
                else:
                    writer = csv.DictWriter(out, fieldnames=CSV_COLUMNS +
                                            ["import_id", "source_file", "import_row"]) if out else None
                    if writer:
                        writer.writeheader()
                    for n, row in enumerate(reader, 1):
                        err = validate_csv_row(row, n + 1)
                        if err:
                            reject(err)
                            continue
                        valid += 1
                        sample(row)
                        if writer:
                            writer.writerow({**row, "import_id": import_id,
                                             "source_file": filename, "import_row": n})
        elif ext in ("json", "jsonl"):
            with path.open("rb") as f:
                if ext == "jsonl":
                    def records():
                        for n, line in enumerate(f, 1):
                            if not line.strip():
                                continue
                            try:
                                yield n, json.loads(line)
                            except (ValueError, UnicodeDecodeError):
                                yield n, None
                else:
                    first = f.read(512).lstrip()[:1]
                    f.seek(0)
                    if first == b"[":
                        records = lambda: enumerate(ijson.items(f, "item"), 1)
                    elif first == b"{":
                        records = lambda: enumerate(ijson.items(f, ""), 1)
                    else:
                        reject("Le JSON doit contenir un objet ou un tableau d'objets")
                        records = lambda: iter(())
                for n, obj in records():
                    if not isinstance(obj, dict) or not obj.get("event_id") or obj.get("source_dataset") != "simulated_auth_json":
                        reject(f"Enregistrement {n}: event_id ou source_dataset invalide")
                        continue
                    valid += 1
                    sample(obj)
                    if out:
                        out.write(json.dumps({**obj, "import_id": import_id,
                                              "source_file": filename, "import_row": n},
                                             ensure_ascii=False, default=str) + "\n")
        else:  # TXT
            with path.open("r", encoding="utf-8") as f:
                for n, line in enumerate(f, 1):
                    line = line.rstrip("\r\n")
                    match = TXT_RE.fullmatch(line)
                    if not match:
                        reject(f"Ligne {n}: format SSH invalide")
                        continue
                    try:
                        datetime.fromisoformat(match.group(1).replace("Z", "+00:00"))
                    except ValueError:
                        reject(f"Ligne {n}: date invalide")
                        continue
                    valid += 1
                    sample({"horodatage": match.group(1), "ip": match.group(6),
                            "utilisateur": match.group(5), "résultat": match.group(4)})
                    if out:
                        out.write(f"{line} import_id={import_id} import_row={n} source_file={filename}\n")
    except (UnicodeError, csv.Error, ValueError, ijson.JSONError, OSError) as error:
        reject(f"Fichier invalide: {str(error)[:160]}")
    finally:
        if out:
            out.close()
    if valid == 0 and rejected == 0:
        reject("Fichier vide ou sans événements")
    return {"valid": valid, "rejected": rejected, "sample": examples, "errors": errors,
            "accepted": valid > 0 and rejected == 0}


def prepare_upload(upload, directory):
    filename = secure_filename(upload.filename or "")
    if not filename or "." not in filename:
        raise ValueError("Nom de fichier invalide")
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in EXTENSIONS:
        raise ValueError("Format non pris en charge (CSV, JSON, JSONL, TXT)")
    path = Path(directory) / f"source_{uuid4().hex}.{ext}"
    size = 0
    with path.open("wb") as dest:
        for chunk in source_stream(upload):
            size += len(chunk)
            dest.write(chunk)
    if not size:
        raise ValueError(f"{filename}: fichier vide")
    return filename, ext, path, size


def inspect_uploads(uploads, directory, enrich=False):
    inspected = []
    for upload in uploads:
        filename, ext, path, size = prepare_upload(upload, directory)
        import_id = uuid4().hex
        destination = (Path(directory) / f"upload_{import_id}.{('jsonl' if ext == 'json' else ext)}") if enrich else None
        report = inspect_file(path, ext, destination, import_id, filename)
        inspected.append({"import_id": import_id, "filename": filename, "extension": ext,
                          "bytes": size, "path": path, "ready": destination,
                          "directory": EXTENSIONS[ext][0], "index": EXTENSIONS[ext][1], **report})
        if enrich and not report["accepted"] and destination:
            destination.unlink(missing_ok=True)
    return inspected


def public_result(item):
    return {k: item[k] for k in ("import_id", "filename", "extension", "bytes", "index",
                                 "valid", "rejected", "sample", "errors", "accepted")}


@bp_imports.get("/imports")
def imports_page():
    return render_template("imports.html")


@bp_imports.post("/api/imports/preview")
def preview():
    uploads = request.files.getlist("files")
    if len(uploads) != 1 or len(list(request.files.items(multi=True))) != 1:
        return jsonify(error="Sélectionnez un seul fichier."), 400
    try:
        with TemporaryDirectory(prefix="kan71_preview_") as directory:
            result = inspect_uploads(uploads, directory)
        return jsonify(files=[public_result(x) for x in result],
                       accepted=all(x["accepted"] for x in result)), 200
    except (OSError, ValueError) as error:
        return jsonify(error=str(error)), 400


@bp_imports.post("/api/imports/confirm")
def confirm():
    uploads = request.files.getlist("files")
    if len(uploads) != 1 or len(list(request.files.items(multi=True))) != 1:
        return jsonify(error="Sélectionnez un seul fichier."), 400
    client = None
    try:
        STAGING.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=STAGING, prefix="batch_") as directory:
            try:
                entries = inspect_uploads(uploads, directory, enrich=True)
            except ValueError as error:
                return jsonify(error=str(error)), 400
            if not all(item["accepted"] for item in entries):
                return jsonify(error="Fichier refusé. Corrigez les lignes invalides.",
                               files=[public_result(x) for x in entries]), 422
            client, collection = mongo_collection()
            client.admin.command("ping")
            now = datetime.now(timezone.utc)
            documents = [{"import_id": x["import_id"], "filename": x["filename"],
                          "extension": x["extension"], "index": x["index"],
                          "expected": x["valid"], "indexed": 0, "status": "received",
                          "bytes": x["bytes"], "created_at": now} for x in entries]
            collection.insert_many(documents, ordered=True)
            published = []
            try:
                for x in entries:
                    destdir = ROOT / x["directory"]
                    destdir.mkdir(parents=True, exist_ok=True)
                    final = destdir / x["ready"].name
                    os.replace(x["ready"], final)
                    published.append(final)
            except OSError:
                for path in published:
                    path.unlink(missing_ok=True)
                collection.delete_many({"import_id": {"$in": [x["import_id"] for x in entries]}})
                raise
        invalidate_dashboard_cache()
        return jsonify(status="received", files=[public_result(x) for x in entries],
                       message="Fichier reçu. Indexation Logstash en cours."), 202
    except Exception as error:
        current_app.logger.exception("Échec de la confirmation d'import")
        return jsonify(error=f"Import impossible: {str(error)[:180]}"), 503
    finally:
        if client:
            client.close()


INGESTION_ERRORS = ["_csvparsefailure", "_jsonparsefailure", "_ssh_grok_failure",
                    "_txt_date_failure", "_timestampparsefailure", "_mutate_error"]


def ingestion_status(es, entry):
    """Comparer le reçu MongoDB aux documents visibles, sans modifier l'historique."""
    indexed = errors = None
    try:
        result = es.search(
            index=entry["index"], size=0, track_total_hits=True,
            allow_partial_search_results=False,
            query={"term": {"import_id.keyword": entry["import_id"]}},
            aggs={"errors": {"filter": {"terms": {"tags.keyword": INGESTION_ERRORS}}}},
        )
        if result["timed_out"] or result["_shards"]["failed"]:
            raise RuntimeError("Comptage incomplet")
        errors = result["aggregations"]["errors"]["doc_count"]
        indexed = result["hits"]["total"]["value"]
    except Exception:
        current_app.logger.warning("Comptage indisponible pour %s dans %s",
                                   entry["import_id"], entry["index"], exc_info=True)

    return describe_import(entry, indexed, errors)


def describe_import(entry, indexed, errors):
    expected = entry["expected"]
    created = entry["created_at"]
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    diagnostic = None
    if indexed is None:
        status, diagnostic = "unknown", "Comptage Elasticsearch indisponible."
    elif errors:
        status, diagnostic = "error", f"{errors} document(s) avec erreur de traitement Logstash."
    elif indexed > expected:
        status, diagnostic = "error", "Plus de documents indexés que de lignes attendues."
    elif indexed == expected:
        status = "indexed"
    else:
        status = "processing"
        if datetime.now(timezone.utc) - created >= timedelta(minutes=5):
            diagnostic = "Import incomplet après 5 minutes. Vérifiez les journaux Logstash."
    return {"import_id": entry["import_id"], "filename": entry["filename"],
            "extension": entry["extension"], "index": entry["index"],
            "bytes": entry["bytes"], "expected": expected, "indexed": indexed,
            "status": status, "created_at": created.isoformat(),
            "error_count": errors, "diagnostic": diagnostic}


IMPORT_ORDER = [("created_at", -1), ("_id", -1)]


@bp_imports.cli.command("ensure-indexes")
def ensure_indexes():
    """Installation explicite, idempotente, sans réécriture des reçus."""
    client, collection = mongo_collection()
    with client:
        for keys in (IMPORT_ORDER, [("extension", 1), *IMPORT_ORDER],
                     [("import_id", 1)], [("expected", 1)]):
            print(collection.create_index(keys))


def import_filters(args):
    def number(name, default=None, low=0, high=2**63-1):
        raw = args.get(name, "").strip()
        if not raw:
            return default
        if not re.fullmatch(r"[0-9]{1,19}", raw) or not low <= int(raw) <= high:
            raise ValueError(f"Valeur invalide pour {name}")
        return int(raw)

    page = number("page", 1, 1, 2**31-1)
    size = number("size", 100, 1, 100)
    query = {}
    name = args.get("filename", "").strip()
    if name:
        query["filename"] = {"$regex": re.escape(name), "$options": "i"}
    key = args.get("import_id", "").strip().lower()
    if key:
        if not re.fullmatch("[a-f0-9]{32}", key):
            raise ValueError("Identifiant de 32 caractères hexadécimaux attendu.")
        query["import_id"] = key
    fmt = args.get("format", "").strip().lower()
    if fmt:
        if fmt not in EXTENSIONS:
            raise ValueError("Format inconnu.")
        query["extension"] = fmt
    status = args.get("status", "").strip()
    if status not in ("", "processing", "indexed", "error", "unknown"):
        raise ValueError("Statut inconnu.")
    dates = {}
    for param, op in (("start", "$gte"), ("end", "$lt")):
        raw = args.get(param, "").strip()
        if raw:
            try:
                dt = datetime.fromisoformat(raw)
                if dt.tzinfo is None:
                    raise ValueError
                dates[op] = dt.astimezone(timezone.utc)
            except (ValueError, OverflowError):
                raise ValueError("Date ISO 8601 avec fuseau attendue.") from None
    if dates:
        if len(dates) == 2 and dates["$gte"] >= dates["$lt"]:
            raise ValueError("La date de fin doit suivre le début.")
        query["created_at"] = dates

    def limits(field):
        low, high = number(field + "_min"), number(field + "_max")
        if low is not None and high is not None and low > high:
            raise ValueError(f"Bornes inversées pour {field}.")
        return low, high

    minimum, maximum = limits("expected")
    bounds = {k: v for k, v in (("$gte", minimum), ("$lte", maximum)) if v is not None}
    if bounds:
        query["expected"] = bounds
    low, high = limits("indexed")
    return query, status, low, high, page, size


def live_entries(es, cursor):
    """Une agrégation par index et groupe de 100 reçus, dans l'ordre MongoDB."""
    from itertools import batched
    for batch in batched(cursor, 100):
        counts = {}
        for index in {row["index"] for row in batch}:
            ids = [row["import_id"] for row in batch if row["index"] == index]
            try:
                result = es.search(
                    index=index, size=0, allow_partial_search_results=False,
                    query={"terms": {"import_id.keyword": ids}},
                    aggs={"imports": {
                        "terms": {"field": "import_id.keyword", "include": ids, "size": len(ids)},
                        "aggs": {"errors": {"filter": {"terms": {"tags.keyword": INGESTION_ERRORS}}}},
                    }},
                )
                if result["timed_out"] or result["_shards"]["failed"]:
                    raise RuntimeError("Comptage incomplet")
                buckets = result["aggregations"]["imports"]["buckets"]
                values = {b["key"]: (b["doc_count"], b["errors"]["doc_count"]) for b in buckets}
                for key in ids:
                    counts[index, key] = values.get(key, (0, 0))
            except Exception:
                current_app.logger.warning("Comptage indisponible pour %s", index, exc_info=True)
        for row in batch:
            yield describe_import(row, *counts.get((row["index"], row["import_id"]), (None, None)))


@bp_imports.get("/api/imports")
def history():
    try:
        query, wanted, low, high, page, size = import_filters(request.args)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    offset = (page - 1) * size
    dynamic = bool(wanted) or low is not None or high is not None
    try:
        client, collection = mongo_collection()
        with client, es_client() as es:
            cursor = collection.find(query).sort(IMPORT_ORDER)
            if not dynamic:
                total = collection.count_documents(query)
                files = list(live_entries(es, cursor.skip(offset).limit(size)))
            else:
                total, files = 0, []
                for item in live_entries(es, cursor):
                    count = item["indexed"]
                    if count is None and wanted != "unknown":
                        return jsonify(error="Comptage indisponible, filtrage incomplet."), 503
                    if wanted and item["status"] != wanted:
                        continue
                    if low is not None and (count is None or count < low):
                        continue
                    if high is not None and (count is None or count > high):
                        continue
                    if offset <= total < offset + size:
                        files.append(item)
                    total += 1
        return jsonify(files=files, total=total, pagination={
            "page": page, "size": size, "total_pages": (total + size - 1) // size,
            "has_previous": page > 1, "has_next": offset + size < total})
    except Exception:
        current_app.logger.exception("Historique indisponible")
        return jsonify(error="Historique des imports indisponible."), 503


@bp_imports.get("/api/imports/<import_id>")
def status(import_id):
    if not re.fullmatch(r"[a-f0-9]{32}", import_id):
        return jsonify(error="Identifiant invalide"), 400
    client = es = None
    try:
        client, collection = mongo_collection()
        entry = collection.find_one({"import_id": import_id}, {"_id": 0})
        if entry is None:
            return jsonify(error="Import introuvable"), 404
        es = es_client()
        return jsonify(ingestion_status(es, entry))
    except Exception as error:
        return jsonify(error=str(error)[:160]), 503
    finally:
        if client: client.close()
        if es: es.close()


@bp_imports.get("/api/imports/<import_id>/events")
def events(import_id):
    if not re.fullmatch(r"[a-f0-9]{32}", import_id):
        return jsonify(error="Identifiant invalide"), 400
    client = es = None
    try:
        page = max(1, int(request.args.get("page", "1")))
        size = min(100, max(1, int(request.args.get("size", "20"))))
        if page * size > 10000:
            return jsonify(error="Pagination limitée à 10 000 événements"), 400
        client, collection = mongo_collection()
        entry = collection.find_one({"import_id": import_id}, {"_id": 0})
        if not entry:
            return jsonify(error="Import introuvable"), 404
        es = es_client()
        resp = es.search(index=entry["index"], query={"term": {"import_id.keyword": import_id}},
                         from_=(page-1)*size, size=size, track_total_hits=True,
                         sort=[{"import_row": {"order": "asc", "unmapped_type": "long"}}])
        return jsonify(import_id=import_id, total=resp["hits"]["total"]["value"],
                       events=[{"id": x["_id"], **x["_source"]} for x in resp["hits"]["hits"]])
    except Exception as error:
        return jsonify(error=str(error)[:160]), 503
    finally:
        if client: client.close()
        if es: es.close()
