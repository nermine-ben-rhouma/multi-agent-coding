import asyncio

from orchestrator.a2a_client import send_verify_to_test
from shared.contracts import VerifyRequest

BRANCHES = [
    "agent/101-ajouter-delete-tasks-id",  # vraie branche de l'agent Dev
    "main",  # doit être refusée (format invalide)
    "agent/999-inexistante",  # doit être refusée (introuvable)
]

for branch in BRANCHES:
    report = asyncio.run(send_verify_to_test(VerifyRequest(issue_number=101, branch=branch)))
    print(f"--- {branch} ---")
    print(report.model_dump_json(indent=2))