# ELK Security Monitoring — matrice de conformité

Établie le 22 décembre 2026 d'après le cahier des charges transmis, le dépôt local et l'audit en lecture seule. `Observé` signifie réponse réelle de service/API ; `historique` signifie rapport de test antérieur non rejoué ; `code` ne suffit pas à déclarer la conformité. États : **validé** (critères vérifiés), **validé partiellement** (parcours testé mais critères incomplets), **présent à revérifier**, **partiel**, **absent**. Mettre à jour cette matrice avec les preuves et tests de chaque tâche ; ne pas transformer un constat historique en test actuel.

Abréviations : `C` = module obligatoire, `S` = scénario C, `I` = intermédiaire, `G/H` = modules avancés retenus, `X` = ajout choisi, `ML` = ML Python existant / distinction ML Elastic.

| Module | Exigence | Implémentation existante / fichiers concernés | Preuve de fonctionnement et tests | Conformité | Tâches restantes |
|---|---|---|---|---|---|
| C · Imports | CSV, JSON, TXT (JSONL en plus) | [routes d'import](../app/imports_routes.py), [pipelines](../config/logstash) | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Quatre confirmations, 57 lignes | Validé | E14.1 |
| C · Imports | Drag-and-drop | [Zone de dépôt](../app/templates/imports.html) et [JS](../app/static/js/imports.js), un seul fichier | [E12.2](preuves/E12.2_import.md) · Chrome, dépôt, clic, Entrée, Espace et rejet multiple | Validé | E14.1 |
| C · Imports | Taille configurable — **exception utilisateur : aucune limite applicative** | [ancien upload](../app/app.py) : plafond de 10 Mio retiré ; [nouvel import](../app/imports_routes.py) sans plafond global | Tests >10 Mio : ancien endpoint 400 (structure invalide), prévisualisation 200/`accepted=false`, aucun 413 ; contraintes mémoire/disque à mesurer | Dérogation demandée, non conforme à l'exigence professeur d'origine | E14.2 |
| C · Imports | Barre de progression | [Progression XHR](../app/static/js/imports.js) des deux transferts | [E12.2](preuves/E12.2_import.md) · Chrome, événement simulé 25 % et événements réels de transfert | Validé | E14.1 |
| C · Imports | Validation de structure | [Validation](../app/imports_routes.py) de tout le fichier | [E12.2](preuves/E12.2_import.md) · 11e ligne invalide, confirmation 422 sans publication | Validé | E14.1 |
| C · Imports | Aperçu de dix lignes | [Échantillon](../app/imports_routes.py) de dix lignes valides maximum | [E12.2](preuves/E12.2_import.md) · Quatre formats vérifiés, dix lignes dans Chrome pour TXT | Validé | E14.1 |
| C · Imports | Ingestion automatique Logstash | [CSV](../config/logstash/network.conf), [JSON](../config/logstash/auth-json.conf), [TXT](../config/logstash/auth-txt.conf) | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · CSV, JSON, JSONL et TXT indexés en environnement isolé | Validé | E14.1 |
| C · Imports | Suivi du résultat d'ingestion | [statut](../app/imports_routes.py) calcule `indexed` via `import_id.keyword` ; diagnostic des erreurs et retards | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Comptages exacts et erreur de date réelle affichée par l’API | Validé | E14.1 |
| C · Imports | Métadonnées MongoDB | file_imports, quatre index de recherche et _id | [EPIC 9](preuves/EPIC9_validation.md) · Six reçus vérifiés avant et après indexation | Validé | E14.1 |
| C · Elasticsearch | Templates et mappings | [templates](../config/elasticsearch) et [installation](../scripts/install_elasticsearch_templates.sh) ; mappings existants conservés | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Nouveaux index isolés, champs de traçabilité et répliques vérifiés | Validé | E14.1 |
| C · Logstash | Au moins deux pipelines distincts | [pipelines.yml](../config/logstash/pipelines.yml) définit réseau, auth JSON et auth TXT avec un worker chacun ; sincedb conservés | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Trois IDs et quatre fichiers importés | Validé | E14.1 |
| C · Kibana | Trois visualisations minimum | [export](../kibana/exports/E12_security_monitoring.ndjson) | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Cinq graphiques renseignés et six compteurs | Validé | E14.1 |
| C · Kibana | Dashboard exportable | [export NDJSON](../kibana/exports/E12_security_monitoring.ndjson) | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Réimport et réexport de 11 objets vérifiés sur Kibana isolé | Validé | E14.1 |
| C · Dashboard | Total des logs | [API globale](../app/dashboard_routes.py) et [cartes](../app/templates/dashboard.html), quatre index | [E12.1](preuves/E12.1_dashboard.md) · ES, API et Chrome concordants, 509 706 | Validé | E14.1 |
| C · Dashboard | Logs du jour | Jour UTC de `@timestamp`, bornes de minuit à minuit exclu | [E12.1](preuves/E12.1_dashboard.md) · 0 le 22 décembre 2026, passage d'année simulé | Validé | E14.1 |
| C · Dashboard | Erreurs | Niveau `ERROR` sans distinction de casse, toutes périodes | [E12.1](preuves/E12.1_dashboard.md) · 0 dans les sources, API et Chrome, seul niveau observé WARN | Validé | E14.1 |
| C · Dashboard | Fichiers importés | Historique MongoDB `file_imports` | [E12.1](preuves/E12.1_dashboard.md) · 6 dans MongoDB, API et Chrome | Validé | E14.1 |
| C · Recherche | Recherche textuelle | [API](../app/app.py) et [interface](../app/templates/search.html) | [E12.3](preuves/E12.3_recherche.md) · trois sources et filtres cumulés | Validé | E14.1 |
| C · Recherche | Filtres niveau, service, période | [Options](../app/search_routes.py), [formulaire](../app/templates/search.html), début inclus et fin exclue en UTC | [E12.3](preuves/E12.3_recherche.md) · niveaux absents en base, WARN calculé pour le test, service SSH et dates vérifiés | Validé | E14.1 |
| C · Recherche | Historique MongoDB | [API](../app/app.py) et [reprise des filtres](../app/static/js/search.js) | [E12.3](preuves/E12.3_recherche.md) · MongoDB isolé et Chrome, 229 entrées du projet conservées | Validé | E14.1 |
| C · Recherche | Pagination de 50 | 50 par défaut, fenêtre ES de 10 000 résultats signalée | [E12.3](preuves/E12.3_recherche.md) · deux pages de 50 par source et borne réseau vérifiée | Validé | E14.1 |
| C · Recherche | Tri, détails, export CSV | [API](../app/app.py) et [interface](../app/static/js/search.js) | [E12.3](preuves/E12.3_recherche.md) · ordre, détails et CSV sur les trois sources | Validé | E14.1 |
| C · UI | Interface responsive | [CSS recherche](../app/static/css/search.css), autres CSS | [E12.4 et E12.5](preuves/E12.4_E12.5_validation.md) · Cinq écrans Chrome, largeurs 390 et 1 440 px | Validé | E14.1 |
| C · Déploiement | Docker Compose et healthchecks | [compose](../compose.yaml) : sept services et sept healthchecks | Observé après application : sept `healthy`, données conservées | Présent, validé dans EPIC 8 | E14.1 |
| C · Déploiement | Variables d'environnement | [compose](../compose.yaml), [exemple](../.env.example) : ports, heaps, intervalle worker ; secrets absents dans le labo local | `docker compose config --quiet` PASS ; authentification et gestion des secrets reportées à E13.1 | Partiel | E13.1, E14.1 |
| S · Sécurité | Échecs de connexion par IP | [API KPI](../app/dashboard_routes.py), [dashboard](../app/templates/dashboard.html) | [E12.1](preuves/E12.1_dashboard.md) · 1 770 échecs, cinq IP affichées | Présent, classement à revérifier | E14.1 |
| S · Sécurité | Géolocalisation suspecte | Aucun enrichissement `geoip` dans [pipelines](../config/logstash) | Analyse code | Absent | E13.3 |
| S · Sécurité | Taux de réussite des authentifications | [API KPI](../app/dashboard_routes.py) fournit réussites/total, mais UI affiche taux d'échec | Observé : 4 829 réussites / 6 599 | Partiel | E13.3 |
| S · Sécurité | Alertes par sévérité | [alertes](../app/alertes_routes.py) sans niveau de sévérité persisté | Analyse code et échantillon Mongo | Absent | E10.1 |
| S · Sécurité | Temps de réponse aux incidents | Dates d'acquittement/résolution dans [référentiel](../scripts/detection/alert_repository.py) ; pas de MTTR | Analyse code | Partiel | E10.3, E13.5 |
| S · Sécurité | Blocage après cinq échecs en test | [R01](../scripts/detection/kan59_rules.py) détecte, mais ne bloque pas | Analyse code ; pas de test de blocage | Partiel | E13.4 |
| S · Sécurité | Alertes pays non autorisés | Aucune règle pays dans [détection](../scripts/detection) | Analyse code | Absent | E13.3 |
| S · Sécurité | Rapport mensuel de conformité | [rapports existants](../reports) = rapports projet, non rapport mensuel automatisé | Analyse inventaire | Absent | E13.5 |
| I · Sécurité | Authentification | [Flask](../app/app.py) sans login/session applicative | Analyse routes | Absent | E13.1 |
| I · Sécurité | Gestion des rôles | [Flask](../app/app.py) sans contrôle d'autorisation | Analyse routes | Absent | E13.2 |
| I · Cache | Redis | [dashboard](../app/dashboard_routes.py) utilise `get`/`setex` | Code et conteneur Redis actif ; bénéfice/performance non mesuré actuellement | Présent à revérifier | E14.1 |
| I · API | API REST et Swagger | [API](../app/app.py), [OpenAPI](api/openapi.yaml), route Swagger | Observé : santé/dashboard/imports/alertes GET ; couverture du contrat à compléter | Partiel | E15.1 |
| G · Alerting | Règles configurables, seuils et regex | [R01/R02](../scripts/detection/kan59_rules.py) codées en dur | Historique [KAN-59](preuves/KAN-59_validation.md) ; configuration absente | Partiel | E10.1 |
| G · Alerting | Détection anomalies et test des règles | [hybride](../scripts/detection/hybrid_detector.py) ; pas d'outil de simulation paramétrable | Observé : 43 alertes persistées ; test paramétrable absent | Partiel | E10.1 |
| G · Alerting | Cooldown et silence | Déduplication par ID dans [référentiel](../scripts/detection/alert_repository.py), pas de silence/cooldown | Observé : 0 nouveau / 43 existants sur un cycle ; autres fonctions absentes | Partiel | E10.3 |
| G · Alerting | Notifications email et webhook | Aucun émetteur dans [application](../app) ou [worker](../scripts/detection) | Analyse code | Absent | E10.3 |
| G · Alerting | Acquittement, résolution, commentaires | [routes alertes](../app/alertes_routes.py) | Historique [KAN-61](preuves/KAN-61_integration_alertes.md) ; API GET lue actuellement | Présent à revérifier | E14.1 |
| G · Alerting | Escalade, statistiques et MTTR | [routes alertes](../app/alertes_routes.py) partielles ; pas d'escalade/MTTR | Analyse code | Partiel | E10.3 |
| H · Temps réel | Kafka KRaft, producteur, topics | Aucun service Kafka dans [compose](../compose.yaml) | Analyse architecture | Absent | E11.1, E11.2 |
| H · Temps réel | Consommation Logstash, indexation ES | [pipelines](../config/logstash) uniquement fichiers | Analyse code | Absent | E11.2 |
| H · Temps réel | Logs en direct, WebSocket sans polling | [frontend](../app/static/js) sans WebSocket | Analyse code | Absent | E10.3, E11.3 |
| H · Temps réel | Notifications, débit et latence <1 s | Redis cache uniquement ; worker périodique 120 s | Observation du cycle et analyse code ; latence non mesurée | Absent | E10.3, E11.3, E14.2 |
| ML · Python | Détection, scores, visualisation, évaluation, alertes | [inférence](../scripts/detection/ml_inference.py), [hybride](../scripts/detection/hybrid_detector.py), [alertes](../app/alertes_routes.py), [rapports](../reports/ml) | Observé : modèle V2 chargé, 43 alertes ; évaluation historique synthétique | Partiel | E13.6, E14.1 |
| ML · Elastic | ML natif Elasticsearch | Aucun job ML natif dans [configuration](../config/elasticsearch) | Analyse inventaire | Absent — hors périmètre retenu ; à déclarer explicitement | E13.7 |
| X · MongoDB | Recherche métadonnées sur sept dimensions | [API des imports](../app/imports_routes.py) et [formulaire](../app/templates/imports.html) | [EPIC 9](preuves/EPIC9_validation.md) · Sept filtres cumulables et pagination stable sur 110 reçus | Validé | E14.1 |
| X · MongoDB | Lien vers logs de l'import | [Interface](../app/static/js/imports.js), recherche et export filtrés par import_id | [EPIC 9](preuves/EPIC9_validation.md) · Chrome, historique MongoDB et CSV des quatre fichiers | Validé | E14.1 |
| X · Notifications | Cloche, non lus, sévérité, date, détail, lu, Mongo | [navigation](../app/templates/base.html) sans cloche ; pas de collection notifications | Analyse code et Mongo | Absent | E10.2 |
| X · Notifications | Pub/Sub + WebSocket + anti-doublon | [cache Redis](../app/dashboard_routes.py), [alerte à ID stable](../scripts/detection/alert_builder.py) | Aucun Pub/Sub/WebSocket ; anti-doublon alertes observé, notifications non testées | Partiel | E10.2, E10.3 |

## Écarts transversaux à suivre

- Les trois templates métier sont enregistrés, dont `security-events*`. Les index existants ont des champs `text` avec `.keyword` ; installer un nouveau template n'est **pas** une migration des mappings existants. Voir E8.3 et E8.4.
- Le worker charge One-Class SVM V2 dans le prototype, alors que [la décision archivée](../reports/ml/v2_final_decision.json) indique `deployment_approved: false` pour la production. [La clarification](ML_DEPLOYMENT_DECISION.md) interdit d'assimiler ces deux statuts ; la qualification du choix ML reste en E13.6.
- Les quatre fichiers locaux modifiés doivent être évalués séparément : imports E8.1, alertes E8.2. Aucun des deux lots ne doit être écrasé par le présent suivi.
- Toute conformité future doit citer le test réellement exécuté, sa date, son environnement et son résultat. Les états initiaux sont des références variables, pas des quotas fixes.
