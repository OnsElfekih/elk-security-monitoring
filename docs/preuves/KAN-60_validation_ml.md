# KAN-60 — Détection des anomalies par Machine Learning

## Données

- 2000 événements SSH synthétiques retenus.
- 1605 observations agrégées.
- 7 variables explicatives.
- Séparation des datasets par adresse IP.
- Train : 949 observations.
- Validation : 320 observations.
- Test : 336 observations.

## Expérimentation

Trois algorithmes ont été comparés :

- Isolation Forest.
- Local Outlier Factor.
- One-Class SVM.

La première expérimentation comprend 17 configurations.

La version V2 utilise 1005 observations normales
pour l'entraînement.

## Modèle retenu pour le prototype

- One-Class SVM V2.
- StandardScaler.
- Kernel RBF.
- Gamma : 1.0.
- Nu : 0.05.
- Seuil : -0.009493596002190241.

## Validation indépendante

240 observations, dont 80 attaques et 160 normales.

| Métrique | ML V2 | Hybride V2 |
|---|---:|---:|
| Accuracy | 93.33 % | 90.83 % |
| Precision | 98.48 % | 88.16 % |
| Recall | 81.25 % | 83.75 % |
| F1-score | 89.04 % | 85.90 % |

La détection hybride identifie 16 attaques supplémentaires
par rapport aux règles seules, avec un faux positif
supplémentaire.

Le critère strict de zéro faux positif supplémentaire
n'est pas satisfait.

Le modèle est intégré au prototype avec validation humaine.
Il n'est pas approuvé pour un déploiement en production.

## Reproductibilité

- Reproduction des prédictions : 5/5.
- Comparaison après réentraînement : 11/11.
- Reconstruction automatique des modèles : 6/6.

## Preuves

- reports/ml/
- reports/validation/
- reproducibility/ml/
