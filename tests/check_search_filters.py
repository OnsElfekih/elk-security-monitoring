"""E12.3. Uniquement dans Flask de test avec historique MongoDB temporaire."""
import csv
import io
import os
import unittest
from datetime import datetime
from unittest.mock import patch

from app import app, es, search_history_collection


def check_isolation():
    if (os.getenv("MONGO_URI") != "mongodb://e123-mongo:27017/e123_test"
            or search_history_collection.full_name != "e123_test.search_history"):
        raise RuntimeError("Utiliser la base MongoDB temporaire E12.3")


class FilterTest(unittest.TestCase):
    def setUp(self):
        check_isolation()
        self.http = app.test_client()

    def events(self, **params):
        result = self.http.get("/api/events", query_string=params)
        self.assertEqual(result.status_code, 200, result.data[:300])
        return result.json

    def test_sources(self):
        for source, words, service in [("txt", '"Failed password"', "ssh"),
                                       ("json", "ssh success", "SSH"),
                                       ("network", "network_flow benign", "__missing__")]:
            with self.subTest(source=source):
                params = dict(source=source, level="__missing__", service=service, full_text=words,
                              start="2026-11-01T01:00:00+01:00", end="2027-01-01T00:00:00Z",
                              sort_by="timestamp", order="desc")
                first = self.events(**params)
                second = self.events(**params, page=2)
                print(source, first["total"], first["count"], second["count"])
                self.assertEqual(first["filters"]["start"], "2026-11-01T00:00:00Z")
                self.assertEqual((first["count"], second["count"]), (50, 50))
                page = first["events"] + second["events"]
                ids = [event["id"] for event in page]
                self.assertEqual(len(set(ids)), 100)
                dates = [datetime.fromisoformat(e["data"]["@timestamp"]) for e in page]
                self.assertEqual(dates, sorted(dates, reverse=True))
                detail = self.http.get(f"/api/events/{source}/{ids[0]}")
                self.assertEqual(detail.json["event"], page[0])
                export = self.http.get("/api/events/export", query_string=params)
                self.assertEqual(export.status_code, 200)
                rows = list(csv.DictReader(io.StringIO(export.data.decode("utf-8-sig"))))
                self.assertEqual(len(rows), first["total"])
                self.assertEqual([r["id"] for r in rows[:100]], ids)
                self.assertTrue(all(r["service"] == ("" if source == "network" else "ssh")
                                    and r["level"] == "" for r in rows))
                entry = self.http.get("/api/history").json["history"][0]
                self.assertEqual(entry["filters"], first["filters"])
                self.assertEqual(entry["full_text"], words)
                self.assertEqual(entry["source"], source)
                self.assertEqual(entry["total"], first["total"])
                asc = self.events(**{**params, "sort_by": "id", "order": "asc"})
                keys = [r["data"]["event_id"] for r in asc["events"]]
                self.assertEqual(keys, sorted(keys))

    def test_dates(self):
        first = self.events(source="txt", sort_by="timestamp")["events"][0]
        instant = first["data"]["@timestamp"]
        self.assertEqual(self.events(source="txt", end=instant)["total"], 0)
        self.assertEqual(self.events(source="txt", start=instant, sort_by="timestamp")["events"][0], first)
        before = search_history_collection.count_documents({})
        for bad in [{"start": "2026-11-01T00:00"}, {"end": "abc"},
                    {"start": instant, "end": instant},
                    {"start": instant, "end": "2020-01-01T00:00:00Z"}]:
            for route in ["/api/events", "/api/events/export"]:
                self.assertEqual(self.http.get(route, query_string=bad).status_code, 400)
        self.assertEqual(search_history_collection.count_documents({}), before)

    def test_options_and_window(self):
        options = self.http.get("/api/search/options?source=txt").json
        self.assertIn("ssh", options["services"])
        self.assertEqual(options["levels"], [])
        self.assertEqual(self.events(level="ERROR")["total"], 0)
        self.assertEqual(self.events(source="network", service="ssh")["total"], 0)
        self.assertEqual(self.events(source="json", service="__missing__")["total"], 2)
        final = self.events(source="network", page=200)
        self.assertEqual(final["pagination"]["total_pages"], 200)
        self.assertFalse(final["pagination"]["has_next"])
        self.assertEqual(self.http.get("/api/events?page=201").status_code, 400)
        for size in (10, 20):
            self.assertEqual(self.events(source="json", size=size)["count"], size)

    def test_level_runtime_only(self):
        # Ajouter un champ calculé pour cette requête, sans changer le mapping persistant.
        search = es.search
        def with_level(**kwargs):
            return search(**kwargs, runtime_mappings={
                "level.keyword": {"type": "keyword", "script": "emit('WARN')"}
            })
        with patch.object(es, "search", side_effect=with_level):
            self.assertGreater(self.events(source="txt", service="ssh", level="warn")["total"], 0)
            self.assertEqual(self.events(source="txt", level="error")["total"], 0)


if __name__ == "__main__":
    unittest.main()
