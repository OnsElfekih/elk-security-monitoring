"""Authentification Flask : connexion, deconnexion, sessions, protection des routes.

Variables d'environnement requises (aucune valeur par défaut sensible) :
  FLASK_SECRET_KEY : cle secrete des sessions Flask
  ADMIN_PASSWORD   : mot de passe du premier compte administrateur
Optionnelles :
  ADMIN_USERNAME   : identifiant du premier admin (défaut "admin")
  FLASK_SESSION_SECURE : "1" pour activer les cookies Secure (HTTPS en prod)
  MONGO_DB_NAME    : nom de la base MongoDB (défaut : base par defaut de l'URI)
"""

from __future__ import annotations

import os
import secrets
from datetime import datetime, timezone
from functools import wraps

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from pymongo import MongoClient
from pymongo.errors import PyMongoError


bp_auth = Blueprint("auth", __name__, template_folder="templates", url_prefix="")


# ---------------------------------------------------------------------------
# Routes du blueprint (definies avant enregistrement sur l'application).
# ---------------------------------------------------------------------------

@bp_auth.get("/login")
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.page_dashboard"))
    return render_template("login.html")


@bp_auth.post("/login")
def login_post():
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""

    users = current_app.extensions.get("auth_users")
    if users is None:
        return render_template("login.html", error="Service d'authentification indisponible"), 503

    user = users.find_one({"username": username})
    if not user or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="Identifiant ou mot de passe invalide"), 401

    session.clear()
    session["user_id"] = str(user["_id"])
    session["username"] = user["username"]
    session["role"] = user.get("role", "analyst")
    session["_csrf_token"] = secrets.token_hex(32)

    next_url = request.form.get("next") or request.args.get("next") or "/dashboard"
    return redirect(next_url)


@bp_auth.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))


# ---------------------------------------------------------------------------
# Initialisation de l'application.
# ---------------------------------------------------------------------------

