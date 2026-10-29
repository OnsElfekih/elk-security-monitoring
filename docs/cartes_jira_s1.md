# Cartes Jira proposées
Les références ci-dessous ne sont pas des clés Jira réelles.

## A01 Analyser les besoins du projet
Type: Task | Priorité: Haute | Échéance: 26/10/2026 | Estimation: 1 h 30
Étiquettes: s1 analyse
Dépendances: Aucune
Objectif: Identifier les acteurs, les problèmes et les fonctions attendues.
Travail: Rédiger le contexte, les objectifs, le périmètre et les besoins fonctionnels.
Acceptation: La fiche nomme les acteurs et les fonctions. Chaque besoin possède un critère vérifiable.
Preuve: Fiche de besoins versionnée et jointe à la carte.

## A02 Définir le dictionnaire des logs
Type: Task | Priorité: Haute | Échéance: 26/10/2026 | Estimation: 1 h
Étiquettes: s1 analyse donnees
Dépendances: A01
Objectif: Fixer le contrat des événements.
Travail: Définir champs, types, valeurs autorisées et règles de présence. Ajouter un exemple valide et un invalide.
Acceptation: Les trois catégories de logs sont couvertes. Les formats de date et d’IP sont définis.
Preuve: Dictionnaire et deux exemples dans le dépôt.

## A03 Décrire les cas d’utilisation
Type: Task | Priorité: Haute | Échéance: 27/10/2026 | Estimation: 1 h
Étiquettes: s1 analyse
Dépendances: A01
Objectif: Décrire comment la plateforme répond aux besoins.
Travail: Produire le diagramme et les scénarios UC01 à UC07.
Acceptation: Les acteurs, préconditions, étapes et résultats sont présents. Les alternatives import et recherche sont prévues.
Preuve: Diagramme et scénarios dans docs/.

## D01 Définir l’architecture de la plateforme
Type: Task | Priorité: Haute | Échéance: 27/10/2026 | Estimation: 1 h
Étiquettes: s1 conception architecture
Dépendances: A02
Objectif: Préciser la circulation des données.
Travail: Relier Flask, Logstash, Elasticsearch, Kibana, MongoDB, Redis et le worker. Définir les ports et stockages.
Acceptation: Le schéma montre qui lit et écrit dans chaque stockage. Les ports locaux sont distingués des adresses Docker.
Preuve: Schéma et tableau des services.

## D02 Concevoir les quatre écrans dans Figma
Type: Task | Priorité: Haute | Échéance: 28/10/2026 | Estimation: 2 h 30
Étiquettes: s1 conception figma
Dépendances: A03
Objectif: Préparer les interfaces avant développement.
Travail: Importer les SVG, créer les composants et relier les frames. Prévoir les états vide, chargement et erreur.
Acceptation: Quatre écrans présents. Le parcours Imports vers Recherche puis Alertes est navigable.
Preuve: Lien Figma, exports et lien du prototype.

## T01 Initialiser le dépôt et la structure
Type: Task | Priorité: Haute | Échéance: 29/10/2026 | Estimation: 1 h
Étiquettes: s1 git
Dépendances: A01
Objectif: Versionner le travail et permettre sa consultation.
Travail: Extraire le kit, initialiser Git, contrôler .gitignore, créer le dépôt distant et pousser le premier commit.
Acceptation: Le dépôt contient le README et les configurations. .env et .venv sont exclus.
Preuve: Lien GitHub et identifiant du commit.

## T02 Démarrer les services sur Ubuntu
Type: Task | Priorité: Haute | Échéance: 30/10/2026 | Estimation: 2 h
Étiquettes: s1 environnement docker
Dépendances: T01 et D01
Objectif: Obtenir un environnement reproductible.
Travail: Vérifier mémoire et ports, régler vm.max_map_count, valider Compose et démarrer les services.
Acceptation: Elasticsearch est healthy. Flask, MongoDB et Redis répondent aux contrôles. Kibana est accessible.
Preuve: Capture compose ps et sorties des commandes.

## T03 Indexer le premier événement JSONL
Type: Task | Priorité: Haute | Échéance: 31/10/2026 | Estimation: 2 h
Étiquettes: s1 ingestion logstash
Dépendances: T02 et A02
Objectif: Valider le parcours de données.
Travail: Installer le template, démarrer Logstash, générer un événement et l’ouvrir dans Kibana.
Acceptation: L’événement est présent dans security-events. event_id, source_ip et @timestamp ont les types attendus.
Preuve: event_id, comptage et capture Discover.

## V01 Vérifier le jalon de la semaine 1
Type: Task | Priorité: Haute | Échéance: 01/11/2026 | Estimation: 1 h
Étiquettes: s1 validation
Dépendances: T03 et D02
Objectif: Vérifier les livrables avant présentation.
Travail: Contrôler les besoins, le prototype, les services et la première ingestion. Corriger les écarts.
Acceptation: La checklist de la page finale est renseignée avec les résultats réels.
Preuve: Checklist, captures et liste des écarts restants.

## G01 Mettre à jour Jira et préparer la revue
Type: Task | Priorité: Moyenne | Échéance: 01/11/2026 | Estimation: 1 h 30
Étiquettes: s1 documentation suivi
Dépendances: Tout au long de S1
Objectif: Rendre l’avancement lisible pour le professeur.
Travail: Joindre les liens et preuves, commenter les blocages, préparer une démonstration de cinq minutes.
Acceptation: Les cartes réalisées possèdent une preuve. Les points à revoir sont identifiés.
Preuve: Commentaire de bilan hebdomadaire et liens.