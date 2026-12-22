"""E12.1 : tests isolés et comparaison facultative avec la pile locale en lecture seule."""
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.request import urlopen

from flask import Flask
from pymongo.errors import ConnectionFailure

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
from dashboard_routes import bp_dashboard


ROUTE = "/api/dashboard/overview"
INDICES = ["security-network", "security-auth-json", "security-auth-txt", "security-events"]


class DashboardOverviewTest(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(bp_dashboard)
        self.files = MagicMock()
        self.files.count_documents.return_value = 7
        app.extensions["mongo_db"] = {"file_imports": self.files}
        self.http = app.test_client()
        search = patch("dashboard_routes.client.search")
        self.search = search.start()
        self.addCleanup(search.stop)
        self.search.return_value = {
            "timed_out": False, "_shards": {"failed": 0},
            "hits": {"total": {"value": 25000}},
            "aggregations": {"today": {"doc_count": 10}, "errors": {"doc_count": 3}},
        }

    @patch("dashboard_routes.datetime")
    def test_global_counts_and_utc_year_boundary(self, clock):
        clock.now.return_value = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        response = self.http.get(ROUTE + "?source=txt&start=2026-12-31T22:00:00Z")
        self.assertEqual(response.status_code, 200)
        clock.now.assert_called_once_with(timezone.utc)
        self.assertEqual(response.json, {
            "total_logs": 25000, "logs_today": 10, "errors": 3, "imported_files": 7,
            "indices": INDICES, "time_field": "@timestamp", "date_utc": "2026-12-31",
        })
        self.files.count_documents.assert_called_once_with({})
        args = self.search.call_args.kwargs
        self.assertEqual(args["index"], INDICES)
        self.assertTrue(args["track_total_hits"])
        self.assertFalse(args["allow_partial_search_results"])
        self.assertNotIn("query", args)
        self.assertEqual(args["aggs"]["today"]["filter"]["range"]["@timestamp"], {
            "gte": "2026-12-31T00:00:00+00:00", "lt": "2027-01-01T00:00:00+00:00",
        })
        terms = args["aggs"]["errors"]["filter"]["bool"]["should"]
        expected = {"value": "ERROR", "case_insensitive": True}
        self.assertEqual(terms[0]["term"]["level.keyword"], expected)
        self.assertEqual(terms[1]["bool"]["filter"]["term"]["level"], expected)

    def check_unavailable(self):
        with self.assertLogs(level="ERROR"):
            response = self.http.get(ROUTE)
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json, {"error": "Indicateurs globaux indisponibles"})

    def test_mongo_unavailable(self):
        self.files.count_documents.side_effect = ConnectionFailure("mongo")
        self.check_unavailable()

    def test_elasticsearch_timeout(self):
        self.search.return_value["timed_out"] = True
        self.check_unavailable()

    def test_incomplete_search(self):
        self.search.return_value["_shards"]["failed"] = 1
        self.check_unavailable()


@unittest.skipUnless(os.getenv("TEST_LIVE_DASHBOARD") == "1", "Pile Docker requise")
class DashboardLiveTest(unittest.TestCase):
    def test_http_counts_and_openapi(self):
        from app import es, mongo_db

        def get(path):
            with urlopen("http://127.0.0.1:5000" + path, timeout=10) as response:
                return json.load(response)

        data = get(ROUTE)
        spec = get("/openapi.json")["paths"][ROUTE]["get"]["responses"]["200"]
        self.assertEqual(set(spec["content"]["application/json"]["schema"]["required"]), set(data))
        self.assertEqual(data["indices"], INDICES)
        self.assertEqual(data["date_utc"], datetime.now(timezone.utc).date().isoformat())
        self.assertEqual(data["time_field"], "@timestamp")
        self.assertEqual(data["total_logs"], sum(es.count(index=i)["count"] for i in INDICES))
        today = {"range": {"@timestamp": {"gte": "now/d", "lt": "now+1d/d", "time_zone": "UTC"}}}
        self.assertEqual(data["logs_today"], es.count(index=INDICES, query=today)["count"])
        # Choisir le champ exact selon chaque mapping réellement installé.
        errors = 0
        for index, mapping in es.indices.get_mapping(index=INDICES).items():
            level = mapping["mappings"]["properties"].get("level")
            if level:
                field = "level" if level["type"] == "keyword" else "level.keyword"
                query = {"term": {field: {"value": "ERROR", "case_insensitive": True}}}
                errors += es.count(index=index, query=query)["count"]
        self.assertEqual(data["errors"], errors)
        self.assertEqual(data["imported_files"], mongo_db.file_imports.count_documents({}))
        print(data)


if __name__ == "__main__":
    unittest.main()
