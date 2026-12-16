from pydantic import ValidationError
from shared.contracts import TaskRequest, TestRunReport, FailedTest, Status

task = TaskRequest(
    issue_number=1,
    repo="demo/demo_repo",
    title="Ajouter un endpoint /health",
    objective="Ajouter un endpoint qui renvoie l'état de l'API",
    acceptance_criteria=["GET /health renvoie 200"],
)
print(task.model_dump_json(indent=2))

report = TestRunReport(
    status=Status.FAILED,
    passed=3,
    failed=1,
    failures=[FailedTest(test_name="test_health", message="404 != 200")],
)
print(report.model_dump_json(indent=2))

try:
    TestRunReport(status="n_importe_quoi")
except ValidationError:
    print("Contrat refusé comme prévu")