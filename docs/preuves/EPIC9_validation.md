# EPIC 9 — Recherche des imports

Validation du 22 décembre 2026 sur Docker, MongoDB, Elasticsearch, Flask et Chrome sans interface. E9.1 et E9.2 sont regroupées à la demande de l’utilisateur. Le projet temporaire `elk-e9-test` réutilise la configuration E12 sans les données de la pile principale.

| Critère | Test | Attendu | Obtenu | État |
|---|---|---|---|---|
| Sept filtres cumulés | CSV, JSON, JSONL et TXT après ingestion réelle | Un reçu exact par recherche combinée | Quatre reçus retrouvés, recherche littérale sans casse | PASS |
| Compteurs actuels | 105 reçus simulant des valeurs Mongo périmées, aucun document associé | 105 en cours avec zéro indexé | 105, en plus des 4 indexés et d’une erreur réelle de date | PASS |
| Pagination | Deux pages de reçus de même date et seconde lecture | Ordre stable sans doublon | 100 puis 5, tri décroissant par date et _id | PASS |
| Validation | Bornes inversées, date sans fuseau, paramètres invalides | 400 | 10 refus | PASS |
| Elasticsearch indisponible | Exception simulée | Inconnu distinct de zéro | 110 inconnus, 503 pour une recherche numérique incomplète | PASS |
| Interface | Chrome, changement de page, reset, erreur, liste vide | Filtres fonctionnels et sélection limitée à la page | E9_PASS, sélection effacée au changement de page | PASS |
| Accessibilité | Libellés, annonce du résultat, focus de l’aperçu | Présents | Vérifiés dans Chrome | PASS |
| Liens, historique et CSV | Filtre import_id sur les quatre imports | Uniquement les documents associés | 10, 15, 20 et 12 documents, identifiant relu dans l’historique et CSV vérifiés. Aperçu et lien TXT affichent 12 logs dans Chrome | PASS |
| Préservation | Comparaison Mongo avant et après les quatre index et contrôle des détails | Reçus inchangés, compteurs concordants | Six reçus identiques, 6 538 lignes indexées | PASS |
| Non-régression | Tests Flask et navigateur d’import unique | Aucun échec | 8 tests réussis, IMPORT_PASS, sept services sains | PASS |

## Reproduction

Depuis la racine, avec des ports libres et une pile de test neuve, utiliser les commandes suivantes. Le test de date invalide doit suivre les quatre confirmations valides. Les scripts de contrôle nécessitent Python, requests et Chrome.

```bash
e9_compose() { docker compose -p elk-e9-test -f tests/compose.e12.yaml "$@"; }
e9_compose up -d --build app mongo redis elasticsearch logstash
python3 tests/check_e12_ingestion.py
python3 tests/check_e12_logstash_error.py
e9_compose exec -T app flask --app app imports ensure-indexes
e9_compose exec -T app python - < tests/check_e9.py
python3 tests/check_e9_browser.py
e9_compose down
docker volume rm elk-e9-test_inbox
```

Les tests n’exécutent aucune suppression d’import dans l’interface. Ils ne constituent pas un audit complet d’accessibilité. Les filtres dynamiques parcourent les reçus candidats par groupes de 100 pour calculer un total exact. La charge à grande échelle reste à mesurer en E14.2.
