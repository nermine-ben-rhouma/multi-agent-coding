import asyncio
import os
import sys

from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient(
    {
        "workspace": {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "mcp_servers.workspace_server"],
            "env": {"WORKSPACE_ROOT": os.path.abspath("workspace/target")},
        }
    }
)


def text_of(result) -> str:
    if isinstance(result, str):
        return result
    return "\n".join(block.get("text", "") for block in result)


async def call(tools: dict, tool: str, **kwargs) -> str:
    try:
        return text_of(await tools[tool].ainvoke(kwargs))
    except Exception as exc:
        return f"ERREUR ({type(exc).__name__}) : {exc}"


async def main() -> None:
    tools = {t.name: t for t in await client.get_tools()}
    print("Outils :", sorted(tools))

    print("\n--- 1. commit sur main (doit être refusé) ---")
    print(await call(tools, "git_commit", message="essai sur main"))

    print("\n--- 2. noms de branche invalides (tous refusés) ---")
    for bad in ["main", "feature/x", "agent/x; rm -rf /", "agent/../main"]:
        print(bad, "->", await call(tools, "create_branch", name=bad))

    print("\n--- 3. branche valide ---")
    print(await call(tools, "create_branch", name="agent/15-health"))

    print("\n--- 4. tests initiaux (attendu : exit_code=0, 4 passed) ---")
    print(await call(tools, "run_tests"))

    print("\n--- 5. un test qui échoue (attendu : exit_code=1) ---")
    await call(
        tools,
        "write_file",
        path="demo_repo/tests/test_probe.py",
        content="def test_probe():\n    assert 1 == 2\n",
    )
    print(await call(tools, "run_tests"))

    print("\n--- 6. test corrigé (attendu : exit_code=0, 5 passed) ---")
    await call(
        tools,
        "write_file",
        path="demo_repo/tests/test_probe.py",
        content="def test_probe():\n    assert True\n",
    )
    print(await call(tools, "run_tests"))

    print("\n--- 7. statut, diff, commit ---")
    print(await call(tools, "git_status"))
    print((await call(tools, "git_diff"))[:600])
    print(await call(tools, "git_commit", message="test: add probe test"))
    print(await call(tools, "git_status"))


asyncio.run(main())