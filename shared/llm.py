import os

from dotenv import load_dotenv

load_dotenv()


def get_llm(temperature: float = 0):
    provider = os.getenv("LLM_PROVIDER", "groq")
    model = os.getenv("LLM_MODEL")

    if provider == "groq":
        from langchain_groq import ChatGroq

        return ChatGroq(model=model, temperature=temperature, timeout=60, max_retries=1)

    raise ValueError(f"Fournisseur inconnu : {provider}")