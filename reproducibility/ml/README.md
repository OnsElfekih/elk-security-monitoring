# Reproductibilité Machine Learning

## Objectif

Reconstruire les modèles de détection V1 et V2 sans
utiliser les fichiers joblib préexistants.

## Prérequis

- Python 3.12
- Environnement virtuel Python
- Dépendances de requirements-ml.txt

Depuis la racine du projet :

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements-ml.txt
    python -m pip check

## Données

Le dossier inputs contient cinq datasets dérivés
de journaux d'authentification synthétiques.

- ml_dataset.csv : 1605 observations
- train.csv : 949 observations
- validation.csv : 320 observations
- test.csv : 336 observations
- challenge_dataset.csv : 120 observations

Les résultats intermédiaires nécessaires à la
calibration sont conservés dans reports/ml.

## Reconstruction

    bash reproducibility/ml/rebuild.sh

Le script entraîne Isolation Forest, LOF et
One-Class SVM dans leurs versions V1 et V2.

Il génère les six modèles dans un répertoire
isolé et compare les résultats V2 aux références.

Le modèle utilisé par le Detection Worker
n'est pas écrasé.

## Installation du modèle pour une première utilisation

Après une reconstruction réussie :

    WORK=$(cat data/temp/ml_rebuild_path.txt)
    mkdir -p models/ml
    cp -n "$WORK/models/ml/one_class_svm_v2.joblib" models/ml/

Utiliser uniquement les modèles reconstruits
localement à partir des scripts du projet.

## Modèle retenu pour le prototype

- Algorithme : One-Class SVM
- Version : V2
- Kernel : RBF
- Gamma : 1.0
- Nu : 0.05
- Prétraitement : StandardScaler
- Stratégie : entraînement sur les observations normales
- Dataset d'entraînement : 1005 observations
- Seuil : -0.009493596002190241
- Fenêtres temporelles : 5 minutes

## Résultats de validation indépendante

240 observations, dont 160 normales et 80 attaques.

| Métrique | ML V2 | Hybride V2 |
|---|---:|---:|
| Accuracy | 93.33 % | 90.83 % |
| Precision | 98.48 % | 88.16 % |
| Recall | 81.25 % | 83.75 % |
| F1-score | 89.04 % | 85.90 % |

## Limites

La détection hybride identifie 16 attaques supplémentaires
par rapport aux règles seules, avec un faux positif
supplémentaire.

Le critère de zéro faux positif supplémentaire
n'est pas satisfait.

Le modèle est utilisé dans un prototype académique
avec validation humaine des anomalies.

La reproductibilité repose sur les datasets préparés
et les résultats intermédiaires conservés.
Elle ne couvre pas la reconstruction intégrale
depuis les journaux bruts.

Les tests reposent sur des données synthétiques.
Ils ne démontrent pas les performances en production.
