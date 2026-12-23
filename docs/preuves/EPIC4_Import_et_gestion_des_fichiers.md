# EPIC 4 — Import et gestion des fichiers

## Statut Jira

Terminé.

## Objectifs

- Permettre l'import des fichiers de logs.
- Vérifier leur structure.
- Prévisualiser les données.
- Transmettre les fichiers valides à Logstash.
- Conserver les métadonnées dans MongoDB.

## Formats pris en charge

- CSV
- JSON
- JSONL
- TXT

## Réalisations

- Interface de sélection des fichiers.
- Validation des extensions.
- Validation de la structure.
- Prévisualisation des événements.
- Confirmation de l'import.
- Transmission vers les pipelines Logstash.
- Suivi du nombre de documents indexés.
- Historique des imports.
- Consultation des événements associés à un import.
- Gestion de la suppression des imports.

## Endpoints

- POST /api/imports/preview
- POST /api/imports/confirm
- GET /api/imports

## Stockage MongoDB

Collection : file_imports.

Métadonnées principales :

- Identifiant de l'import.
- Nom du fichier.
- Format.
- Date d'importation.
- Nombre de lignes.
- Nombre de documents indexés.
- Statut de l'import.

## Traçabilité

Le champ import_id permet de relier les métadonnées
MongoDB aux événements indexés dans Elasticsearch.

## État observé lors de l'audit

- 6 imports enregistrés dans MongoDB.
- Historique accessible.
- Métadonnées disponibles.
- Consultation des événements associés disponible.

## Fichiers de référence

- app/imports_routes.py
- app/imports_delete_routes.py
- app/templates/imports.html
- app/static/js/imports.js
- tests/datasets_imports/

## Évolutions ultérieures

- EPIC 8 : stabilisation du sélecteur.
- E12.2 : progression, glisser-déposer et aperçu de 10 lignes.
- E12.4 : validation de bout en bout de l'ingestion.
- EPIC 9 : recherche avancée des métadonnées MongoDB.

## Conclusion

EPIC terminé sur Jira.
Le module d'import et son historique sont disponibles.

Les validations complémentaires sont documentées
dans les EPICs suivants.
