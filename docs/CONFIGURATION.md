# Configuration locale — EPIC 8

Créer `.env` à partir de `.env.example`. Les ports `APP_PORT`, `ES_PORT` et `KIBANA_PORT`, les heaps `ES_HEAP` et `LS_HEAP`, et `DETECTION_INTERVAL` (secondes) sont paramétrables. Vérifier le rendu avec `docker compose config --quiet`. Les valeurs de heap et d'intervalle ont été testées par substitution `ES_HEAP=768m LS_HEAP=384m DETECTION_INTERVAL=180 docker compose config --format json`, sans appliquer ces valeurs aux services.

Sept healthchecks sont définis dans `compose.yaml` : santé HTTP Elasticsearch, état API Kibana, présence des trois pipelines Logstash dans l'API, ping MongoDB, ping Redis, `/health` Flask et dernière détection réussie du worker. Le healthcheck du worker est un indicateur de fraîcheur de la détection (moins de 600 s ou quatre intervalles configurés) ; il dépend de MongoDB et peut rester en démarrage jusqu'au premier cycle. Les healthchecks ne redémarrent pas automatiquement un service défaillant.

Ce laboratoire désactive la sécurité Elastic et n'active pas encore l'authentification Flask/MongoDB/Redis. Les ports publiés sont liés à `127.0.0.1` ; ne pas exposer l'application hors de la machine avant l'EPIC 13. Les secrets seront définis et documentés dans cette étape, sans les inscrire dans Git.

**Exception utilisateur :** aucun plafond applicatif de taille n'est imposé aux uploads, y compris `/api/upload` et `/api/imports/preview`. Cela déroge à l'exigence professorale initiale de taille configurable. La mémoire, le disque et un éventuel proxy restent des contraintes réelles. Le chemin d'upload historique charge certains formats entièrement en mémoire ; privilégier la prévisualisation en flux pour les gros fichiers et mesurer les ressources (EPIC 14). La validation du format et de la structure demeure active.
