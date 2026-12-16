# Journal de bord

## Sprint 1 : fondations (semaine 1)

**Objectif du sprint :** avoir une infrastructure qui démarre, un modèle qui répond, des contrats entre agents et une CI.

### Réalisé

- Environnement Python 3.12 isolé (venv), dépôt GitHub, `main` protégé par un ruleset (pull request obligatoire, CI obligatoire).
- `docker-compose.yml` : PostgreSQL + pgvector, Redis, Langfuse (v2).
- Sandbox Docker avec limites (mémoire, processeur, processus, sans réseau), utilisateur non administrateur.
- Modèle de langage hébergé (Groq) derrière une fonction unique `shared/llm.py`, interchangeable par configuration.
- Contrats Pydantic entre agents (`shared/contracts.py`).
- Dépôt de démo (API FastAPI de tâches) avec 4 tests.
- CI GitHub Actions : lint (ruff) et tests.
- Schéma d'architecture (`docs/architecture.md`) et backlog (`docs/backlog.md`).

### Difficultés rencontrées et solutions

| Problème | Cause | Solution |
|---|---|---|
| Téléchargement du modèle local (Ollama) interrompu | Connexion lente et instable | Utilisation d'un modèle hébergé en attendant ; Ollama gardé pour plus tard |
| Téléchargement des images Docker en échec (`TLS handshake timeout`) | Même cause | `docker pull` image par image, avec nouvelles tentatives |
| `model_not_found` sur le modèle Groq | Modèle retiré par le fournisseur | Vérification dans le journal des changements, changement de modèle dans `.env` |
| `requirements.txt` illisible | Encodage UTF-16 de PowerShell | Régénération en ASCII |
| CI en échec | Erreurs de style détectées par ruff | Correction automatique avec `ruff --fix` |

### Rétrospective

- **Ce qui a bien marché :** travailler par petites étapes vérifiables ; la CI a attrapé une erreur avant la fusion.
- **À améliorer :** vérifier les versions et les noms de modèles dans la documentation officielle avant de les utiliser ; préparer le téléchargement des gros fichiers à l'avance.
- **Décisions :** projet réalisé seul, périmètre centré sur les exigences obligatoires (M), trois exigences S retenues provisoirement (LOG-3, DEP-3, TST-3), à valider avec l'encadrant.

### Plan du sprint 2

Orchestrateur LangGraph avec checkpointer PostgreSQL, chat web minimal avec comptes utilisateurs, premier agent exposé en A2A (Dev), lecture des issues GitHub via MCP.