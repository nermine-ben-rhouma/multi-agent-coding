# Architecture du système

```mermaid
flowchart LR
    U["Utilisateur<br/>chat web"] --> O
    GH["GitHub<br/>issues, branches, PR"] <-->|"MCP GitHub"| O

    O["Orchestrateur<br/>LangGraph"]

    O -->|"A2A"| D["Agent Dev"]
    O -->|"A2A"| T["Agent Test"]
    O -->|"A2A"| P["Agent Déploiement"]

    D -->|"MCP"| M["Serveur MCP maison<br/>fichiers et LSP"]
    D --> S[("Sandbox Docker")]
    T --> S
    P --> E["Staging / Production<br/>docker compose"]

    O --> PG[("PostgreSQL + pgvector<br/>checkpoints, mémoire, journal")]
    O --> R[("Redis")]

    O -.->|"traces"| LF["Langfuse"]
    D -.->|"traces"| LF
    T -.->|"traces"| LF
    P -.->|"traces"| LF

    O --> LLM["Modèle de langage<br/>Groq ou Ollama"]
    D --> LLM
    T --> LLM
    P --> LLM
```

## Flux principal

1. Une issue GitHub portant le label `ai-agent` est lue par l'orchestrateur, ou l'utilisateur écrit dans le chat.
2. L'orchestrateur vérifie la demande, planifie, puis délègue à l'agent Dev.
3. L'agent Dev modifie le code dans le sandbox et ouvre une branche.
4. L'agent Test lance les tests et renvoie un rapport structuré.
5. En cas d'échec, l'orchestrateur renvoie le travail à Dev (nombre d'essais limité), sinon il escalade vers l'utilisateur.
6. Une pull request est ouverte. Le déploiement en production exige une approbation humaine.

## Principes

- Chaque agent est un service séparé, qui communique en A2A avec des formats définis dans `shared/contracts.py`.
- Le code généré s'exécute uniquement dans le sandbox Docker (sans réseau, avec limites de ressources).
- Aucune écriture directe sur `main` : tout passe par une pull request et la CI.