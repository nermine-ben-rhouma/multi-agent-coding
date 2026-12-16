from shared.llm import get_llm

llm = get_llm()
reponse = llm.invoke("Dis bonjour en une phrase, en français.")
print(reponse.content)