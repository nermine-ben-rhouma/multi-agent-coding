from shared.llm import get_llm
from shared.tracing import LOG_FILE

llm = get_llm(session_id="smoke-test", trace_name="check-langfuse")
print("Réponse :", llm.invoke("Réponds par un seul mot : bonjour.").content)

last = LOG_FILE.read_text(encoding="utf-8").splitlines()[-1]
print("Journal local :", last)
print("Dans Langfuse : Traces > trace 'smoke-test' (appel 'check-langfuse').")