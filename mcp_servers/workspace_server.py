import os
from pathlib import Path

from mcp.server.fastmcp import FastMCP

ROOT = Path(os.environ.get("WORKSPACE_ROOT", "workspace/target")).resolve()
MAX_READ = 100_000
MAX_WRITE = 200_000
MAX_LISTED = 200
FORBIDDEN_PARTS = {".git", ".github"}
SKIPPED_PARTS = {"__pycache__", ".venv", "node_modules"}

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


if __name__ == "__main__":
    mcp.run(transport="stdio")