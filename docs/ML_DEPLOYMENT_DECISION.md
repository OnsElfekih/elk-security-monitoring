# Décision de déploiement ML V2 — 22 décembre 2026

## État constaté

Le Detection Worker charge `models/ml/one_class_svm_v2.joblib` via
`scripts/detection/ml_inference.py`. La page des alertes indique la version
`v2`. Ce modèle est donc **utilisé dans le prototype local**, combiné aux
règles métier R01/R02. Cela ne vaut pas approbation pour la production.

## Portée de la décision archivée

`reports/ml/v2_final_decision.json` indique `independent_validation_completed:
true`, `improvement_confirmed: false` et `deployment_approved: false`. Sur la
validation indépendante synthétique de 240 observations, le système hybride
détecte 16 attaques supplémentaires mais ajoute un faux positif par rapport
aux règles seules. Le critère strict de zéro faux positif supplémentaire
n'est donc pas satisfait. Le rapport archivé reste inchangé et fait foi pour
la décision **de production**.

## Décision opérationnelle

- Usage autorisé ici : démonstration académique locale, avec validation humaine
  des alertes ; pas de blocage automatique fondé sur le score ML.
- Déploiement en production : **non approuvé**. Ne pas présenter l'état
  « entraîné » de l'interface ou les 43 alertes existantes comme une validation
  de qualité ou de sûreté en production.
- Aucun modèle n'est supprimé ou remplacé par cette clarification.
- La reproductibilité, les jeux de test indépendants, les métriques et la
  comparaison des variantes restent à revérifier dans E13.6.
- Il s'agit de ML Python ; aucun job ML natif Elasticsearch n'est livré.

Références : [validation KAN-60](preuves/KAN-60_validation_ml.md),
[décision archivée](../reports/ml/v2_final_decision.json),
[inférence effective](../scripts/detection/ml_inference.py).
