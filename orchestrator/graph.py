from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from shared.llm import get_llm


class State(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def respond(state: State) -> dict:
    reply = get_llm().invoke(state["messages"])
    return {"messages": [reply]}


def build_graph(checkpointer=None):
    builder = StateGraph(State)
    builder.add_node("respond", respond)
    builder.add_edge(START, "respond")
    builder.add_edge("respond", END)
    return builder.compile(checkpointer=checkpointer)