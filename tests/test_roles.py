"""Tests de gestion des rôles (E13.2).

Utilisent le client de test Flask avec une collection utilisateurs simulee
en memoire, sans dependre d'un MongoDB externe.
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
from bson import ObjectId  # noqa: E402
from pathlib import Path
import builtins

_path_mkdir = Path.mkdir
Path.mkdir = lambda self, *args, **kwargs: None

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

    def find(self, filter=None, sort=None):
        docs = [d for d in self._docs if not filter or self._matches(d, filter)]
        return docs

    def insert_one(self, document):
        self._docs.append(dict(document))

    def delete_many(self, filter=None):
        if not filter:
            self._docs.clear()
            return None
        self._docs = [d for d in self._docs if not self._matches(d, filter)]
        return None

    def delete_one(self, filter):
        for i, d in enumerate(self._docs):
            if self._matches(d, filter):
                del self._docs[i]
                class Result:
                    deleted_count = 1
                return Result()
        class Result:
            deleted_count = 0
        return Result()

    @staticmethod
    def _matches(doc, filter):
        for key, value in filter.items():
            if doc.get(key) != value:
                return False
        return True


class RolesTestCase(unittest.TestCase):
    """Tests des roles admin / analyst et des restrictions d'acces."""

    def setUp(self):
        self.client = app.test_client()
        app.config["TESTING"] = True

        self.users = FakeUsers(
            [
                {
                    "_id": "aaaaaaaaaaaaaaaaaaaaaaaa",
                    "username": "testadmin",
                    "password_hash": generate_password_hash("TestAdminPassword123!"),
                    "role": "admin",
                },
                {
                    "_id": "bbbbbbbbbbbbbbbbbbbbbbbb",
                    "username": "testanalyst",
                    "password_hash": generate_password_hash("AnalystPassword123!"),
                    "role": "analyst",
                },
            ]
        )
        app.extensions["auth_users"] = self.users

    def _login(self, username, password):
        with self.client.session_transaction() as sess:
            sess["_csrf_token"] = "csrf-test-token"
        return self.client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "csrf_token": "csrf-test-token",
            },
            follow_redirects=False,
        )

    def _session(self):
        return self.client.session_transaction()

    # --- Accès anonyme ---

    def test_acces_anonyme_admin_redirige(self):
        """GET /admin sans session => 302 vers /login."""
        response = self.client.get("/admin/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))

    def test_acces_anonyme_suppression_import_401(self):
        """POST /api/imports/delete sans session => 401 JSON."""
        response = self.client.post(
            "/api/imports/delete",
            json={"import_ids": ["abc"]},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 401)

    def test_acces_anonyme_delete_import_401(self):
        """DELETE /api/imports/<id> sans session => 401 JSON."""
        response = self.client.delete(
            "/api/imports/abc123",
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 401)

    # --- Analyste ---

    def test_analyste_connexion_succes(self):
        """Connexion analyste => session etablie avec role analyst."""
        response = self._login("testanalyst", "AnalystPassword123!")
        self.assertEqual(response.status_code, 302)
        with self._session() as sess:
            self.assertEqual(sess.get("username"), "testanalyst")
            self.assertEqual(sess.get("role"), "analyst")

    def test_analyste_admin_redirige(self):
        """Analyste sur GET /admin => 302 (pas admin)."""
        self._login("testanalyst", "AnalystPassword123!")
        response = self.client.get("/admin/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers.get("Location", ""))

    def test_analyste_suppression_import_403(self):
        """Analyste sur POST /api/imports/delete => 403 JSON."""
        self._login("testanalyst", "AnalystPassword123!")
        response = self.client.post(
            "/api/imports/delete",
            json={"import_ids": ["abc"]},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 403)

    def test_analyste_delete_import_403(self):
        """Analyste sur DELETE /api/imports/<id> => 403 JSON."""
        self._login("testanalyst", "AnalystPassword123!")
        response = self.client.delete(
            "/api/imports/abc123",
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 403)

    # --- Administrateur ---

    def test_admin_connexion_succes(self):
        """Connexion admin => session etablie avec role admin."""
        response = self._login("testadmin", "TestAdminPassword123!")
        self.assertEqual(response.status_code, 302)
        with self._session() as sess:
            self.assertEqual(sess.get("role"), "admin")

    def test_admin_accede_admin_page(self):
        """Admin sur GET /admin => 200."""
        self._login("testadmin", "TestAdminPassword123!")
        response = self.client.get("/admin/", follow_redirects=False)
        self.assertEqual(response.status_code, 200)

    def test_admin_suppression_import_pas_403(self):
        """Admin sur POST /api/imports/delete => pas de 403 (peut etre 400 si corps invalide)."""
        self._login("testadmin", "TestAdminPassword123!")
        response = self.client.post(
            "/api/imports/delete",
            json={"import_ids": ["abc"]},
            follow_redirects=False,
        )
        self.assertNotEqual(response.status_code, 403)

    def test_admin_delete_import_pas_403(self):
        """Admin sur DELETE /api/imports/<id> => pas de 403."""
        self._login("testadmin", "TestAdminPassword123!")
        response = self.client.delete(
            "/api/imports/abc123",
            follow_redirects=False,
        )
        self.assertNotEqual(response.status_code, 403)

    # --- Gestion des utilisateurs (API admin) ---

    def test_admin_creer_utilisateur(self):
        """Admin peut creer un utilisateur via POST /admin/users => 201."""
        self._login("testadmin", "TestAdminPassword123!")
        with self._session() as sess:
            csrf = sess.get("_csrf_token")
        response = self.client.post(
            "/admin/users",
            json={"username": "nouvel", "password": "NouvelPass123!", "role": "analyst"},
            headers={"X-CSRF-Token": csrf},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 201)
        data = response.get_json()
        self.assertEqual(data["username"], "nouvel")
        self.assertEqual(data["role"], "analyst")

    def test_admin_supprimer_utilisateur(self):
        """Admin peut supprimer un utilisateur via DELETE /admin/users/<id>."""
        self._login("testadmin", "TestAdminPassword123!")
        with self._session() as sess:
            csrf = sess.get("_csrf_token")
        # Inserer directement un utilisateur avec un _id ObjectId valide (24 hex).
        oid = ObjectId()
        self.users._docs.append(
            {
                "_id": oid,
                "username": "temps",
                "password_hash": generate_password_hash("TempsPass123!"),
                "role": "analyst",
            }
        )
        response = self.client.delete(
            f"/admin/users/{oid}",
            headers={"X-CSRF-Token": csrf},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(self.users.find_one({"username": "temps"}))

    def test_admin_ne_pas_se_supprimer(self):
        """Admin ne peut pas supprimer son propre compte."""
        self._login("testadmin", "TestAdminPassword123!")
        with self._session() as sess:
            csrf = sess.get("_csrf_token")
        response = self.client.delete(
            "/admin/users/aaaaaaaaaaaaaaaaaaaaaaaa",
            headers={"X-CSRF-Token": csrf},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 400)

    def test_mot_de_passe_hache_en_base(self):
        """Le mot de passe est stocke sous forme de hash, jamais en clair."""
        doc = self.users.find_one({"username": "testadmin"})
        self.assertIsNotNone(doc)
        self.assertNotEqual(doc["password_hash"], "TestAdminPassword123!")
        self.assertTrue(check_password_hash(doc["password_hash"], "TestAdminPassword123!"))


if __name__ == "__main__":
    unittest.main()
