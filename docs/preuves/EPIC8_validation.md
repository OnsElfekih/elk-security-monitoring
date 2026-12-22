# EPIC 8 — validation technique du 22 décembre 2026

État au moment de ce rapport : huit tâches EPIC 8 validées techniquement. L'utilisateur a demandé **un seul commit combiné** pour cette phase, exception explicite à la règle habituelle des commits indépendants ; aucun `git push` effectué. Tests sur les sept conteneurs locaux Ubuntu. Aucun import confirmé pendant cette campagne.

| Tâche | Critère | Test exécuté | Attendu | Obtenu | Statut |
|---|---|---|---|---|---|
| E8.1 | Sélection multi-fichiers | Navigateur : clic sur zone, dialogue natif, CSV+TXT | Deux fichiers sélectionnés | `reseau_010.csv` et `auth_txt_012.txt`, `multiple=true` | PASS |
| E8.1 | Prévisualisation sans import | Clic « Prévisualiser et valider » | 10+12 lignes valides, confirmation seulement proposée | 22 valides, 0 rejeté, aucun clic de confirmation | PASS |
| E8.1 | Rejet extension | Entrée `blocked.exe` simulée dans l'input navigateur | Sélection effacée, confirmation désactivée | 0 fichier, message d'erreur, bouton désactivé | PASS |
| E8.1 | Clavier | Focus sur zone puis touche Entrée, dialogue et fichier JSON | Dialogue multi-fichiers accessible | `auth_json_015.json` sélectionné, `multiple=true` | PASS |
| E8.2 | Liste et détail | Chargement `/alertes`, clic première alerte | 43 alertes, détail lisible | `43 / 43`, détail de `192.0.2.251` affiché | PASS |
| E8.2 | État ML | Ouverture onglet Machine Learning | Modèle V2 visible | `Entraîné`, `v2` | PASS |
| E8.2 | Erreur API | Réponse 503 simulée côté navigateur sur `/api/alerts`, clic Actualiser | État indisponible sans exception JS | Message `MongoDB indisponible`, compteur `Non disponible` | PASS |
| E8.2 | ID retirés | Recherche dans JS/HTML locaux | Aucun accès aux ID supprimés | Aucun accès restant à `alerts-component-state` ou `ml-component-state` | PASS |
| E8.3 | Validité du script/templates | `bash -n`, `jq -e`, `docker compose config --quiet` | Codes retour 0 | Codes retour 0 | PASS |
| E8.3 | Installation | `bash scripts/install_elasticsearch_templates.sh` | Trois templates acquittés | Trois `acknowledged: true` | PASS |
| E8.4 | Priorités/répliques | API `_simulate_index` pour réseau, auth JSON et événements futurs | `number_of_replicas=0` et mappings événements | Trois simulations à zéro réplique ; événements : `source_ip: ip`, identifiants/statut `keyword` | PASS |
| E8.4 | Données existantes | `_cat/indices/security-*` avant/après installation | Comptes et répliques inchangés | 1, 3 550, 503 106, 3 049 documents ; toutes répliques à 0 | PASS |
| E8.5 | Pipelines séparés | API Logstash `_node/pipelines` avant/après montage de `pipelines.yml` et recréation du seul Logstash | Trois IDs actifs, sans `main` | Avant : `main` seul ; après : `network`, `auth-json`, `auth-txt` ; un worker chacun | PASS |
| E8.5 | Aucun doublon après relance | `_cat/indices/security-*` et `lsdata` conservé | Comptes inchangés | 509 706 documents, répartis 503 106 / 3 049 / 3 550 / 1 | PASS |
| E8.6 | Santé après application | `docker compose up -d --no-build`, puis `docker compose ps --format json` | Sept services `healthy` | Sept services `running` et `healthy` | PASS |
| E8.6 | Absence de plafond applicatif | Fichiers JSON invalides de 10 485 765 octets vers ancien `/api/upload` et nouvel `/api/imports/preview` | Pas de rejet 413 lié à une limite de 10 Mio ; validation structurelle conservée | HTTP 400 pour ancien endpoint ; HTTP 200 et `accepted=false` pour prévisualisation ; aucun import confirmé | PASS |
| E8.6 | Configuration Compose | `docker compose config --quiet` et substitution `ES_HEAP=768m LS_HEAP=384m DETECTION_INTERVAL=180 docker compose config --format json` | Compose valide, paramètres effectivement substitués | Code retour 0, heaps `768m`/`384m`, intervalle `180` | PASS |
| E8.7 | Décision ML V2 | Comparaison `ml_inference.py`, API `/api/ml/status`, `v2_final_decision.json` et documentation | Usage prototype distinct de l'absence d'approbation production | One-Class SVM V2 actif ; `deployment_approved: false` archivé ; décision clarifiée sans changer le modèle | PASS |
| E8.8 | Santé de la pile | `docker compose ps`, ES `_cluster/health`, Kibana `/api/status`, Flask `/health`, Redis `PING`, Logstash API | Sept conteneurs sains et APIs disponibles | Sept `healthy`, ES `green`, Kibana `available`, Flask `ok`, Redis `PONG`, trois pipelines actifs | PASS |
| E8.8 | Conservation MongoDB | `mongosh` sur `file_imports`, `alerts`, `search_history`, `detection_state` | Référence conservée | 6 imports, 43 alertes, 229 recherches, 1 état worker | PASS |
| E8.8 | Worker ML et déduplication | GET `/api/ml/status` | Worker actif, modèle V2 et pas de nouvel enregistrement lors du dernier cycle | `worker_status=success`, `model_version=v2`, `existing=43`, `inserted=0` ; ne prouve pas un déploiement production | PASS |

Limites : `node --check` n'a pas été exécuté (Node absent du terminal). Le JavaScript a été chargé et exercé dans le navigateur ; l'outil Problems ne signale pas d'erreur sur les fichiers modifiés. Le test >10 Mio n'établit pas que des fichiers arbitrairement grands pourront être traités : mémoire, disque et proxy restent des contraintes pratiques. Les templates testés par simulation n'ont pas créé de nouveaux index. La panne isolée d'un pipeline, le contrôle visuel multi-navigateur et la charge restent prévus dans EPIC 12/14.
