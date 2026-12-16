from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel

from orchestrator.db import get_db_uri
from orchestrator.graph import build_graph

state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    with ConnectionPool(
        conninfo=get_db_uri(),
        max_size=5,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    ) as pool:
        checkpointer = PostgresSaver(pool)
        checkpointer.setup()
        state["graph"] = build_graph(checkpointer)
        yield


app = FastAPI(title="Orchestrator API", lifespan=lifespan)


class ChatIn(BaseModel):
    thread_id: str
    message: str


class ChatOut(BaseModel):
    thread_id: str
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatOut)
def chat(payload: ChatIn):
    config = {"configurable": {"thread_id": payload.thread_id}}
    result = state["graph"].invoke({"messages": [("user", payload.message)]}, config)
    return ChatOut(thread_id=payload.thread_id, answer=result["messages"][-1].content)