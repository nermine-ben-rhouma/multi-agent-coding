from unittest.mock import patch

from orchestrator import task_graph
from orchestrator.intake import IntakeResult
from shared.contracts import (
    CodeChangeResult,
    FailedTest,
    Status,
    TaskRequest,
    TestRunReport,
)

REPO = "demo/demo_repo"
BRANCH = "agent/301-fausse-issue"
ISSUE = {"number": 301, "title": "Fausse issue", "body": "sans importance"}
TASK = TaskRequest(
    issue_number=301,
    repo=REPO,
    title="Fausse issue",
    objective="objectif",
    acceptance_criteria=["critère"],
)


class FakeReply:
    content = "plan factice"


class FakeLLM:
    def invoke(self, _prompt):
        return FakeReply()


def make_fakes(test_outcomes: list[bool]):
    calls = {"dev": [], "test": 0}

    async def fake_dev(task, *_args, **_kwargs):
        calls["dev"].append((task.branch, task.previous_feedback))
        return CodeChangeResult(status=Status.SUCCESS, branch=BRANCH, summary="ok")

    async def fake_test(_request, *_args, **_kwargs):
        index = min(calls["test"], len(test_outcomes) - 1)
        calls["test"] += 1
        if test_outcomes[index]:
            return TestRunReport(
                status=Status.SUCCESS,
                passed=5,
                summary="5 réussis, 0 échoués, 0 erreur(s) de lint.",
            )
        return TestRunReport(
            status=Status.FAILED,
            passed=5,
            lint_errors=1,
            failures=[
                FailedTest(test_name="ruff F401 app/main.py:1", message="imported but unused")
            ],
            summary="5 réussis, 0 échoués, 1 erreur(s) de lint.",
        )

    return calls, fake_dev, fake_test


def run_case(test_outcomes: list[bool]):
    calls, fake_dev, fake_test = make_fakes(test_outcomes)
    intake = IntakeResult(status=Status.SUCCESS, task=TASK)
    with (
        patch.object(task_graph, "analyze_issue", lambda _issue, _repo: intake),
        patch.object(task_graph, "get_llm", lambda: FakeLLM()),
        patch.object(task_graph, "send_task_to_dev", fake_dev),
        patch.object(task_graph, "send_verify_to_test", fake_test),
    ):
        result = task_graph.build_task_graph().invoke({"issue": ISSUE, "repo": REPO})
    return result, calls


def check(label: str, actual, expected) -> bool:
    ok = actual == expected
    mark = "OK    " if ok else "ÉCHEC "
    suffix = "" if ok else f" (attendu {expected!r})"
    print(f"  {mark} {label} : {actual!r}{suffix}")
    return ok


results = []

print("Cas A : réussite au premier essai")
result, calls = run_case([True])
results += [
    check("résultat", result["outcome"], "verified"),
    check("essais", result["attempt"], 1),
    check("appels à l'agent Dev", len(calls["dev"]), 1),
    check("branche transmise au 1er essai", calls["dev"][0][0], None),
]

print("Cas B : échec puis réussite (reprise)")
result, calls = run_case([False, True])
second_branch, second_feedback = calls["dev"][1]
results += [
    check("résultat", result["outcome"], "verified"),
    check("essais", result["attempt"], 2),
    check("branche réutilisée au 2e essai", second_branch, BRANCH),
    check("le retour contient le détail du lint", "ruff F401" in second_feedback, True),
]

print("Cas C : échecs répétés (escalade)")
result, calls = run_case([False])
results += [
    check("résultat", result["outcome"], "needs_human"),
    check("essais", result["attempt"], task_graph.MAX_ATTEMPTS),
    check("appels à l'agent Dev", len(calls["dev"]), task_graph.MAX_ATTEMPTS),
    check("raison d'escalade", "validation humaine" in result["reason"], True),
]

print("Tous les contrôles passent." if all(results) else "Des contrôles échouent.")
raise SystemExit(0 if all(results) else 1)