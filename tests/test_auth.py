"""Tests d'authentification Flask (E13.1).

Utilisent le client de test Flask avec une collection utilisateurs simulee
en memoire, sans dependre d'un MongoDB externe ni de la base production.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "app"))

os.environ.setdefault("FLASK_SECRET_KEY", "test-secret-key-do-not-use-in-production")
os.environ.setdefault("ADMIN_PASSWORD", "TestAdminPassword123!")
os.environ.setdefault("ADMIN_USERNAME", "testadmin")

import unittest  # noqa: E402

from werkzeug.security import check_password_hash, generate_password_hash  # noqa: E402
from pathlib import Path
import builtins
import io

# L'import de app tente de creer /data/inbox (inexistant hors Docker).
# Les tests n'en ont pas besoin : on neutralise cet appel.
_path_mkdir = Path.mkdir
Path.mkdir = lambda self, *args, **kwargs: None

# L'import de app lit /app/docs/api/openapi.yaml (chemin conteneur).
# On redirige vers le fichier local.
_original_open = builtins.open

def _fake_open(file, *args, **kwargs):
    if file == "/app/docs/api/openapi.yaml":
        return _original_open("docs/api/openapi.yaml", *args, **kwargs)
    return _original_open(file, *args, **kwargs)

builtins.open = _fake_open

import app as app_module  # noqa: E402

Path.mkdir = _path_mkdir
builtins.open = _original_open

app = app_module.app  # noqa: E402


class FakeUsers:
    """Collection utilisateurs simulee en memoire pour les tests."""

    def __init__(self, documents=None):
        self._docs = list(documents or [])

    def count_documents(self, filter=None):
        if not filter:
            return len(self._docs)
        return sum(1 for d in self._docs if self._matches(d, filter))

    def find_one(self, filter):
        for d in self._docs:
            if self._matches(d, filter):
                return dict(d)
        return None

    def insert_one(self, document):
        self._docs.append(dict(document))

    def delete_many(self, filter=None):
        if not filter:
            self._docs.clear()
            return None
        self._docs = [d for d in self._docs if not self._matches(d, filter)]
        return None

    @staticmethod
    def _matches(doc, filter):
        for key, value in filter.items():
            if doc.get(key) != value:
                return False
        return True


class AuthTestCase(unittest.TestCase):
    """Tests de l'authentification et de la protection des routes."""

    def setUp(self):
        self.client = app.test_client()
        app.config["TESTING"] = True

        # Remplacer la collection Mongo par un simulateur en memoire.
        self.users = FakeUsers(
            [
                {
                    "_id": "admin-id",
                    "username": "testadmin",
                    "password_hash": generate_password_hash("TestAdminPassword123!"),
                    "role": "admin",
                }
            ]
        )
        app.extensions["auth_users"] = self.users

    def _login(self, username="testadmin", password="TestAdminPassword123!"):
        with self.client.session_transaction() as sess:
            csrf = sess.get("_csrf_token") or "csrf-test-token"
            sess["_csrf_token"] = csrf
        return self.client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "csrf_token": csrf,
            },
            follow_redirects=False,
        )

    def test_acces_anonyme_page_protegee_redirige(self):
        """GET /dashboard sans session => 302 vers /login."""
        response = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))

    def test_acces_anonyme_api_protegee_401(self):
        """GET /api/events sans session => 401 JSON."""
        response = self.client.get("/api/events", follow_redirects=False)
        self.assertEqual(response.status_code, 401)
        data = response.get_json()
        self.assertIsNotNone(data)
        self.assertIn("requise", data.get("error", ""))

    def test_connexion_echec_mauvais_mot_de_passe(self):
        """POST /login mauvais mot de passe => 401."""
        with self.client.session_transaction() as sess:
            sess["_csrf_token"] = "csrf-test-token"
        response = self.client.post(
            "/login",
            data={
                "username": "testadmin",
                "password": "mauvais",
                "csrf_token": "csrf-test-token",
            },
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 401)

    def test_connexion_succes_et_session(self):
        """POST /login bon mot de passe => session etablie, redirection dashboard."""
        response = self._login()
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.headers.get("Location", ""))

        with self.client.session_transaction() as sess:
            self.assertEqual(sess.get("username"), "testadmin")
            self.assertEqual(sess.get("role"), "admin")
            self.assertIsNotNone(sess.get("_csrf_token"))

    def test_deconnexion_post_vide_session(self):
        """POST /logout => session videe, redirection /login."""
        self._login()
        with self.client.session_transaction() as sess:
            csrf = sess.get("_csrf_token")
        response = self.client.post(
            "/logout",
            data={"csrf_token": csrf},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    def test_mot_de_passe_hache_en_base(self):
        """Le mot de passe est stocke sous forme de hash, jamais en clair."""
        doc = self.users.find_one({"username": "testadmin"})
        self.assertIsNotNone(doc)
        # Jamais stocke en clair.
        self.assertNotEqual(doc["password_hash"], "TestAdminPassword123!")
        # Le hash permet de verifier le mot de passe (werkzeug, format selon version).
        self.assertTrue(
            check_password_hash(doc["password_hash"], "TestAdminPassword123!")
        )

    def test_healthcheck_sans_session(self):
        """GET /health sans session => 200 (route publique)."""
        response = self.client.get("/health", follow_redirects=False)
        self.assertEqual(response.status_code, 200)

    def test_csrf_login_sans_jeton(self):
        """POST /login sans jeton CSRF => 400."""
        response = self.client.post(
            "/login",
            data={"username": "testadmin", "password": "x"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)

    def test_deconnexion_sans_csrf_succede(self):
        """POST /logout sans jeton CSRF => 302 (la deconnexion n'exige pas de CSRF)."""
        self._login()
        response = self.client.post("/logout", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)


if __name__ == "__main__":
    unittest.main()
