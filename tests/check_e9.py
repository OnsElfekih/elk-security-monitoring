"""Exécuter uniquement sur la pile isolée et les cinq imports de tests E12."""
import csv
import io
from datetime import datetime, timezone
from unittest.mock import patch

from app import app, es, mongo_db


def run():
    if mongo_db.name != "e12_test" or es.info()["cluster_name"] != "e12-test":
        raise RuntimeError("Pile de test requise")
    client = app.test_client()
    collection = mongo_db.file_imports

    def find(**params):
        response = client.get("/api/imports", query_string=params)
        assert response.status_code == 200, response.data
        return response.json

    assert len(collection.index_information()) >= 5
    if not collection.find_one({"filename": "page.000.csv"}):
        assert collection.count_documents({}) == 5
        collection.insert_many([dict(filename=f"page.{n:03d}.csv", extension="csv",
                                     import_id=f"{n:032x}", expected=20, indexed=20,
                                     status="indexed", index="security-network", bytes=123,
                                     created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
                                for n in range(105)])
    assert find()["total"] == 110
    a = find(status="processing", indexed_max=0)
    b = find(status="processing", indexed_max=0, page=2)
    assert a["total"] == b["total"] == 105
    assert [x["filename"] for x in a["files"] + b["files"]] == [
        f"page.{n:03d}.csv" for n in reversed(range(105))]
    assert a == find(status="processing", indexed_max=0)
    assert find(filename=".*")["total"] == 0
    assert find(status="error")["total"] == 1
    assert find(status="indexed")["total"] == 4
    assert find(end="2024-01-01T00:00:00Z")["total"] == 0
    assert find(start="2024-01-01T01:00:00+01:00")["total"] == 110
    for entry in find(status="indexed")["files"]:
        key, n = entry["import_id"], entry["expected"]
        result = find(import_id=key, filename=entry["filename"].upper(), format=entry["extension"],
                      start="2025-01-01T00:00Z", end="2100-01-01T00:00Z", status="indexed",
                      expected_min=n, expected_max=n, indexed_min=n, indexed_max=n)
        assert result["files"] == [entry]
        assert find(import_id=key, indexed_min=n+1)["total"] == 0
        events = client.get("/api/events", query_string={"import_id": key}).json
        assert events["total"] == n
        assert all(e["data"]["import_id"] == key for e in events["events"])
        assert client.get("/api/history").json["history"][0]["filters"]["import_id"] == key
        data = client.get("/api/events/export", query_string={"import_id": key}).data
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
        assert len(rows) == n and all(row["id"].startswith(key + ":") for row in rows)
    for invalid in ("size=101", "size=0", "page=-1", "format=exe", "import_id=no",
                    "expected_min=5&expected_max=4", "indexed_min=-2", "status=invalid",
                    "start=2024-01-01", "start=2025-01-01T00:00Z&end=2024-01-01T00:00Z"):
        assert client.get("/api/imports?" + invalid).status_code == 400
    with patch("imports_routes.es_client") as mock, patch.object(app.logger, "warning"):
        mock.return_value.__enter__.return_value.search.side_effect = ConnectionError()
        assert find(status="unknown")["total"] == 110
        assert client.get("/api/imports?indexed_max=0").status_code == 503
    print("PASS 110 imports, 105 dates identiques, 7 filtres combinés, 4 exports, 10 refus, panne ES")


if __name__ == "__main__":
    run()
