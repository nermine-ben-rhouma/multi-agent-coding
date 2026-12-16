from orchestrator.graph import graph

result = graph.invoke({"request": "Explique en une phrase ce qu'est une pull request."})
print(result["answer"])