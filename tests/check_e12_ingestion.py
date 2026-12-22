"""Exercice réel des pipelines dans la pile tests/compose.e12.yaml exclusivement."""
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
ES = "http://127.0.0.1:19212"
APP = "http://127.0.0.1:15812"
LS = "http://127.0.0.1:19612"


def get(url):
    res = requests.get(url, timeout=10)
    res.raise_for_status()
    return res.json()


def wait_for(read, ready, seconds=120):
    end = time.monotonic() + seconds
    while True:
        try:
            result = read()
            if ready(result):
                return result
        except requests.RequestException as error:
            result = str(error)
        if time.monotonic() >= end:
            raise RuntimeError(str(result)[:600])
        time.sleep(2)


def check_lab():
    if get(ES)["cluster_name"] != "e12-test":
        raise RuntimeError("Cluster de test obligatoire")
    if get(APP + "/api/elasticsearch/health")["cluster_name"] != "e12-test":
        raise RuntimeError("Flask de test obligatoire")


def prepare():
    check_lab()
    if get(APP + "/api/imports")["files"] or get(ES + "/security-*/_count")["count"]:
        raise RuntimeError("Démarrer avec une pile de test vide")
    for template in (ROOT / "config/elasticsearch").glob("*.json"):
        res = requests.put(ES + "/_index_template/" + template.stem,
                           json=json.loads(template.read_text()), timeout=15)
        res.raise_for_status()
        assert res.json()["acknowledged"]
    # Le dashboard utilise aussi cet index hors des trois flux fichiers.
    requests.put(ES + "/security-events", timeout=15).raise_for_status()
    pipelines = wait_for(lambda: get(LS + "/_node/pipelines")["pipelines"],
                         lambda data: set(data) == {"network", "auth-json", "auth-txt"})
    print("Pipelines", sorted(pipelines), flush=True)


def exercise(name, count, index):
    path = ROOT / "tests/datasets_imports" / name
    with path.open("rb") as file:
        response = requests.post(APP + "/api/imports/confirm", files={"files": file}, timeout=20)
    assert response.status_code == 202, response.text[:500]
    receipt = response.json()["files"][0]
    assert receipt["index"] == index and receipt["valid"] == count
    key = receipt["import_id"]
    url = APP + "/api/imports/" + key
    status = wait_for(lambda: get(url), lambda item: item["status"] in ("indexed", "error"))
    assert status["indexed"] == status["expected"] == count and status["error_count"] == 0, status
    result = get(url + "/events?size=100")
    assert result["total"] == len(result["events"]) == count
    for row, event in enumerate(result["events"], 1):
        assert event["id"] == f"{key}:{row}" and event["import_row"] == row
        assert event["source_file"] == name and event["import_id"] == key
    mappings = get(f"{ES}/{index}/_mapping")[index]["mappings"]["properties"]
    for field in ["event_id", "import_id", "source_file"]:
        assert mappings[field]["fields"]["keyword"]["type"] == "keyword"
    assert mappings["import_row"]["type"] == "long" and mappings["@timestamp"]["type"] == "date"
    assert get(f"{ES}/{index}/_settings")[index]["settings"]["index"]["number_of_replicas"] == "0"
    print(name, key, status["status"], count, flush=True)


if __name__ == "__main__":
    prepare()
    exercise("reseau_010.csv", 10, "security-network")
    exercise("auth_json_015.json", 15, "security-auth-json")
    exercise("auth_jsonl_020.jsonl", 20, "security-auth-json")
    exercise("auth_txt_012.txt", 12, "security-auth-txt")
    assert get(ES + "/security-*/_count")["count"] == 57
    assert len(get(APP + "/api/imports")["files"]) == 4
    print("INGESTION_PASS")
