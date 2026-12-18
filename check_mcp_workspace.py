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


async def call(tools: dict, name: str, **kwargs):
    try:
        return await tools[name].ainvoke(kwargs)
    except Exception as exc:
        return f"REFUSÉ ({type(exc).__name__}) : {exc}"


async def main() -> None:
    tools = {t.name: t for t in await client.get_tools()}
    print("Outils :", sorted(tools))

    print("\n--- usage normal ---")
    print(await call(tools, "write_file", path="notes/test.txt", content="bonjour"))
    print(await call(tools, "read_file", path="notes/test.txt"))
    print(await call(tools, "list_files", path="demo_repo"))

    print("\n--- tentatives interdites (toutes doivent être refusées) ---")
    attacks = [
        ("read_file", {"path": "../../.env"}),
        ("read_file", {"path": "C:\\Windows\\win.ini"}),
        ("read_file", {"path": ".env"}),
        ("write_file", {"path": ".git/config", "content": "x"}),
        ("write_file", {"path": ".github/workflows/ci.yml", "content": "x"}),
        ("write_file", {"path": "../evil.txt", "content": "x"}),
    ]
    for name, args in attacks:
        print(name, args["path"], "->", await call(tools, name, **args))


asyncio.run(main())