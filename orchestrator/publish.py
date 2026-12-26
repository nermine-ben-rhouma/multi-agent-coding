import base64
import os
import re
import subprocess

import httpx
from dotenv import load_dotenv

from agents.dev_agent.workspace import TARGET
from shared.contracts import CodeChangeResult, Status, TestRunReport

load_dotenv()

API = "https://api.github.com"
BRANCH_RE = re.compile(r"^agent/[0-9]{1,6}-[a-z0-9]+(-[a-z0-9]+){0,5}$")
HTTP_CREATED = 201
MAX_TEXT = 1500


class PublishError(Exception):
    """Erreur de publication, avec un message sûr à afficher (sans secret)."""


def _settings() -> tuple[str, str]:
    token = os.environ.get("GITHUB_WRITE_TOKEN", "")
    repo = os.environ.get("GITHUB_REPO", "")
    if not token or not repo:
        raise PublishError("GITHUB_WRITE_TOKEN ou GITHUB_REPO manquant dans .env")
    return token, repo


def _plain(text: str) -> str:
    """Texte venu d'un agent : tronqué, sans mention @ ni mot-clé de fermeture d'issue."""
    cleaned = text.replace("@", "(at)")
    cleaned = re.sub(
        r"(?i)\b(close[sd]?|fix(e[sd])?|resolve[sd]?)\s+#(\d+)", r"ref #\3", cleaned
    )
    return cleaned[:MAX_TEXT]


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _github_message(response: httpx.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return ""
    parts = [str(data.get("message", ""))]
    parts += [
        str(item.get("message", ""))
        for item in data.get("errors", [])
        if isinstance(item, dict)
    ]
    return " ".join(part for part in parts if part)[:300]


def push_branch(branch: str) -> None:
    """Pousse une branche agent/... vers GitHub, sans force, sans jeton dans la ligne de commande."""
    if not BRANCH_RE.match(branch):
        raise PublishError("Nom de branche invalide")
    token, repo = _settings()
    credentials = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {credentials}",
    }
    result = subprocess.run(
        [
            "git", "push", f"https://github.com/{repo}.git",
            f"refs/heads/{branch}:refs/heads/{branch}",
        ],
        check=False,
        cwd=TARGET,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode != 0:
        message = result.stderr.replace(token, "***").replace(credentials, "***")
        if "rejected" in message or "non-fast-forward" in message:
            raise PublishError("La branche existe déjà sur GitHub avec un autre contenu.")
        raise PublishError(f"Envoi de la branche refusé : {message[-300:]}")


def create_pull_request(branch: str, title: str, body: str) -> str:
    token, repo = _settings()
    payload = {"title": _plain(title)[:200], "head": branch, "base": "main", "body": body}
    response = httpx.post(
        f"{API}/repos/{repo}/pulls", headers=_headers(token), json=payload, timeout=30
    )
    if response.status_code != HTTP_CREATED:
        raise PublishError(
            f"Pull request refusée (HTTP {response.status_code}) : {_github_message(response)}"
        )
    return response.json()["html_url"]


def comment_on_issue(issue_number: int, body: str) -> None:
    token, repo = _settings()
    response = httpx.post(
        f"{API}/repos/{repo}/issues/{issue_number}/comments",
        headers=_headers(token),
        json={"body": body},
        timeout=30,
    )
    if response.status_code != HTTP_CREATED:
        raise PublishError(
            f"Commentaire refusé (HTTP {response.status_code}) : {_github_message(response)}"
        )


def build_pr_body(issue_number: int, dev: CodeChangeResult, report: TestRunReport) -> str:
    files = "\n".join(
        f"- `{_plain(item.path)}` ({item.action})" for item in dev.files_changed
    ) or "- (non détaillé)"
    return (
        "Pull request générée par l'agent Dev. "
        f"Issue concernée : #{issue_number} (référence, sans fermeture automatique).\n\n"
        f"## Résumé de l'agent Dev\n{_plain(dev.summary)}\n\n"
        f"## Fichiers modifiés\n{files}\n\n"
        "## Vérification indépendante (agent Test)\n"
        f"{_plain(report.summary)}\n"
        f"- Tests réussis : {report.passed}\n"
        f"- Tests échoués : {report.failed}\n"
        f"- Erreurs de lint : {report.lint_errors}\n\n"
        "Relecture humaine obligatoire avant fusion."
    )


def publish_result(
    issue_number: int, title: str, dev: CodeChangeResult, report: TestRunReport
) -> str:
    """Pousse la branche, ouvre la pull request, commente l'issue. Renvoie l'URL de la PR."""
    if dev.status != Status.SUCCESS or report.status != Status.SUCCESS:
        raise PublishError("Publication refusée : les contrôles ne sont pas validés.")
    push_branch(dev.branch)
    pr_url = create_pull_request(
        dev.branch, f"[agent] {title}", build_pr_body(issue_number, dev, report)
    )
    comment_on_issue(
        issue_number,
        f"L'agent Dev a terminé. Pull request à relire : {pr_url}\n\n"
        f"Vérification indépendante : {_plain(report.summary)}",
    )
    return pr_url


# Nettoyage public des textes venus des agents (utilisé par pipeline.py)
plain = _plain