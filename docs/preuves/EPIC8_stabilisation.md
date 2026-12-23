# Preuve — EPIC 8 : stabilisation de la pile de monitoring sécurité

## État : TERMINÉ — 8 / 8 tâches COMMITTÉES

### Commit

| Hash | Message | Date |
|---|---|---|
| `2cb6015e24e407735a8381358bff32ed7d55929e` | `stabilize existing security monitoring stack` | 2026-12-22 |

Les huit tâches de l'EPIC 8 ont été réunies dans ce seul commit, à la demande de l'utilisateur.

### Détail par tâche et résultats obtenus

| ID | Tâche | Critères obligatoires | Résultat obtenu | Statut |
|---|---|---|---|---|
| E8.1 | Modifications locales du sélecteur de fichiers | Sélection native multi-fichiers, clavier, rejet extensions | PASS : navigateur, 2 fichiers, 22 lignes prévisualisées sans import, `.exe` rejeté, Entrée ouvre le dialogue | COMMITTÉ |
| E8.2 | Modifications locales de l'interface alertes | Aucun accès JS à un ID retiré ; liste/détail/état ML/erreurs rendus | PASS : 43 alertes, détail, ML V2 entraîné, erreur API simulée 503 | COMMITTÉ |
| E8.3 | Templates Elasticsearch | Trois templates installables, mappings documentés ; index existants inchangés | PASS : script/JSON, trois PUT acquittés ; simulations de mappings ; comptes inchangés | COMMITTÉ |
| E8.4 | Configuration des répliques | Zéro réplique pour futurs index `security-*`, sans recréation des quatre existants | PASS : simulations réseau/JSON/événements à zéro réplique ; index existants conservés | COMMITTÉ |
| E8.5 | Séparation des pipelines Logstash | Trois IDs actifs distincts ; sincedb et volumes conservés ; aucun doublon indexé | PASS : API `network`/`auth-json`/`auth-txt`, un worker chacun ; 509 706 documents inchangés | COMMITTÉ |
| E8.6 | Healthchecks Docker | Sept healthchecks adaptés ; aucune limite applicative de taille (exception utilisateur) | PASS : Compose valide, sept `healthy`, absence de 413 au-delà de 10 Mio | COMMITTÉ |
| E8.7 | Décision de déploiement ML V2 | Modèle réellement utilisé distingué du refus de production ; ML natif non revendiqué | PASS : code d'inférence et rapport comparés ; décision archivée | COMMITTÉ |
| E8.8 | Infrastructure et services | Sept services sains, trois pipelines, ES vert, données conservées | PASS : sept `healthy`, ES `green`, Kibana `available`, Redis `PONG`, Flask `ok`, Mongo 6/43/229/1, 509 706 documents | COMMITTÉ |

### Données conservées (avant / après)

| Ressource | Avant | Après |
|---|---|---|
| Documents Elasticsearch | 509 706 | 509 706 |
| Index | 4 (réseau, auth JSON, auth TXT, événements) | 4 inchangés |
| Services sains | 7 | 7 |

### Protection de l'existant
Aucun des quatre index Elasticsearch existants n'a été recréé ni réindexé. Aucune limite applicative de taille n'a été imposée (exception utilisateur documentée).

### Preuves référencées
- [preuves/EPIC8_validation.md] — fichier de validation détaillé (à produire si absent)
- [ML_DEPLOYMENT_DECISION.md] — décision de déploiement ML V2