def init_app(app):
    """Initialiser l'authentification sur l'application Flask.

    Lit FLASK_SECRET_KEY et ADMIN_PASSWORD depuis l'environnement.
    Leve une RuntimeError avec un message en francais si l'une manque.
    Cree le premier compte administrateur si la collection users est vide.
    """
    secret_key = os.getenv("FLASK_SECRET_KEY")
    admin_password = os.getenv("ADMIN_PASSWORD")

    if not secret_key:
        raise RuntimeError(
            "Variable d'environnement manquante : FLASK_SECRET_KEY. "
            "Definissez-la dans .env (laboratoire uniquement, pas de valeur par defaut)."
        )
    if not admin_password:
        raise RuntimeError(
            "Variable d'environnement manquante : ADMIN_PASSWORD. "
            "Definissez-la dans .env (laboratoire uniquement, pas de valeur par defaut)."
        )

    app.secret_key = secret_key
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.getenv("FLASK_SESSION_SECURE", "0") == "1"

    admin_username = os.getenv("ADMIN_USERNAME", "admin")

    mongo_uri = os.getenv("MONGO_URI", "mongodb://mongo:27017/elksecurity")
    mongo_db_name = os.getenv("MONGO_DB_NAME")
    try:
        mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
        mongo_db = (
            mongo_client.get_database(mongo_db_name)
            if mongo_db_name
            else mongo_client.get_default_database()
        )
        users_collection = mongo_db["users"]
        app.extensions["auth_users"] = users_collection
        app.extensions["auth_mongo_client"] = mongo_client

        # Creer le premier compte administrateur si la collection est vide.
        try:
            if users_collection.count_documents({}) == 0:
                users_collection.insert_one(
                    {
                        "username": admin_username,
                        "password_hash": generate_password_hash(admin_password),
                        "role": "admin",
                        "created_at": datetime.now(timezone.utc),
                    }
                )
                app.logger.info("Compte administrateur cree : %s", admin_username)
        except PyMongoError as error:
            app.logger.warning(
                "Impossible de creer le premier compte administrateur : %s", error
            )
    except PyMongoError as error:
        app.extensions["auth_users"] = None
        app.extensions["auth_mongo_client"] = None
        app.logger.warning(
            "MongoDB indisponible au demarrage : l'authentification sera degradee (%s)",
            error,
        )

    # Enregistrer le blueprint d'authentification (apres definition de ses routes).
    app.register_blueprint(bp_auth)

    # Processeur de contexte : exposer l'utilisateur connecte et le CSRF dans les templates.
    @app.context_processor
    def _inject_auth():
        return {
            "current_username": session.get("username"),
            "current_user_role": session.get("role"),
            "csrf_token": session.get("_csrf_token"),
        }

    def _csrf_error(req):
        if req.path.startswith("/api/"):
            return jsonify({"error": "Jeton CSRF invalide"}), 400
        return ("Jeton CSRF invalide", 400)

    def _check_csrf_token():
        """Verifier le jeton CSRF pour les methodes modifiantes."""
        token = session.get("_csrf_token")
        if not token:
            return _csrf_error(request)

        provided = (
            request.headers.get("X-CSRF-Token")
            or request.form.get("csrf_token")
        )
        if request.is_json:
            data = request.get_json(silent=True) or {}
            provided = provided or data.get("csrf_token")

        if not provided or provided != token:
            return _csrf_error(request)
        return None

    @app.before_request
    def _auth_and_csrf_protection():
        path = request.path

        # Routes publiques statiques et de sante (aucune authentification, aucun CSRF).
        public_exact = {
            "/health",
            "/api/elasticsearch/health",
            "/",
            "/openapi.json",
            "/swagger/",
        }
        public_prefixes = ("/static/",)

        if path in public_exact or path.startswith(public_prefixes):
            return None

        # Connexion : GET public (genere un jeton CSRF), POST exige le jeton CSRF
        # mais n'exige pas d'authentification prealable (gere par la vue).
        if path == "/login":
            if request.method == "GET":
                session.setdefault("_csrf_token", secrets.token_hex(32))
                return None
            if request.method == "POST":
                error = _check_csrf_token()
                if error is not None:
                    return error
                return None

        # Deconnexion : POST uniquement, exige l'authentification.
        # Pas de verification CSRF stricte : c'est une deconnexion, pas une
        # modification de donnees sensibles.
        if path == "/logout":
            if "user_id" not in session:
                return redirect(url_for("auth.login"))
            if request.method != "POST":
                return redirect(url_for("auth.login"))
            return None

        # Toutes les autres routes exigent une authentification.
        if "user_id" not in session:
            if path.startswith("/api/"):
                return jsonify({"error": "Authentification requise"}), 401
            return redirect(url_for("auth.login", next=path))

        # S'assurer qu'un jeton CSRF existe pour les pages protegees.
        session.setdefault("_csrf_token", secrets.token_hex(32))

        # Verification du role pour les voies administratives et de suppression d'imports.
        admin_prefixes = ("/admin/",)
        if path.startswith(admin_prefixes):
            if session.get("role") != "admin":
                return redirect(url_for("auth.login", next=path))
        # Suppression d'imports : reservee a l'administrateur.
        if path == "/api/imports/delete" and request.method == "POST":
            if session.get("role") != "admin":
                return jsonify({"error": "Accès réservé à l'administrateur"}), 403
        if path.startswith("/api/imports/") and request.method == "DELETE":
            if session.get("role") != "admin":
                return jsonify({"error": "Accès réservé à l'administrateur"}), 403
        # Configuration des regles / alertes : reservee a l'administrateur.
        if path.startswith("/api/alerts/") and request.method == "POST":
            if session.get("role") != "admin":
                return jsonify({"error": "Accès réservé à l'administrateur"}), 403

        # Protection CSRF sur les methodes modifiantes.
        if request.method in ("POST", "PUT", "DELETE", "PATCH"):
            error = _check_csrf_token()
            if error is not None:
                return error

        return None


def login_required(view):
    """Decorateur : exiger une authentification pour une vue HTML."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def require_auth(view):
    """Decorateur : exiger une authentification pour une route API (401 JSON)."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentification requise"}), 401
        return view(*args, **kwargs)

    return wrapped


def role_required(role):
    """Decorateur : exiger un role donne pour une vue HTML."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("auth.login", next=request.path))
            if session.get("role") != role:
                return redirect(url_for("auth.login", next=request.path))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def require_role(role):
    """Decorateur : exiger un role donne pour une route API (403 JSON)."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({"error": "Authentification requise"}), 401
            if session.get("role") != role:
                return jsonify({"error": "Accès réservé à l'administrateur"}), 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


def get_current_user():
    """Retourner l'utilisateur connecte depuis la session, ou None."""
    if "user_id" not in session:
        return None
    return {
        "id": session["user_id"],
        "username": session.get("username"),
        "role": session.get("role"),
    }
