import json
import re

from agents.test_agent.workspace import checkout_branch
from shared.contracts import FailedTest, Status, TestRunReport, VerifyRequest
from shared.sandbox import run_pytest, run_ruff

FAILED_RE = re.compile(r"^FAILED (\S+)(?: - (.*))?$", re.MULTILINE)
MAX_LINT_DETAILS = 8


def _count(pattern: str, text: str) -> int:
    match = re.search(pattern, text)
    return int(match.group(1)) if match else 0


def _lint_details(items: list) -> list[FailedTest]:
    details = []
    for item in items[:MAX_LINT_DETAILS]:
        location = item.get("location") or {}
        filename = str(item.get("filename", "")).removeprefix("/workspace/")
        name = f"ruff {item.get('code')} {filename}:{location.get('row')}"
        details.append(FailedTest(test_name=name, message=str(item.get("message", ""))[:200]))
    return details


def verify_branch(request: VerifyRequest) -> TestRunReport:
    code_dir = checkout_branch(request.branch) / "demo_repo"

    code, out, err = run_pytest(code_dir)
    text = out + err
    if code not in (0, 1):
        return TestRunReport(
            status=Status.FAILED,
            summary=f"Exécution des tests impossible (code {code}) : {text[:200]!r}",
        )
    passed = _count(r"(\d+) passed", text)
    failed = _count(r"(\d+) failed", text)
    failures = [
        FailedTest(test_name=name, message=(message or "")[:300])
        for name, message in FAILED_RE.findall(text)
    ]

    lint_code, lint_out, _lint_err = run_ruff(code_dir)
    try:
        lint_items = json.loads(lint_out)
    except json.JSONDecodeError:
        return TestRunReport(
            status=Status.FAILED,
            passed=passed,
            failed=failed,
            failures=failures,
            summary=f"Le linter n'a pas pu s'exécuter (code {lint_code}).",
        )

    lint_errors = len(lint_items)
    failures.extend(_lint_details(lint_items))
    ok = code == 0 and lint_errors == 0
    return TestRunReport(
        status=Status.SUCCESS if ok else Status.FAILED,
        passed=passed,
        failed=failed,
        lint_errors=lint_errors,
        failures=failures,
        summary=f"{passed} réussis, {failed} échoués, {lint_errors} erreur(s) de lint.",
    )