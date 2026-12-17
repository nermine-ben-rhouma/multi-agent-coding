import asyncio
import os

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()


def make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "github": {
                "transport": "stdio",
                "command": "docker",
                "args": [
                    "run", "-i", "--rm",
                    "-e", "GITHUB_PERSONAL_ACCESS_TOKEN",
                    "-e", "GITHUB_TOOLSETS",
                    "ghcr.io/github/github-mcp-server",
                ],
                "env": {
                    "GITHUB_PERSONAL_ACCESS_TOKEN": os.environ["GITHUB_PERSONAL_ACCESS_TOKEN"],
                    "GITHUB_TOOLSETS": "issues",
                },
            }
        }
    )


async def main() -> None:
    owner, repo = os.environ["GITHUB_REPO"].split("/")
    tools = await make_client().get_tools()
    print("Outils disponibles :", [t.name for t in tools])

    list_issues = next(t for t in tools if t.name == "list_issues")
    result = await list_issues.ainvoke(
        {"owner": owner, "repo": repo, "labels": ["ai-agent"], "state": "OPEN"}
    )
    print(result)


if __name__ == "__main__":
    asyncio.run(main())