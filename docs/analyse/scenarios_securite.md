# Analyse des scénarios de sécurité

## Projet ELK Security Monitoring

### Objectif

Définir les événements d'authentification que notre application
devra générer, collecter et analyser.

Les événements seront produits avec Python, transmis à Logstash,
indexés dans Elasticsearch et consultés dans Kibana.

## S01 — Connexion réussie

Description :
Un utilisateur se connecte avec des identifiants valides.

Données :
- event_type : authentication
- action : login
- outcome : success
- level : INFO

Résultat attendu :
L'événement est enregistré dans Elasticsearch.

## S02 — Mot de passe incorrect

Description :
Un utilisateur tente de se connecter avec un mot de passe incorrect.

Données :
- event_type : authentication
- action : login
- outcome : failure
- level : WARN

Résultat attendu :
La tentative échouée est enregistrée.

## S03 — Utilisateur inexistant

Description :
Une tentative de connexion concerne un utilisateur inexistant.

Données :
- event_type : authentication
- action : login
- outcome : failure
- level : WARN

Résultat attendu :
L'échec est enregistré avec son motif.

## S04 — Compte verrouillé

Description :
Un utilisateur tente de se connecter à un compte verrouillé.

Données :
- event_type : authentication
- action : login
- outcome : failure
- level : WARN

Résultat attendu :
Le refus de connexion est enregistré.

## S05 — Détection de force brute

Description :
Une adresse IP effectue plusieurs tentatives de connexion échouées.

Condition :
Au moins 5 échecs depuis la même adresse IP en 5 minutes.

Résultat attendu :
Le Worker génère une alerte de type brute_force.

## S06 — Détection de password spraying

Description :
Une adresse IP tente de se connecter à plusieurs comptes.

Condition :
Au moins 5 comptes distincts présentent un échec
depuis la même adresse IP en 10 minutes.

Résultat attendu :
Le Worker génère une alerte de type password_spraying.

## Exploitation des scénarios

Ces scénarios serviront à :

1. Générer des logs simulés avec Python.
2. Tester le pipeline Logstash.
3. Indexer les événements dans Elasticsearch.
4. Construire les tableaux de bord Kibana.
5. Développer les règles de détection.
6. Préparer les données pour Isolation Forest.

Les scénarios S05 et S06 seront détectés par analyse
de plusieurs événements sur une période définie.
