from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from shared.llm import get_llm


class State(TypedDict):
    request: str
    answer: str


def respond(state: State) -> dict:
    llm = get_llm()
    reply = llm.invoke(state["request"])
    return {"answer": reply.content}


builder = StateGraph(State)
builder.add_node("respond", respond)
builder.add_edge(START, "respond")
builder.add_edge("respond", END)

graph = builder.compile()