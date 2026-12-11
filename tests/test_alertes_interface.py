"""Tests du blueprint Alertes sans connexion externe."""

import sys
import unittest
from datetime import datetime, timezone, timedelta

from pathlib import Path
from unittest.mock import MagicMock, patch

from flask import Flask
from pymongo.errors import ConnectionFailure


ROOT = Path(__file__).resolve().parents[1]

APP_DIR = (
    ROOT / "app"
    if (ROOT / "app" / "alertes_routes.py").exists()
    else ROOT
)

sys.path.insert(0, str(APP_DIR))

from alertes_routes import bp_alertes


class TestAlertesInterface(unittest.TestCase):

    def setUp(self):

        app = Flask(
            "alertes_ui_test",
            template_folder=str(APP_DIR / "templates"),
            static_folder=str(APP_DIR / "static")
        )

        app.register_blueprint(bp_alertes)

        app.add_url_rule(
            "/dashboard",
            endpoint="dashboard.page_dashboard",
            view_func=lambda: "Dashboard"
        )

        app.add_url_rule(
            "/kibana",
            endpoint="kibana.kibana_page",
            view_func=lambda: "Kibana"
        )

        app.testing = True

        self.client = app.test_client()

        self.collection = MagicMock()

        self.state = self.collection.database[
            "detection_state"
        ]

        self.state.find_one.return_value = None

        patcher = patch(
            "alertes_routes.get_collection",
            return_value=self.collection
        )

        patcher.start()
        self.addCleanup(patcher.stop)

    def test_page_alertes(self):

        result = self.client.get("/alertes")

        self.assertEqual(result.status_code, 200)

        self.assertIn(
            b"Alertes et anomalies ML", result.data
        )

    def test_boutons_workflow(self):

        result = self.client.get("/alertes")

        for element in [
            b'id="alerts-acknowledge"',
            b'id="alerts-resolve"',
            b'id="alerts-add-comment"'
        ]:

            self.assertIn(element, result.data)

    def test_modele_one_class_svm(self):

        result = self.client.get("/alertes")

        self.assertIn(b"One-Class SVM", result.data)

    def test_alertes_vides(self):

        self.collection.count_documents.return_value = 0

        self.collection.find.return_value.sort.return_value.limit.return_value = []

        result = self.client.get("/api/alerts")

        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json["available"])
        self.assertEqual(result.json["items"], [])
        self.assertEqual(result.json["total"], 0)

    def test_filtre_regle(self):

        self.collection.count_documents.return_value = 0

        self.collection.find.return_value.sort.return_value.limit.return_value = []

        result = self.client.get("/api/alerts?rule=R01")

        self.assertEqual(result.status_code, 200)

        self.collection.count_documents.assert_called_once_with(
            {"detected_rules": "R01"}
        )

    def test_filtre_invalide(self):

        result = self.client.get(
            "/api/alerts?rule=INVALID"
        )

        self.assertEqual(result.status_code, 400)

    def test_limite_invalide(self):

        result = self.client.get(
            "/api/alerts?limit=201"
        )

        self.assertEqual(result.status_code, 400)

    def test_ml_aucune_detection(self):

        self.collection.find_one.return_value = None

        result = self.client.get("/api/ml/status")

        self.assertEqual(result.status_code, 200)
        self.assertFalse(result.json["available"])
        self.assertIsNone(result.json["anomaly_count"])

    def test_ml_modele_disponible(self):

        self.collection.find_one.return_value = {
            "algorithm": "one_class_svm",
            "model_version": "v2",
            "threshold": -0.009493596002190241
        }

        self.collection.count_documents.return_value = 41

        result = self.client.get("/api/ml/status")

        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json["trained"])
        self.assertEqual(result.json["algorithm"], "One-Class SVM")
        self.assertEqual(result.json["model_version"], "v2")
        self.assertEqual(result.json["anomaly_count"], 41)

    def test_mongodb_indisponible(self):

        self.collection.count_documents.side_effect = (
            ConnectionFailure("Test connexion")
        )

        result = self.client.get("/api/alerts")

        self.assertEqual(result.status_code, 503)
        self.assertFalse(result.json["available"])

    def test_commentaire_invalide(self):

        result = self.client.post(
            "/api/alerts/test/comments",
            json={"comment": ""}
        )

        self.assertEqual(result.status_code, 400)



    def configure_worker(self, mode, age):

        self.state.find_one.return_value = {
            "status": "success",
            "mode": mode,
            "interval_seconds": 120,
            "last_attempt_at": (
                datetime.now(timezone.utc)
                - timedelta(seconds=age)
            ),
            "model": {
                "algorithm": "one_class_svm",
                "model_version": "v2",
                "threshold": -0.009493596002190241
            }
        }

        self.collection.find_one.return_value = None
        self.collection.count_documents.return_value = 41

    def test_worker_periodique_actif(self):

        self.configure_worker("periodic", 10)

        result = self.client.get("/api/ml/status")

        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json["worker_active"])

    def test_worker_execution_unique(self):

        self.configure_worker("once", 10)

        result = self.client.get("/api/ml/status")

        self.assertEqual(result.status_code, 200)
        self.assertFalse(result.json["worker_active"])

    def test_worker_inactif_depuis_longtemps(self):

        self.configure_worker("periodic", 600)

        result = self.client.get("/api/ml/status")

        self.assertEqual(result.status_code, 200)
        self.assertFalse(result.json["worker_active"])


if __name__ == "__main__":
    unittest.main()
