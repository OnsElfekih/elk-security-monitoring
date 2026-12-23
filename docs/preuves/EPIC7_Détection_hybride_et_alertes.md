# EPIC 7 — Détection hybride et gestion des alertes

## Statut Jira

Terminé.

## Tickets de référence

- KAN-58 : spécification des règles.
- KAN-59 : implémentation des règles.
- KAN-60 : Machine Learning.
- KAN-61 : intégration du moteur hybride.
- KAN-62 : validation finale.

## Objectifs

- Détecter les comportements suspects.
- Implémenter les règles métier.
- Comparer les modèles de détection d'anomalies.
- Intégrer un moteur hybride.
- Enregistrer et gérer les alertes.

## Règles métier

### R01 — Brute force SSH

- Au moins 5 échecs.
- Même adresse IP.
- Même utilisateur.
- Fenêtre glissante de 120 secondes.

### R02 — Password spraying

- Au moins 5 comptes distincts.
- Même adresse IP.
- Échecs SSH.
- Fenêtre glissante de 300 secondes.

## Machine Learning

Modèles expérimentés :

- Isolation Forest.
- Local Outlier Factor.
- One-Class SVM.

Modèle retenu pour le prototype : One-Class SVM V2.

Configuration :

- StandardScaler.
- Kernel RBF.
- Gamma : 1.0.
- Nu : 0.05.
- 7 variables explicatives.
- Seuil : -0.009493596002190241.

## Validation indépendante

240 observations :

- 160 observations normales.
- 80 observations d'attaque.

| Métrique | ML V2 | Hybride V2 |
|---|---:|---:|
| Accuracy | 93.33 % | 90.83 % |
| Precision | 98.48 % | 88.16 % |
| Recall | 81.25 % | 83.75 % |
| F1-score | 89.04 % | 85.90 % |

Le moteur hybride détecte 16 attaques supplémentaires
par rapport aux règles seules, avec un faux positif
supplémentaire.

## Architecture de détection

Elasticsearch
    -> Detection Worker
    -> Validation et normalisation
    -> Construction des features
    -> Règles métier et Machine Learning
    -> Fusion des détections
    -> MongoDB
    -> API Flask
    -> Interface Alertes

## Automatisation

- Conteneur Docker dédié.
- Intervalle de détection : 120 secondes.
- Fenêtres ML : 5 minutes.
- Délai de sécurité : 60 secondes.
- Déduplication des alertes.

## Gestion des alertes

Collection MongoDB : alerts.

Statuts disponibles :

- open
- acknowledged
- resolved

Fonctionnalités :

- Consultation.
- Filtrage.
- Acquittement.
- Résolution.
- Commentaires.
- Conservation des dates de traitement.

## Résultats du 11 décembre 2026

| Indicateur | Valeur |
|---|---:|
| Documents lus | 6599 |
| Événements analysés | 6579 |
| Événements rejetés | 20 |
| Fenêtres analysées | 6162 |
| Fenêtres R01 | 21 |
| Fenêtres R02 | 21 |
| Anomalies ML | 43 |
| Alertes enregistrées | 43 |
| Alertes ouvertes | 42 |
| Alertes résolues | 1 |
| Doublons observés | 0 |

## Tests de validation KAN-62

| Campagne | Réussis | Total |
|---|---:|---:|
| Règles métier | 22 | 22 |
| Tests Flask | 14 | 14 |
| API Alertes et ML | 17 | 17 |
| Recherche | 11 | 11 |
| Redémarrage et conservation | 17 | 17 |
| Résilience Elasticsearch | 12 | 12 |
| Reproductibilité | 11 | 11 |
| Reconstruction automatique | 6 | 6 |
| Total | 110 | 110 |

## Preuves

- docs/preuves/KAN-58_specification_regles.md
- docs/preuves/KAN-59_validation.md
- docs/preuves/KAN-60_validation_ml.md
- docs/preuves/KAN-61_integration_alertes.md
- docs/preuves/KAN-62_validation_finale.md
- scripts/detection/
- reports/ml/
- reports/validation/
- reproducibility/ml/

## Limites

- Validation ML sur des données synthétiques.
- Critère de zéro faux positif supplémentaire non satisfait.
- Modèle V2 non approuvé pour la production.
- Validation humaine des alertes nécessaire.
- Lecture complète des index à chaque cycle.
- Panne réelle de MongoDB non testée dans cette campagne.
- Reconstruction depuis les journaux bruts non couverte.
- Machine Learning Python et non ML natif Elasticsearch.

## Conclusion

EPIC terminé sur Jira.

Le moteur hybride fonctionne dans le prototype.
Les 110 contrôles techniques documentés sont conformes.
Les limites du modèle restent identifiées.
