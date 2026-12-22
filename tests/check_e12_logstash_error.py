"""Injecter une date mal formée via le pipeline JSON, sur la pile temporaire uniquement."""
import json
import requests

from check_e12_ingestion import APP, check_lab, get, wait_for


if __name__ == "__main__":
    check_lab()
    payload = json.dumps({"event_id": "e12-date", "source_dataset": "simulated_auth_json",
                          "@timestamp": "invalid-date"})
    response = requests.post(APP + "/api/imports/confirm",
                             files={"files": ("date.json", payload)}, timeout=15)
    assert response.status_code == 202, response.text[:500]
    key = response.json()["files"][0]["import_id"]
    url = APP + "/api/imports/" + key
    result = wait_for(lambda: get(url), lambda item: item["indexed"] == 1)
    print(result)
    assert result["status"] == "error" and result["error_count"] == 1
    assert "_timestampparsefailure" in get(url + "/events")["events"][0]["tags"]
