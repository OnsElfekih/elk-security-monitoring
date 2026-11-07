
# Schéma commun des événements — ELK Security Monitoring

## Objectif

Définir une structure commune pour les événements réseau
et les événements d'authentification.

## Champs communs

| Champ | Type Elasticsearch | Description |
|---|---|---|
| event_id | keyword | Identifiant unique de l'événement |
| event_type | keyword | network ou authentication |
| event_category | keyword | network_traffic ou login |
| source_dataset | keyword | Provenance des données |
| is_duplicate | boolean | Indicateur de répétition exacte |
| @timestamp | date | Date réelle de l'événement si disponible |
| ingested_at | date | Date d'ingestion |

## Source A — Réseau

Dataset : CSE-CIC-IDS2018

Fichier : SSH-Bruteforce.csv

event_type : network

event_category : network_traffic

source_dataset : cicids2018_ssh_bruteforce

Les 79 colonnes originales seront conservées
dans le fichier source.

Les champs absents ne seront pas inventés.

## Source B — Authentification

Source : Générateur Python

event_type : authentication

event_category : login

source_dataset : simulated_auth

Champs spécifiques prévus :
- timestamp
- source_ip
- username
- action
- status

Les événements serviront à tester les scénarios
brute force et password spraying.

## Règles de conception

1. Conserver les données originales.
2. Identifier la provenance de chaque événement.
3. Ne pas inventer les champs absents.
4. Supprimer les doublons exacts après vérification des 79 colonnes.
5. Séparer les champs réseau et authentification.
6. Distinguer l'heure de l'événement et l'heure d'ingestion.
7. Préparer des données compatibles avec Elasticsearch.

## Dictionnaire des champs réseau

Les noms ci-dessous correspondent aux colonnes du CSV source.
Le script de préparation utilisera des noms normalisés.

| Champ source | Champ normalisé | Type Elasticsearch |
|---|---|---|
| Dst Port | destination_port | integer |
| Protocol | network_protocol | integer |
| Flow Duration | flow_duration | long |
| Tot Fwd Pkts | total_forward_packets | long |
| Tot Bwd Pkts | total_backward_packets | long |
| TotLen Fwd Pkts | total_forward_bytes | long |
| TotLen Bwd Pkts | total_backward_bytes | long |
| Flow Byts/s | flow_bytes_per_second | double |
| Flow Pkts/s | flow_packets_per_second | double |
| SYN Flag Cnt | syn_flag_count | integer |
| RST Flag Cnt | rst_flag_count | integer |
| Label | attack_label | keyword |

### Contraintes réseau

- Les nombres de paquets et d'octets doivent être positifs ou nuls.
- Le port de destination doit être compris entre 0 et 65535.
- Les valeurs numériques doivent être convertibles vers leur type.
- Les valeurs NaN et Infinity doivent être contrôlées.
- Les labels attendus sont Benign et SSH-Bruteforce.
- Les doublons exacts sont supprimés après vérification.
- Les 79 colonnes originales seront conservées dans le fichier brut.
- Les colonnes normalisées constituent une sélection pour l'ingestion.

## Dictionnaire des champs d'authentification

| Champ | Type Elasticsearch | Contrainte |
|---|---|---|
| timestamp | date | Date ISO 8601 valide |
| source_ip | ip | Adresse IPv4 ou IPv6 valide |
| username | keyword | Chaîne non vide |
| action | keyword | login |
| status | keyword | success ou failure |
| event_type | keyword | authentication |
| event_category | keyword | login |
| source_dataset | keyword | simulated_auth |
| scenario | keyword | normal, brute_force ou password_spraying |

### Contraintes d'authentification

- Chaque événement doit avoir un horodatage.
- Chaque événement doit contenir une adresse IP valide.
- Chaque événement doit identifier un utilisateur.
- Le résultat doit être success ou failure.
- Le scénario indique la catégorie utilisée lors de la simulation.
- Les événements simulés doivent conserver leur provenance.

## Règles communes de validation

1. Vérifier les champs obligatoires selon le type d'événement.
2. Vérifier les types de données.
3. Rejeter les enregistrements dont les champs obligatoires sont invalides.
4. Conserver les motifs de rejet pour la traçabilité.
5. Distinguer les événements réseau des authentifications.
6. Ne pas créer d'adresse IP ou d'horodatage fictif pour les flux réseau.
7. Attribuer un event_id distinct à chaque occurrence conservée.
8. Enregistrer ingested_at lors de l'ingestion.
9. Utiliser @timestamp uniquement lorsque l'heure de l'événement est connue.
10. Ne pas utiliser le champ scenario comme variable d'entrée du modèle ML.

## Organisation dans Elasticsearch

Les événements seront distingués par event_type
et source_dataset.

Les champs communs auront des types cohérents.
Les champs spécifiques seront présents uniquement
pour les événements concernés.

Le mapping Elasticsearch sera configuré
lors de la mise en place des pipelines Logstash.

## Décision concernant les doublons

Après analyse du fichier SSH-Bruteforce.csv, nous avons
identifié 125 115 occurrences répétées à l'identique
sur les 79 colonnes originales, soit 19,99 % des lignes.

Après validation de la suppression des doublons :

- Observations initiales : 625 919
- Doublons exacts supprimés : 125 115
- Observations conservées : 500 804
- Colonnes originales comparées : 79

Le fichier original reste conservé sans modification.

Le fichier dédupliqué est :
data/processed/network/ssh_bruteforce_unique_79.csv

Le fichier final normalisé est :
data/processed/network/ssh_bruteforce_final.csv

Le fichier final contient 17 colonnes :
12 champs issus du dataset et 5 champs de traçabilité.

Chaque observation conservée possède un event_id unique.
Le champ is_duplicate vaut false après déduplication.

### Résultats du nettoyage final

- Benign : 406 756 observations
- SSH-Bruteforce : 94 048 observations
- Conversions numériques : 48 499
- Débits de paquets invalides : 2 411
- Débits d'octets invalides : 902

Les débits invalides sont remplacés par des valeurs
manquantes, sans supprimer les observations concernées.

### Limite de la déduplication

Les doublons sont définis par l'égalité des 79 attributs.
L'absence d'horodatage et d'adresse IP source ne permet
pas de confirmer qu'ils représentent le même événement
réseau réel.

La suppression constitue donc un choix de préparation
des données pour cette version du projet.
