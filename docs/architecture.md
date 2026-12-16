flowchart LR
    user["Utilisateur - chat web"] --> orch
    github["GitHub - issues, branches, PR"] <-->|MCP GitHub| orch

    orch["Orchestrateur LangGraph"]

    orch -->|A2A| dev["Agent Dev"]
    orch -->|A2A| tester["Agent Test"]
    orch -->|A2A| deploy["Agent Déploiement"]

    dev -->|MCP| mcp["Serveur MCP maison - fichiers et LSP"]
    dev --> sandbox[("Sandbox Docker")]
    tester --> sandbox
    deploy --> envs["Staging et Production - docker compose"]

    orch --> pg[("PostgreSQL + pgvector")]
    orch --> redis[("Redis")]

    orch -.->|traces| langfuse["Langfuse"]
    dev -.->|traces| langfuse
    tester -.->|traces| langfuse
    deploy -.->|traces| langfuse

    orch --> llm["Modèle de langage - Groq ou Ollama"]
    dev --> llm
    tester --> llm
    deploy --> llm