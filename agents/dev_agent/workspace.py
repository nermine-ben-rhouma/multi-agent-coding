import os
import shutil
import stat
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TARGET = PROJECT_ROOT / "workspace" / "target"


def _on_error(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def fresh_workspace() -> Path:
    """Recrée une copie neuve de la branche main dans workspace/target."""
    if TARGET.name != "target" or TARGET.parent.name != "workspace":
        raise RuntimeError("Chemin de l'espace de travail inattendu")
    if TARGET.exists():
        shutil.rmtree(TARGET, onexc=_on_error)
    TARGET.parent.mkdir(exist_ok=True)
    subprocess.run(
        [
            "git", "clone", "--quiet", "--branch", "main", "--single-branch",
            str(PROJECT_ROOT), str(TARGET),
        ],
        check=True,
        stdin=subprocess.DEVNULL,
    )
    return TARGET