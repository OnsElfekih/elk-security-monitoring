"""Exécuter dans Flask. Les requêtes ES sont en lecture seule, l'historique est simulé."""
import csv
import io
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from app import app


class SingleFileTest(unittest.TestCase):
    def setUp(self):
        self.http = app.test_client()

    def test_multiple_files_rejected(self):
        for path, key in [("/api/upload", "file"), ("/api/imports/confirm", "files"),
                          ("/api/imports/preview", "files")]:
            with self.subTest(path=path):
                files = [(io.BytesIO(b"{}"), name) for name in ("a.json", "b.json")]
                response = self.http.post(path, data={key: files})
                self.assertEqual(response.status_code, 400)
                self.assertIn("un seul fichier", response.json["error"])

    def test_preview_one_file(self):
        line = b'{"event_id":"A","source_dataset":"simulated_auth_json"}'
        result = self.http.post("/api/imports/preview", data={"files": (io.BytesIO(line), "a.json")})
        self.assertTrue(result.json["accepted"])
        self.assertEqual(len(result.json["files"]), 1)
        self.assertEqual(len(result.json["files"][0]["sample"]), 1)

    def test_no_size_cap_at_ten_mib(self):
        content = b'{"event_id":"A","source_dataset":"simulated_auth_json"}' + b' ' * (10 * 1024**2)
        result = self.http.post("/api/imports/preview", data={"files": (io.BytesIO(content), "big.json")})
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json["accepted"])
        self.assertEqual(result.json["files"][0]["bytes"], len(content))

    @patch("imports_routes.mongo_collection")
    def test_invalid_after_ten_valid_rows(self, mongo):
        content = b'{"event_id":"A","source_dataset":"simulated_auth_json"}\n' * 10 + b'{}'
        with TemporaryDirectory() as tmp, patch("imports_routes.STAGING", Path(tmp)):
            for action, code in [("preview", 200), ("confirm", 422)]:
                result = self.http.post("/api/imports/" + action,
                                        data={"files": (io.BytesIO(content), "a.jsonl")})
                self.assertEqual(result.status_code, code)
                report = result.json["files"][0]
                self.assertFalse(report["accepted"])
                self.assertEqual((len(report["sample"]), report["valid"], report["rejected"]), (10, 10, 1))
            mongo.assert_not_called()
            self.assertFalse(list(Path(tmp).iterdir()))

    @patch("imports_routes.invalidate_dashboard_cache")
    @patch("imports_routes.mongo_collection")
    def test_confirmation_with_isolated_inbox(self, mongo, invalidate):
        from unittest.mock import MagicMock
        collection = MagicMock()
        mongo.return_value = MagicMock(), collection
        content = b'{"event_id":"A","source_dataset":"simulated_auth_json"}\n' * 12
        with TemporaryDirectory() as tmp, patch("imports_routes.ROOT", Path(tmp)), \
                patch("imports_routes.STAGING", Path(tmp) / "stage"):
            result = self.http.post("/api/imports/confirm", data={"files": (io.BytesIO(content), "a.jsonl")})
            self.assertEqual(result.status_code, 202)
            files = list(Path(tmp).glob("json/upload_*.jsonl"))
            self.assertEqual(len(files), 1)
            self.assertEqual(len(files[0].read_text().splitlines()), 12)
            self.assertEqual(collection.insert_many.call_args.args[0][0]["expected"], 12)
            invalidate.assert_called_once()

    @patch("imports_routes.mongo_collection")
    def test_invalid_never_published(self, mongo):
        with TemporaryDirectory() as tmp, patch("imports_routes.STAGING", Path(tmp)):
            for name, code in [("a.exe", 400), ("a.json", 422), ("a.txt", 422)]:
                result = self.http.post("/api/imports/confirm", data={"files": (io.BytesIO(b"{}"), name)})
                self.assertEqual(result.status_code, code)
            mongo.assert_not_called()
            self.assertFalse(list(Path(tmp).iterdir()))


@unittest.skipUnless(os.getenv("TEST_LIVE_SEARCH") == "1", "Données Elasticsearch du projet requises")
@patch("app.save_search_history")
class SearchTest(unittest.TestCase):
    def search(self, text, source="txt", **params):
        result = app.test_client().get("/api/events", query_string={
            "full_text": text, "source": source, **params
        })
        self.assertEqual(result.status_code, 200, result.data[:200])
        print(source, text, result.json["total"])
        return result.json

    def test_terms_phrase_and_filters(self, history):
        exact = self.search('authentication "Failed password"', status="failure")
        self.assertGreater(exact["total"], 0)
        self.assertEqual(self.search('"password Failed"')["total"], 0)
        self.assertEqual(self.search('"Failed password"', status="success")["total"], 0)
        self.assertGreater(self.search("authenticaton fail")["total"], 0)
        self.assertGreater(self.search("ssh success", "json")["total"], 0)
        self.assertGreater(self.search("network_flow benign", "network")["total"], 0)
        self.assertEqual(self.search("ssh nonexistentxyz", "json")["total"], 0)

    def test_ip_and_csv(self, history):
        ip = self.search('"Failed password"')["events"][0]["data"]["source_ip"]
        text = f'"Failed password" {ip}'
        result = self.search(text)
        self.assertGreater(result["total"], 0)
        self.assertEqual(result["total"], self.search('"Failed password"', source_ip=ip)["total"])
        response = app.test_client().get("/api/events/export", query_string={"full_text": text, "source": "txt"})
        self.assertEqual(response.status_code, 200)
        rows = list(csv.DictReader(io.StringIO(response.data.decode("utf-8-sig"))))
        self.assertEqual(len(rows), result["total"])
        self.assertTrue(all(row["source_ip"] == ip for row in rows))


if __name__ == "__main__":
    unittest.main()
