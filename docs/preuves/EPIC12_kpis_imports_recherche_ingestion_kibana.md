# Preuve — EPIC 12 : modules obligatoires (KPI, import, recherche, ingestion, Kibana)

## État : TERMINÉ — 5 / 5 tâches COMMITTÉES

### Commits publiés

| ID | Hash | Message | Date |
|---|---|---|---|
| E12.1 | `3be15416e89fffd507f5356ed99367a5abbcc4e1` | `add required monitoring kpis` | 2026-12-22 |
| E12.2 | `a0fd97486fc64faeb73a66837c3659319ce4c8fd` | `complete upload experience` | 2026-12-22 |
| E12.3 | `4895ab7dc19d4824f025b43643bb83d6ccc1a53d` | `complete required filters` | 2026-12-22 |
| E12.4 + E12.5 | `e529ebe09166bf96c06abcb5500c885d3813ed7e` | `verify log ingestion and improve dashboard layouts` | 2026-12-22 |

### Détail par tâche et résultats obtenus

| ID | Tâche | Critères obligatoires | Résultat obtenu | Statut |
|---|---|---|---|---|
| E12.1 | Quatre KPI Flask obligatoires | Total des logs, logs du jour, erreurs, fichiers importés ; périmètre et UTC explicites ; valeurs API concordantes ES/Mongo | PASS : 5 tests, ES/Mongo, API et DOM Chrome concordants (509 706 / 0 / 0 / 6) | COMMITTÉ |
| E12.2 | Import : progression, aperçu 10, glisser-déposer | Aucune limite applicative de taille (exception utilisateur) ; 10 lignes affichées ; drag/drop clavier/souris et progression ; invalides refusés sans publication | PASS : 8 tests Flask, Chrome, 4 formats (CSV, JSON, JSONL, TXT), refus 11e ligne, fichier > 10 Mio accepté, prévisualisation 10 lignes, barre de progression réelle | COMMITTÉ |
| E12.3 | Recherche avancée et pagination de 50 | Recherche textuelle, filtres cumulables, tri, détails, export et 50 résultats/page sur les trois sources ; historique Mongo conservé | PASS : 4 tests Flask, Chrome, export et historique MongoDB isolé sur trois sources ; recherche TXT 941, JSON 2 219, réseau 1 850 ; pagination 50/page ; export CSV conforme | COMMITTÉ |
| E12.4 | Contrôle de l'ingestion et des mappings | Trois pipelines distincts ; statuts/indexés correspondent aux documents ; erreurs d'ingestion observables ; mappings cohérents sans réindexation implicite | PASS : pile Docker temporaire indépendante, 57 lignes indexées sur 57 attendues (CSV 10, JSON 15, JSONL 20, TXT 12) ; erreur de date volontaire détectée et signalée ; 11 panneaux Kibana, export/réimport NDJSON réussi | COMMITTÉ |
| E12.5 | Kibana et interface responsive | ≥3 visualisations et dashboard ouverts avec données ; export/import NDJSON vérifiés en environnement isolé ; écrans mobile/desktop | PASS : 11 panneaux, réimport isolé, dix rendus Chrome (390 et 1 440 px) | COMMITTÉ |

### Tests E12.4 (environnement Docker temporaire isolé)

| Format | Lignes attendues | Indexées | Résultat |
|---|---|---|---|
| CSV | 10 | 10 | PASS |
| JSON | 15 | 15 | PASS |
| JSONL | 20 | 20 | PASS |
| TXT | 12 | 12 | PASS |
| **Total** | **57** | **57** | **PASS** |

### E12.5 — Kibana et responsive
- Dashboard de 11 panneaux vérifié.
- Cinq graphiques avec données contrôlés visuellement.
- Export et réimport NDJSON réussis.
- Dix contrôles responsive réussis sur cinq écrans, en 390 et 1 440 pixels.

### Données conservées (avant / après)

| Ressource | Avant | Après |
|---|---|---|
| Documents Elasticsearch | 509 706 | 509 706 |
| Imports MongoDB | 6 | 6 |
| Alertes | 43 | 43 |
| Historique des recherches | 229 | 229 |
| Services sains | 7 | 7 |

L'environnement temporaire a été retiré après les tests. Les services MLOps ont été préservés.

### Preuves référencées
- [preuves/E12.1_dashboard.md]
- [preuves/E12.2_import.md]
- [preuves/E12.3_recherche.md]
- [preuves/E12.4_E12.5_validation.md]