# KAN-54 — Validation des agrégations Elasticsearch

Projet : ELK Security Monitoring
EPIC 5 : KPI Elasticsearch et dashboards Kibana
Date : 26 novembre 2026

## 1. Objectif

Implémenter les agrégations Elasticsearch correspondant
aux indicateurs définis dans le catalogue KAN-53.

## 2. Fichiers développés

| Fichier | Fonction |
|---|---|
| network_kpi.json | KPI réseau |
| auth_kpi.json | KPI authentification |
| ip_kpi.json | KPI adresses IP |
| temporal_kpi.json | KPI temporels |

Emplacement :
config/elasticsearch/kpi/

## 3. Résultats de référence

### Réseau

- Total des événements réseau : 500806
- Événements bénins : 406758
- Attaques SSH-Bruteforce : 94048
- Taux d'attaques réseau : environ 18,78 %

### Authentification

- Total : 2006
- Succès : 1405
- Échecs : 601
- Taux de réussite : 70,04 %
- Taux d'échec : 29,96 %

Les statuts failure et failed sont regroupés.

### Adresses IP

- IP distinctes estimées : 125
- Échecs dans le Top 10 : 100
- Échecs sans adresse IP : 1
- Erreur de comptage du Top 10 : 0

### Analyse temporelle

- Total SSH-Bruteforce : 94048
- Date : 2026-11-12
- Première attaque : 12:18:13 UTC
- Dernière attaque : 12:18:18 UTC

## 4. Tests consolidés

| Test | Obtenu | Attendu | Résultat |
|---|---:|---:|---|
| network_kpi.json | 500806 | 500806 | OK |
| auth_kpi.json | 2006 | 2006 | OK |
| ip_kpi.json | 601 | 601 | OK |
| temporal_kpi.json | 94048 | 94048 | OK |

Bilan :
- 4 tests réussis sur 4.
- 0 shard Elasticsearch en échec.
- Fichiers JSON validés.
- Agrégations individuelles vérifiées.

## 5. Limites

- Le nombre d'IP distinctes utilise une agrégation cardinality.
- Les données de sécurité comprennent des événements simulés.
- Les attaques SSH sont concentrées sur une seule journée.
- Le calcul des pourcentages reste à automatiser dans Flask.

## 6. Conclusion

Les agrégations Elasticsearch de KAN-54 sont développées,
testées et conformes aux résultats du catalogue KAN-53.

Elles peuvent être utilisées pour la création des
visualisations et tableaux de bord Kibana.

Prochaine tâche : KAN-55 — Réaliser les dashboards Kibana.
