import subprocess
import uuid
from pathlib import Path

SANDBOX_IMAGE = "agent-sandbox"
TIMEOUT = 120


def _docker_run(code_dir: Path, command: list[str]) -> tuple[int, str, str]:
    """Exécute une commande dans le sandbox : sans réseau, code en lecture seule."""
    name = f"sandbox-{uuid.uuid4().hex[:8]}"
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--memory", "512m", "--cpus", "1", "--pids-limit", "100",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--mount", f"type=bind,source={code_dir},target=/workspace,readonly",
        SANDBOX_IMAGE,
        *command,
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
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(
            ["docker", "kill", name],
            check=False,
            capture_output=True,
            stdin=subprocess.DEVNULL,
        )
        return -1, "", f"Timeout après {TIMEOUT} secondes"
    return result.returncode, result.stdout, result.stderr[-4000:]


def run_pytest(code_dir: Path) -> tuple[int, str, str]:
    return _docker_run(code_dir, ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"])


def run_ruff(code_dir: Path) -> tuple[int, str, str]:
    # EXE002 : artefact du montage Docker Desktop sous Windows (tous les fichiers paraissent exécutables)
    return _docker_run(
        code_dir,
        [
            "ruff", "check", "--no-cache", "--ignore", "EXE002",
            "--output-format", "json", ".",
        ],
    )