import os
import re
import subprocess
import uuid
from pathlib import Path

from mcp.server.fastmcp import FastMCP

ROOT = Path(os.environ.get("WORKSPACE_ROOT", "workspace/target")).resolve()
MAX_READ = 100_000
MAX_WRITE = 200_000
MAX_LISTED = 200
FORBIDDEN_PARTS = {".git", ".github"}
SKIPPED_PARTS = {"__pycache__", ".venv", "node_modules"}

BRANCH_RE = re.compile(r"^agent/[0-9]{1,6}-[a-z0-9]+(-[a-z0-9]+){0,5}$")
GIT_IDENTITY = ["-c", "user.name=agent-dev", "-c", "user.email=agent-dev@localhost"]
TEST_DIR = "demo_repo"
SANDBOX_IMAGE = "agent-sandbox"
TEST_TIMEOUT = 120

mcp = FastMCP("workspace-tools")


def _safe(path: str) -> Path:
    """Résout un chemin et refuse tout ce qui sort de l'espace de travail."""
    target = (ROOT / path).resolve()
    if not target.is_relative_to(ROOT):
        raise ValueError("Chemin hors de l'espace de travail")
    relative = target.relative_to(ROOT)
    if any(part in FORBIDDEN_PARTS for part in relative.parts):
        raise ValueError("Chemin interdit")
    if target.name.startswith(".env"):
        raise ValueError("Chemin interdit")
    return target


def _git(*args: str, timeout: int = 30) -> str:
    result = subprocess.run(
        ["git", *GIT_IDENTITY, *args],
        check=False,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    output = (result.stdout + result.stderr).strip()
    if result.returncode != 0:
        raise ValueError(f"git a échoué : {output[:500]}")
    return output


def _current_branch() -> str:
    return _git("rev-parse", "--abbrev-ref", "HEAD")


@mcp.tool()
def list_files(path: str = ".") -> list[str]:
    """Liste les fichiers d'un dossier de l'espace de travail (récursif)."""
    base = _safe(path)
    if not base.is_dir():
        raise ValueError("Ce n'est pas un dossier")
    found = []
    for item in sorted(base.rglob("*")):
        relative = item.relative_to(ROOT)
        if not item.is_file():
            continue
        if any(part in FORBIDDEN_PARTS | SKIPPED_PARTS for part in relative.parts):
            continue
        found.append(relative.as_posix())
        if len(found) >= MAX_LISTED:
            break
    return found


@mcp.tool()
def read_file(path: str) -> str:
    """Lit un fichier texte de l'espace de travail."""
    target = _safe(path)
    if not target.is_file():
        raise ValueError("Fichier introuvable")
    text = target.read_text(encoding="utf-8", errors="replace")
    if len(text) > MAX_READ:
        return text[:MAX_READ] + "\n[... fichier tronqué ...]"
    return text


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Crée ou remplace un fichier texte de l'espace de travail."""
    if len(content) > MAX_WRITE:
        raise ValueError("Contenu trop volumineux")
    target = _safe(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    return f"Fichier écrit : {target.relative_to(ROOT).as_posix()}"


@mcp.tool()
def create_branch(name: str) -> str:
    """Crée une branche de travail. Format obligatoire : agent/<numéro>-<slug>."""
    if not BRANCH_RE.match(name):
        raise ValueError("Nom invalide : format attendu agent/<numéro>-<slug>")
    _git("checkout", "-b", name)
    return f"Branche créée : {name}"


@mcp.tool()
def git_status() -> str:
    """Affiche la branche courante et les fichiers modifiés."""
    changes = _git("status", "--short") or "(aucun changement)"
    return f"branche : {_current_branch()}\n{changes}"


@mcp.tool()
def git_diff() -> str:
    """Affiche toutes les modifications en cours (nouveaux fichiers inclus)."""
    _git("add", "-A")
    diff = _git("diff", "--cached")
    return diff[:MAX_READ] if diff else "(aucun changement)"


@mcp.tool()
def git_commit(message: str) -> str:
    """Enregistre les modifications. Refusé en dehors d'une branche agent/..."""
    branch = _current_branch()
    if not branch.startswith("agent/"):
        raise ValueError("Commit refusé : uniquement sur une branche agent/...")
    message = message.strip()
    if not message or len(message) > 200:
        raise ValueError("Message de commit invalide")
    _git("add", "-A")
    _git("commit", "--no-verify", "-m", message)
    return f"Commit créé sur {branch}"


@mcp.tool()
def run_tests() -> str:
    """Lance pytest dans le conteneur sandbox (sans réseau, ressources limitées)."""
    test_dir = _safe(TEST_DIR)
    name = f"sandbox-{uuid.uuid4().hex[:8]}"
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--memory", "512m", "--cpus", "1", "--pids-limit", "100",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--mount", f"type=bind,source={test_dir},target=/workspace,readonly",
        SANDBOX_IMAGE,
        "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
    ]
    try:
        result = subprocess.run(
            cmd,
            check=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TEST_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "kill", name],
            check=False,
            capture_output=True,
            stdin=subprocess.DEVNULL,
        )
        return f"exit_code=-1\nTimeout après {TEST_TIMEOUT} secondes"
    output = (result.stdout + result.stderr)[-8000:]
    return f"exit_code={result.returncode}\n{output}"


if __name__ == "__main__":
    mcp.run(transport="stdio")