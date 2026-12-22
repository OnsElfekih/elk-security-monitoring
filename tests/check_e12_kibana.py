"""Réimport sans écrasement et contrôle des dépendances sur le Kibana isolé."""
import json
from collections import Counter

import requests

from check_e12_ingestion import ROOT, check_lab, get, wait_for

KB = "http://127.0.0.1:15612"
DASHBOARD = "2c26c259-471e-45c4-9ddf-29942e2c1643"
HEADERS = {"kbn-xsrf": "e12-check"}


def objects(data):
    return {(item["type"], item["id"]): item for item in map(json.loads, data.splitlines()) if "id" in item}


if __name__ == "__main__":
    check_lab()
    wait_for(lambda: get(KB + "/api/status")["status"]["overall"]["level"],
             lambda level: level == "available", 180)
    filename = ROOT / "kibana/exports/E12_security_monitoring.ndjson"
    source = objects(filename.read_bytes())
    with filename.open("rb") as stream:
        res = requests.post(KB + "/api/saved_objects/_import", headers=HEADERS,
                            files={"file": (filename.name, stream, "application/ndjson")}, timeout=40)
    res.raise_for_status()
    assert res.json()["success"] and res.json()["successCount"] == len(source), res.text[:500]
    res = requests.post(KB + "/api/saved_objects/_export", headers=HEADERS, timeout=40, json={
        "objects": [{"type": "dashboard", "id": DASHBOARD}],
        "includeReferencesDeep": True, "excludeExportDetails": True,
    })
    res.raise_for_status()
    exported = objects(res.content)
    assert set(exported) == set(source)
    counts = Counter(kind for kind, _ in exported)
    panels = json.loads(exported["dashboard", DASHBOARD]["attributes"]["panelsJSON"])
    assert len(panels) == 11 and counts == {"dashboard": 1, "lens": 8, "index-pattern": 2}
    print("KIBANA_PASS", counts, len(panels), "panneaux")
