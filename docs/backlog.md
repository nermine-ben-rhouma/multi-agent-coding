# Backlog

Priorités : M = obligatoire, S = souhaitable, C = bonus.
Statuts : ✅ fait, 🟡 commencé, ⬜ à faire, ➖ hors périmètre (à valider avec l'encadrant).

## Sprint 1 : fondations (semaine 1)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| SAFE-1 | Code généré exécuté dans un conteneur Docker limité, sans accès à l'hôte (preuve de concept faite) | M | 🟡 |
| GH-2 | Jamais de push sur `main`, pas de fusion sans pull request (règle + CI en place) | M | 🟡 |
| OBS-1 | Traces Langfuse (service installé, intégration à faire) | M | 🟡 |
| — | Infrastructure Docker, modèle, contrats, dépôt de démo, CI, architecture | M | ✅ |

## Sprint 2 : orchestrateur et premier agent (semaine 2)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| ORC-2 | Plan et délégation aux agents via A2A | M | ⬜ |
| A2A-1 | Chaque agent est un service séparé avec une Agent Card | M | ⬜ |
| MEM-1 | Plusieurs utilisateurs, chacun avec ses conversations | M | ⬜ |
| MEM-2 | Checkpointer LangGraph (reprise après redémarrage ou approbation) | M | ⬜ |
| IN-2 | Chat web : demandes, plan, avancement, diffs, approbations | M | ⬜ |
| IN-1 | Réception des tâches depuis les issues GitHub (label `ai-agent`) via MCP | M | ⬜ |
| ORC-1 | Vérifier que l'issue est assez précise, sinon poser la question | M | ⬜ |

## Sprint 3 : agent Dev (semaine 3, démo mi-parcours)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| DEV-1 | Lire et modifier le code dans le sandbox, sur une branche `agent/<issue>-<slug>` | M | ⬜ |
| DEV-2 | Outils LSP Python, diagnostics vérifiés après chaque modification | M | ⬜ |
| MCP-1 | Serveur MCP maison (outils LSP ou sandbox) | M | ⬜ |
| OBS-2 | Logs JSON avec les mêmes identifiants que les traces, sans secrets | M | ⬜ |

## Sprint 4 : agent Test et boucle (semaine 4)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| TST-1 | Écrire ou mettre à jour les tests, lancer tests et linter, rapport structuré | M | ⬜ |
| ORC-3 | Boucle Dev ↔ Test avec nombre maximum d'itérations, puis escalade | M | ⬜ |
| A2A-2 | Cycle de vie des tâches A2A et résultats typés | M | ⬜ |
| GH-1 | Ouvrir une pull request (description, issue liée, rapport de tests) | M | ⬜ |
| IN-3 | Commentaires de progression et rapport final sur l'issue | M | ⬜ |
| SAFE-2 | Contenu des issues et du code traité comme des données (injection de prompt) | M | ⬜ |

## Sprint 5 : déploiement, mémoire, journal (semaine 5)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| DEP-1 | Build Docker, déploiement en staging, smoke tests | M | ⬜ |
| DEP-2 | Production seulement après approbation humaine explicite | M | ⬜ |
| MEM-3 | Mémoire long terme par utilisateur et par projet, étanche entre utilisateurs | M | ⬜ |
| LOG-1 | Journal d'interactions en ajout seul (messages, outils, A2A, approbations) | M | ⬜ |
| LOG-2 | Retour utilisateur (pouce haut/bas et commentaire) | M | ⬜ |

## Sprint 6 : évaluation et rendu (semaine 6)

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| — | Benchmark d'au moins 10 issues avec tests cachés, dont une piégée | M | ⬜ |
| — | Rapport (15-25 pages), vidéo (5-8 min), soutenance | M | ⬜ |

## Exigences S et C : choix provisoire

| ID | Exigence | Prio | Statut |
|---|---|---|---|
| LOG-3 | Boucle d'apprentissage mesurée avant/après | S | ⬜ (retenu) |
| DEP-3 | Retour arrière automatique si les smoke tests échouent | S | ⬜ (retenu) |
| TST-3 | Scans de sécurité (Semgrep, Gitleaks) | S | ⬜ (retenu) |
| ORC-4, DEV-3, TST-2, A2A-3, GH-3, SAFE-3, MEM-4, MEM-5, OBS-3 | Autres exigences S | S | ➖ |
| IN-4, IN-5, DEV-4, DEP-4, OBS-4 | Exigences C | C | ➖ |