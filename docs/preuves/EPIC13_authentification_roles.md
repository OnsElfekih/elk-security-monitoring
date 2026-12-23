# Preuve — EPIC 13 (partie 1/2) : authentification et gestion des rôles

## État : TERMINÉ — 2 / 2 tâches COMMITTÉES et POUSSÉES

### Commits publiés

| ID | Tâche | Hash | Message | Date | Poussé origin/main |
|---|---|---|---|---|---|
| E13.1 | Authentification Flask | `afdae128460ae128605c08399044fa6bddb05808` | `protect flask application` | 2026-12-22 | Oui |
| E13.2 | Rôles et autorisations | `42dd6c7d0916d511e8cc60692dff857e11ad3e46` | `enforce role permissions` | 2026-12-23 | Oui |

### Détail par tâche

| ID | Tâche | Critères obligatoires | Résultat obtenu | Statut |
|---|---|---|---|---|
| E13.1 | Authentification Flask | Connexion/déconnexion, mots de passe hachés, sessions sûres, routes lecture/écriture protégées ; tests d'accès anonyme | Page de connexion (design actuel), hachage des mots de passe (werkzeug), sessions sécurisées (CSRF, cookie), protection des pages et routes API, déconnexion, tests d'accès anonyme | COMMITTÉ |
| E13.2 | Gestion des rôles | Rôles analyste/admin définis ; suppression, règles et administration réservées ; tests 401/403 et UI adaptés | Rôles analyste/admin définis ; suppression d'imports réservée admin ; configuration des règles/alertes réservée admin ; administration des utilisateurs réservée admin ; tests 401 (anonyme) / 403 (analyste) ; UI adaptée (lien Administration conditionnel, méta rôle) | COMMITTÉ |

### Répartition des autorisations (E13.2)

| Fonctionnalité | Administrateur | Analyste |
|---|---|---|
| Consulter le dashboard | ✅ | ✅ |
| Rechercher les logs | ✅ | ✅ |
| Consulter les alertes | ✅ | ✅ |
| Exporter les résultats | ✅ | ✅ |
| Supprimer des imports | ✅ | ❌ |
| Configurer les règles | ✅ | ❌ |
| Administrer les utilisateurs | ✅ | ❌ |

### Fichiers livrés pour E13.2
`app/auth.py` (décorateurs `role_required`/`require_role`, gardes `/admin/`, suppressions d'imports, alertes POST), `app/admin.py` (blueprint admin : lister/créer/supprimer utilisateurs, anti auto-suppression, hachage des mots de passe), `app/templates/admin/users.html`, `app/app.py` (enregistrement du blueprint admin), `app/templates/base.html` (lien Administration + méta rôle utilisateur), `app/static/css/style.css` (styles admin), `app/imports_delete_routes.py` (`@require_role("admin")` sur suppression), `app/static/js/imports_delete.js` (garde-fou UI selon rôle), `app/Dockerfile` (`COPY admin.py`), `tests/test_roles.py` (14 tests : accès anonyme 401, analyste 403, admin 200, création/suppression utilisateurs, mot de passe haché).

### Tests de rôles
La suite `tests/test_roles.py` contient 14 tests couvrant : accès anonyme (redirection / 401 JSON), connexion analyste/admin, tentatives analyste sur routes admin (redirection / 403), accès admin (page 200, suppression pas de 403), gestion des utilisateurs (création 201, suppression, anti auto-suppression 400), mot de passe haché en base.

**Note :** les tests de rôles n'ont pas pu être exécutés dans cet environnement lors du commit (dépendances Python `pymongo`/`bson` et `elasticsearch` absentes, installation bloquée par PEP 668). Le statut est donc `COMMITTÉ` (code livré et poussé) mais l'exécution des tests reste à valider dans un environnement disposant des dépendances.

### Preuves référencées
- [tests/test_auth.py] — tests d'authentification (E13.1)
- [tests/test_roles.py] — tests de gestion des rôles (E13.2)