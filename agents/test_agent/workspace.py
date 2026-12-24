import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

from agents.dev_agent.workspace import TARGET

TEST_TARGET = TARGET.parent / "test-target"
BRANCH_RE = re.compile(r"^agent/[0-9]{1,6}-[a-z0-9]+(-[a-z0-9]+){0,5}$")


def _on_error(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _branch_exists(branch: str) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"],
        check=False,
        cwd=TARGET,
        stdin=subprocess.DEVNULL,
        capture_output=True,
    )
    return result.returncode == 0


def checkout_branch(branch: str) -> Path:
    """Clone dans une copie séparée la branche produite par l'agent Dev."""
    if not BRANCH_RE.match(branch):
        raise ValueError("Nom de branche invalide : format attendu agent/<numéro>-<slug>.")
    if not TARGET.exists():
        raise ValueError("Aucun travail de l'agent Dev à vérifier.")
    if not _branch_exists(branch):
        raise ValueError("Branche introuvable dans l'espace de travail.")
    if TEST_TARGET.exists():
        shutil.rmtree(TEST_TARGET, onexc=_on_error)
    try:
        subprocess.run(
            [
                "git", "clone", "--quiet", "--branch", branch, "--single-branch",
                str(TARGET), str(TEST_TARGET),
            ],
            check=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
        )
    except subprocess.CalledProcessError as exc:
        raise ValueError("Impossible de récupérer la branche.") from exc
    return TEST_TARGET