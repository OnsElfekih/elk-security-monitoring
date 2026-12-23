"""Administration des utilisateurs (roles admin / analyst).

Reservee au role administrateur. Permet de lister, creer et supprimer
les comptes utilisateurs stockes dans la collection MongoDB `users`.
"""
from __future__ import annotations

from datetime import datetime, timezone
from bson import ObjectId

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
from werkzeug.security import generate_password_hash


bp_admin = Blueprint("admin", __name__, template_folder="templates", url_prefix="/admin")


def init_admin(app):
    """Enregistrer le blueprint d'administration sur l'application."""
    app.register_blueprint(bp_admin)


def _is_admin():
    return session.get("role") == "admin"


def _users_collection():
    return current_app.extensions.get("auth_users")


# ---------------------------------------------------------------------------
# Page d'administration (HTML)
# ---------------------------------------------------------------------------

@bp_admin.get("/")
def admin_page():
    if not _is_admin():
        return redirect(url_for("auth.login", next=request.path))
    users = _users_collection()
    if users is None:
        return render_template("admin/users.html", users=[], error="Service indisponible")
    user_list = []
    for doc in users.find({}):
        user_list.append({
            "id": str(doc["_id"]),
            "username": doc.get("username", ""),
            "role": doc.get("role", "analyst"),
            "created_at": doc.get("created_at"),
        })
    user_list.sort(key=lambda u: u["username"])
    current = session.get("username")
    return render_template("admin/users.html", users=user_list, current_username=current)


# ---------------------------------------------------------------------------
# API d'administration des utilisateurs
# ---------------------------------------------------------------------------

@bp_admin.get("/users")
def api_list_users():
    if not _is_admin():
        return jsonify({"error": "Accès réservé à l'administrateur"}), 403
    users = _users_collection()
    if users is None:
        return jsonify({"error": "Service indisponible"}), 503
    user_list = []
    for doc in users.find({}):
        created = doc.get("created_at")
        user_list.append({
            "id": str(doc["_id"]),
            "username": doc.get("username", ""),
            "role": doc.get("role", "analyst"),
            "created_at": created.isoformat() if created else None,
        })
    return jsonify(users=user_list)


@bp_admin.post("/users")
def api_create_user():
    if not _is_admin():
        return jsonify({"error": "Accès réservé à l'administrateur"}), 403
    users = _users_collection()
    if users is None:
        return jsonify({"error": "Service indisponible"}), 503

    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    role = data.get("role", "analyst")

    if role not in ("admin", "analyst"):
        return jsonify({"error": "Role invalide"}), 400
    if not username or not password:
        return jsonify({"error": "Identifiant et mot de passe requis"}), 400
    if users.find_one({"username": username}):
        return jsonify({"error": "Utilisateur déjà existant"}), 409

    users.insert_one({
        "username": username,
        "password_hash": generate_password_hash(password),
        "role": role,
        "created_at": datetime.now(timezone.utc),
    })
    return jsonify({
        "message": "Utilisateur cree",
        "username": username,
        "role": role,
    }), 201


@bp_admin.delete("/users/<user_id>")
def api_delete_user(user_id):
    if not _is_admin():
        return jsonify({"error": "Accès réservé à l'administrateur"}), 403
    users = _users_collection()
    if users is None:
        return jsonify({"error": "Service indisponible"}), 503

    try:
        oid = ObjectId(user_id)
    except Exception:
        return jsonify({"error": "Identifiant utilisateur invalide"}), 400

    # Empêcher un admin de se supprimer lui-même.
    current_id = session.get("user_id")
    if current_id and str(oid) == current_id:
        return jsonify({"error": "Vous ne pouvez pas supprimer votre propre compte"}), 400

    result = users.delete_one({"_id": oid})
    if result.deleted_count == 0:
        return jsonify({"error": "Utilisateur introuvable"}), 404
    return jsonify({"message": "Utilisateur supprime"})
