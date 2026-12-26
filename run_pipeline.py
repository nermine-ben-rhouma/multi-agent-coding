import sys

from orchestrator.pipeline import has_open_pr, list_labeled_issues, process_issue

issues = list_labeled_issues()

if len(sys.argv) < 2:
    print("Issues ouvertes avec le label ai-agent :")
    for item in issues:
        print(f"  #{item['number']} {item['title']}")
    print("Pour en traiter une : python run_pipeline.py <numéro>")
    raise SystemExit(0)

if not sys.argv[1].isdigit():
    raise SystemExit("Le numéro d'issue doit être un entier.")
number = int(sys.argv[1])

issue = next((item for item in issues if item["number"] == number), None)
if issue is None:
    raise SystemExit(
        f"Issue #{number} introuvable parmi les issues ouvertes avec le label ai-agent."
    )
if has_open_pr(number):
    raise SystemExit(f"Une pull request de l'agent existe déjà pour l'issue #{number}.")

print(process_issue(issue))