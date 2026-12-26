import asyncio
import os
import time

import httpx
from dotenv import load_dotenv
from langgraph.checkpoint.postgres import PostgresSaver

from orchestrator.db import get_db_uri
from orchestrator.github_issues import make_client
from orchestrator.intake import parse_issues
from orchestrator.publish import PublishError, comment_on_issue, plain, publish_result
from orchestrator.task_graph import build_task_graph
from shared.contracts import CodeChangeResult, TestRunReport

load_dotenv()
LABEL = "ai-agent"


async def _list_labeled_issues() -> list[dict]:
    owner, repo = os.environ["GITHUB_REPO"].split("/")
    tools = await make_client().get_tools()
    list_issues = next(t for t in tools if t.name == "list_issues")
    raw = await list_issues.ainvoke(
        {"owner": owner, "repo": repo, "labels": [LABEL], "state": "OPEN"}
    )
    return parse_issues(raw)


def list_labeled_issues() -> list[dict]:
    """Issues ouvertes portant le label ai-agent (lecture seule, via le serveur MCP)."""
    return asyncio.run(_list_labeled_issues())


def has_open_pr(number: int) -> bool:
    """Vrai si une pull request ouverte existe déjà pour une branche agent/<numéro>-..."""
    token = os.environ["GITHUB_WRITE_TOKEN"]
    repo = os.environ["GITHUB_REPO"]
    response = httpx.get(
        f"https://api.github.com/repos/{repo}/pulls",
        params={"state": "open", "per_page": 100},
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        timeout=30,
    )
    response.raise_for_status()
    return any(pr["head"]["ref"].startswith(f"agent/{number}-") for pr in response.json())


def report_outcome(issue: dict, result: dict) -> str:
    """Publie le résultat du graphe sur GitHub. Renvoie une phrase pour le terminal."""
    number = issue["number"]
    outcome = result["outcome"]

    if outcome == "verified":
        dev = CodeChangeResult(**result["dev_result"])
        report = TestRunReport(**result["test_report"])
        try:
            return f"Pull request : {publish_result(number, issue['title'], dev, report)}"
        except PublishError as exc:
            comment_on_issue(
                number, f"Travail vérifié mais publication impossible : {plain(str(exc))}"
            )
            return f"Publication impossible : {exc}"

    if outcome == "needs_human":
        intake = result["intake"]
        text = result.get("reason") or intake["question"] or intake["reason"]
        comment_on_issue(number, f"Intervention humaine requise : {plain(text)}")
        return "Intervention humaine demandée sur l'issue."

    if outcome == "test_unavailable":
        summary = "L'agent Test est injoignable."
    else:
        summary = plain(result.get("dev_result", {}).get("summary", "échec"))
    comment_on_issue(number, f"L'agent n'a pas pu terminer ({outcome}) : {summary}")
    return f"Échec : {outcome}"


def process_issue(issue: dict) -> str:
    number = issue["number"]
    comment_on_issue(number, "L'agent a pris en charge cette issue : analyse en cours.")
    with PostgresSaver.from_conn_string(get_db_uri()) as checkpointer:
        checkpointer.setup()
        graph = build_task_graph(checkpointer)
        config = {"configurable": {"thread_id": f"issue-{number}-{int(time.time())}"}}
        result = graph.invoke(
            {"issue": issue, "repo": os.environ["GITHUB_REPO"]}, config
        )
    return report_outcome(issue, result)