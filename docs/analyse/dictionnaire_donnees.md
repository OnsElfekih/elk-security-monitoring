# Dictionnaire des données

## Projet ELK Security Monitoring

### 1. Objectif

Définir la structure commune des événements de sécurité
générés par Python et indexés dans Elasticsearch.

Les événements seront stockés au format JSONL.
Chaque ligne contiendra un événement JSON.

### 2. Structure des événements

| Champ | Type Elasticsearch | Obligatoire | Description |
|---|---|---|---|
| event_id | keyword | Oui | Identifiant unique de l'événement |
| timestamp | date | Oui | Date et heure de l'événement |
| event_type | keyword | Oui | Type d'événement |
| user_id | keyword | Oui | Identifiant de l'utilisateur |
| source_ip | ip | Oui | Adresse IP source |
| service | keyword | Oui | Application concernée |
| action | keyword | Oui | Action effectuée |
| outcome | keyword | Oui | Résultat de l'action |
| level | keyword | Oui | Niveau de journalisation |
| message | text | Oui | Description de l'événement |
| failure_reason | keyword | Non | Motif de l'échec |
| import_id | keyword | Non | Identifiant du lot importé |

### 3. Valeurs autorisées

event_type :
- authentication

action :
- login

outcome :
- success
- failure

level :
- INFO
- WARN
- ERROR

failure_reason :
- invalid_password
- unknown_user
- account_locked

### 4. Exemple d'événement JSON

{
  "event_id": "evt_0001",
  "timestamp": "2026-10-30T14:30:00Z",
  "event_type": "authentication",
  "user_id": "user_01",
  "source_ip": "192.0.2.10",
  "service": "web_app",
  "action": "login",
  "outcome": "failure",
  "level": "WARN",
  "message": "Invalid password",
  "failure_reason": "invalid_password"
}

### 5. Exploitation des données

Elasticsearch :
- Stockage des événements.
- Recherche par utilisateur, IP et période.
- Agrégation des tentatives de connexion.

Kibana :
- Visualisation des événements.
- Création de tableaux de bord.

Worker :
- Détection de force brute.
- Détection de password spraying.
- Préparation des données pour Isolation Forest.

MongoDB :
- Historique des imports.
- Gestion des alertes.
