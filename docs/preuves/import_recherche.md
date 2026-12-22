# Import unique et recherche plein texte

Contrôles du 22 décembre 2026 sur Flask dans Docker, Elasticsearch local et Chrome sans interface. Cette demande remplace la sélection multiple validée en E8.1. Elle ne clôture pas E12.3. Les clients envoient un seul fichier sous la clé `files` aux routes de prévisualisation et de confirmation. La réponse conserve un tableau à un élément.

| Critère | Test | Attendu | Obtenu | État |
|---|---|---|---|---|
| Sélection unique | Chrome sur /imports, clic, Entrée et Espace simulés | Un fichier, trois activations du sélecteur | Attribut multiple absent, trois activations | PASS |
| Remplacement | TXT de 12 lignes, remplacement puis annulation et extension .exe | Confirmation bloquée dès le changement | 12 lignes valides puis aucun aperçu réutilisable | PASS |
| API | Deux fichiers sur preview, confirm et upload | 400 sans publication | Trois refus HTTP 400 | PASS |
| Structure | Confirmation invalide dans un dossier temporaire | 422, sans appel MongoDB | TXT et JSON refusés, dossier vide | PASS |
| Termes et phrase | TXT, authentication et "Failed password" puis ordre inversé | Tous les échecs TXT, puis zéro | 941 puis 0 | PASS |
| Préfixe et faute | authenticaton fail | Échecs TXT retrouvés | 941 | PASS |
| Sources | ssh success en JSON, network_flow benign sur réseau, terme absent en JSON | Deux recherches positives puis zéro | 2 219, 1 850 et 0 | PASS |
| IP et CSV | Phrase et IP source 203.0.113.5, comparaison au filtre IP | Même total et IP exacte | 6 résultats et 6 lignes CSV | PASS |

Pour reproduire avec la pile active et Flask reconstruit, exécuter depuis la racine du projet.

```bash
docker compose exec -T -e TEST_LIVE_SEARCH=1 app python - -v < tests/test_import_search.py
python3 tests/check_import_browser.py
```

Les tests utilisent un historique de recherche simulé et ne publient aucun fichier. Les volumes varient avec les données. Les expressions entre guillemets sont comparées selon l'analyse textuelle Elasticsearch, avec ordre des mots dans un même champ. Les mots non cités peuvent se trouver dans des champs différents.
