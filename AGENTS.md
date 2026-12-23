# ELK Security Monitoring — instructions permanentes

Ce fichier s'applique à tout le dépôt. Lire aussi [le suivi](docs/PROJECT_PROGRESS.md) et [la matrice](docs/REQUIREMENTS_MATRIX.md) avant tout travail. Les instructions explicites de l'utilisateur dans la conversation priment sur ce fichier.

## Mission et périmètre

Terminer les cinq modules obligatoires du cahier des charges, le scénario C, les fonctionnalités intermédiaires (authentification/rôles, cache Redis, API REST/Swagger), les modules avancés G (alerting) et H (temps réel), ainsi que la recherche MongoDB et les notifications. Conserver le ML Python ; ne jamais le présenter comme du ML natif Elasticsearch pleinement conforme.

Architecture de référence : sept services dans `compose.yaml` (Elasticsearch, Logstash, Kibana, MongoDB, Redis, Flask, Detection Worker). Les imports fichiers et le futur streaming Kafka doivent rester deux flux indépendants.

## Reprise de session

1. Lire ce fichier, `docs/PROJECT_PROGRESS.md` et `docs/REQUIREMENTS_MATRIX.md`.
2. Vérifier `git status --short --branch`, les derniers commits et les changements locaux ; ne pas présumer que le suivi reflète l'état réel.
3. Vérifier, si nécessaire à la tâche, les services Docker sans les redémarrer inutilement.
4. Identifier la dernière tâche validée par les preuves de code, tests et Git, puis la prochaine tâche selon le backlog.
5. Présenter l'analyse et le plan de **cette seule tâche** avant d'implémenter ; attendre l'accord de l'utilisateur. « Continuer » vaut accord pour la tâche déjà proposée.
6. Si documentation et état réel divergent, privilégier code, résultats des tests effectivement exécutés et Git ; documenter l'écart.

## Ordre et conduite des tâches

Suivre l'ordre : EPIC 8 → 12 → 9 → 13 (authentification/rôles) → 10 → 11 → 13 (scénario C et ML) → 14 → 15. Expliquer tout changement d'ordre motivé par une dépendance avant de l'appliquer. Ne pas redévelopper une fonction présente et validée. Les modifications locales des imports et des alertes sont deux tâches et deux commits indépendants.

Pour chaque tâche : (A) exigence, existant, écart, fichiers, solution et critères ; accord utilisateur ; (B) implémentation minimale ; (C) tests nécessaires et corrections ; (D) tableau critère / test / attendu / obtenu / PASS, FAIL ou NON TESTÉ ; (E) proposition de commit et confirmation séparée. Ne pas déclarer PASS à partir du seul code ou d'un rapport ancien. Une tâche reste inachevée si un critère obligatoire n'est pas satisfait. Si un test navigateur doit être fait manuellement, donner URL, actions, données et résultat attendu.

Après chaque commit confirmé : bilan (ID, objectif, fichiers, tests, résultat, hash/message, exigence), avancement (EPIC, nombres et pourcentage calculé sur les tâches du suivi, états des modules), prochaine tâche détaillée (motif, existant, manque, solution, fichiers, étapes, tests, critères, message prévisionnel). Attendre l'accord sur cette prochaine tâche. Ne pas demander de choisir si l'ordre est déjà fixé.

## Commits et suivi

Un commit fonctionnel indépendant par tâche. Rédiger les messages de commit en langage naturel, sans préfixe de type ou de module. Pour les propositions existantes, garder uniquement le texte après les deux-points. Les messages déjà publiés restent consignés tels quels tant que l’historique Git reste inchangé. Avant chaque commit : `git status --short`, `git diff`, `git diff --check`, vérifier les fichiers propres à la tâche, proposer le message et attendre confirmation. Après confirmation : `git add` **uniquement** sur chemins explicites (jamais `git add .`), vérifier `git diff --cached`, committer, afficher hash/message et revérifier l'état du dépôt. Aucun push sans autorisation.

Le suivi distingue `TODO`, `IN_PROGRESS`, `TO_TEST`, `BLOCKED`, `VALIDATED`, `COMMITTED`. Ne mettre `COMMITTED` qu'après vérification du commit Git. Un commit ne peut pas contenir son propre hash : après le commit, inscrire son hash dans `docs/PROJECT_PROGRESS.md` sans réécrire/amender rétroactivement le commit ; intégrer cette mise à jour dans un **commit documentaire de suivi distinct, confirmé par l'utilisateur**, ou la laisser visiblement non commitée jusqu'à cette confirmation. Ne jamais attribuer un hash supposé.

## Protection de l'existant

Référence au 22 décembre 2026, non plafond fixe : 509 706 documents Elasticsearch (quatre index), six imports MongoDB, 43 alertes, six modèles locaux, neuf visualisations Lens et un dashboard Kibana. Préserver les données. Pour les tests avec écriture, utiliser des index et collections de test isolés et convenus avec l'utilisateur. Ne pas recréer d'index existant ni réindexer massivement sans accord.

Ne jamais exécuter sans accord : `git reset`, `git restore`, `git clean`, `git push`, `docker compose down -v`, `docker system prune`, suppression d'index ES, de collections MongoDB ou de modèles ML, ou redémarrage des services MLOps.

Préserver les modifications locales initiales dans `app/static/js/imports.js`, `app/templates/imports.html`, `app/static/js/alertes.js` et `app/templates/alertes.html`. Ne pas les écraser ni les inclure dans un autre commit. Vérifier leur état avant chaque intervention.

## Qualité et livraison

Respecter l'architecture existante, le design actuel et les composants réutilisables. Mettre à jour le contrat OpenAPI et la documentation avec les fonctions réellement livrées. Dimensionner Kafka KRaft pour 15 Gio de RAM et environ 33–34 Gio libres au constat initial ; mesurer la latence de bout en bout avant de prétendre atteindre moins d'une seconde. Conserver des preuves de tests reproductibles et distinguer observations actuelles, preuves historiques et non-testé.

Décision explicite de l'utilisateur : **ne pas imposer de limite de taille aux fichiers importés**. Cette exception prévaut sur l'exigence initiale de taille configurable ; conserver les contrôles de format et de structure, et documenter les contraintes pratiques mémoire/disque.
