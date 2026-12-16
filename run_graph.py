import sys

from langgraph.checkpoint.postgres import PostgresSaver

from orchestrator.db import get_db_uri
from orchestrator.graph import build_graph

thread_id = sys.argv[1]
message = sys.argv[2]

with PostgresSaver.from_conn_string(get_db_uri()) as checkpointer:
    checkpointer.setup()
    graph = build_graph(checkpointer)
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke({"messages": [("user", message)]}, config)
    print(result["messages"][-1].content)