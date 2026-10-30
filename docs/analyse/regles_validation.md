# Règles de validation des logs

## Projet ELK Security Monitoring

### 1. Objectif

Vérifier la structure et la cohérence des événements
avant leur ingestion dans Elasticsearch.

Chaque événement doit respecter le dictionnaire des données.

### 2. Règles de validation

| ID | Champ | Règle |
|---|---|---|
| R01 | event_id | Doit être renseigné et unique |
| R02 | timestamp | Doit respecter le format ISO 8601 |
| R03 | event_type | Doit être égal à authentication |
| R04 | user_id | Doit être renseigné |
| R05 | source_ip | Doit contenir une adresse IPv4 ou IPv6 valide |
| R06 | service | Doit être renseigné |
| R07 | action | Doit être égal à login |
| R08 | outcome | Doit être success ou failure |
| R09 | level | Doit être INFO, WARN ou ERROR |
| R10 | message | Doit être renseigné |
| R11 | failure_reason | Si renseigné, doit respecter les valeurs autorisées |
| R12 | import_id | Si renseigné, doit identifier un lot d'importation |

### 3. Cohérence des événements

Pour une connexion réussie :
- outcome = success
- level = INFO
- failure_reason absent

Pour une connexion échouée :
- outcome = failure
- level = WARN ou ERROR
- failure_reason renseigné

Valeurs autorisées pour failure_reason :
- invalid_password
- unknown_user
- account_locked

### 4. Gestion des événements invalides

Lorsqu'un événement ne respecte pas les règles :

1. Identifier le champ incorrect.
2. Enregistrer le motif du rejet.
3. Exclure l'événement du flux d'ingestion valide.
4. Conserver une trace du rejet pour analyse.

### 5. Résultat attendu

Chaque événement sera classé dans l'une des catégories :

- Valide : accepté pour l'ingestion.
- Invalide : rejeté avec un motif.

Ces règles seront implémentées dans le pipeline
de validation Python lors du développement.
