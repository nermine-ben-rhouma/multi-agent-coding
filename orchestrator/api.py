from contextlib import asynccontextmanager
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

from orchestrator.auth import (
    create_token,
    decode_token,
    hash_password,
    verify_password,
)
from orchestrator.db import get_db_uri
from orchestrator.graph import build_graph

load_dotenv()

state = {}
bearer = HTTPBearer()

CREATE_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    with ConnectionPool(
        conninfo=get_db_uri(),
        max_size=5,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    ) as pool:
        PostgresSaver(pool).setup()
        with pool.connection() as conn:
            conn.execute(CREATE_USERS)
        state["pool"] = pool
        state["graph"] = build_graph(PostgresSaver(pool))
        yield


app = FastAPI(title="Orchestrator API", lifespan=lifespan)


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=64)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=8000)


class ChatOut(BaseModel):
    thread_id: str
    answer: str


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:# noqa: B008
    try:
        claims = decode_token(cred.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Jeton invalide ou expiré")
    return {"id": int(claims["sub"]), "email": claims["email"]}


@app.get("/health")
def health():
    return {"status": "ok"}
@app.get("/", include_in_schema=False)
def index():
    return FileResponse(Path(__file__).parent / "static" / "index.html")


@app.post("/register", response_model=TokenOut, status_code=201)
def register(payload: Credentials):
    email = payload.email.strip().lower()
    try:
        with state["pool"].connection() as conn:
            row = conn.execute(
                "INSERT INTO users (email, password_hash) VALUES (%s, %s) RETURNING id",
                (email, hash_password(payload.password)),
            ).fetchone()
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="Compte déjà existant")
    return TokenOut(access_token=create_token(row["id"], email))


@app.post("/login", response_model=TokenOut)
def login(payload: Credentials):
    email = payload.email.strip().lower()
    with state["pool"].connection() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = %s", (email,)
        ).fetchone()
    if not row or not verify_password(payload.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Identifiants invalides")
    return TokenOut(access_token=create_token(row["id"], email))


@app.post("/chat", response_model=ChatOut)
def chat(payload: ChatIn, user: dict = Depends(current_user)): # noqa: B008
    # Le préfixe vient du jeton, jamais du client : isolation entre utilisateurs
    internal_thread = f"user-{user['id']}:{payload.thread_id}"
    config = {"configurable": {"thread_id": internal_thread}}
    result = state["graph"].invoke({"messages": [("user", payload.message)]}, config)
    return ChatOut(thread_id=payload.thread_id, answer=result["messages"][-1].content)
