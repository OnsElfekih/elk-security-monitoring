"""Contrôles sans écriture des états d'ingestion, à exécuter dans Flask."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from app import app
from imports_routes import ingestion_status


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.es = Mock()
        self.entry = dict(filename="test.csv", import_id="a"*32, extension="csv",
                          index="security-network", expected=10, bytes=400,
                          created_at=datetime.now(timezone.utc).replace(tzinfo=None))

    def status(self, count, errors=0, failed=0):
        self.es.search.return_value = {
            "hits": {"total": {"value": count}}, "timed_out": False,
            "_shards": {"failed": failed},
            "aggregations": {"errors": {"doc_count": errors}},
        }
        with app.app_context():
            result = ingestion_status(self.es, self.entry)
        self.assertEqual(self.es.search.call_args.kwargs["query"],
                         {"term": {"import_id.keyword": self.entry["import_id"]}})
        return result

    def test_exact(self):
        self.assertEqual(self.status(10)["status"], "indexed")
        self.assertEqual(self.status(11)["status"], "error")

    def test_processing(self):
        self.assertIsNone(self.status(5)["diagnostic"])
        self.entry["created_at"] -= timedelta(minutes=6)
        result = self.status(5)
        self.assertEqual(result["status"], "processing")
        self.assertIn("Logstash", result["diagnostic"])

    def test_tagged(self):
        result = self.status(10, errors=1)
        self.assertEqual((result["status"], result["error_count"]), ("error", 1))

    def test_incomplete_or_offline(self):
        with self.assertLogs(level="WARNING"):
            self.assertIsNone(self.status(10, failed=1)["indexed"])
            self.es.search.side_effect = ConnectionError()
            result = self.status(0)
            self.assertEqual(result["status"], "unknown")
            self.assertIsNone(result["indexed"])
            self.assertIn("Elasticsearch", result["diagnostic"])


if __name__ == "__main__":
    unittest.main()
