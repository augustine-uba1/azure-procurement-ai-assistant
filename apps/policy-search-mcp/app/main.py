import os
import re
from dataclasses import dataclass
from itertools import islice

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from mcp.server.fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse


@dataclass(frozen=True)
class Settings:
    endpoint: str
    index_name: str
    content_field: str
    source_field: str

    @classmethod
    def from_environment(cls):
        names = (
            "AZURE_SEARCH_ENDPOINT",
            "AZURE_SEARCH_INDEX_NAME",
            "AZURE_SEARCH_CONTENT_FIELD",
            "AZURE_SEARCH_SOURCE_FIELD",
        )
        values = [os.environ.get(name, "").strip() for name in names]
        missing = [name for name, value in zip(names, values) if not value]
        if missing:
            raise ValueError("Missing required environment variables: " + ", ".join(missing))
        return cls(*values)


def excerpt(content, highlights):
    content = content or ""
    for highlight in highlights or []:
        fragment = re.sub(r"</?hit>", "", highlight)
        position = content.find(fragment)
        if position >= 0:
            start = max(0, position - 200)
            end = min(len(content), position + len(fragment) + 200)
            return ("…" if start else "") + content[start:end] + ("…" if end < len(content) else "")
    return content[:600] + ("…" if len(content) > 600 else "")


def create_server(settings, search_client, host="127.0.0.1"):
    server = FastMCP("policy-search", host=host, port=8000, json_response=True)

    @server.custom_route("/healthz", methods=["GET"])
    async def healthz(request: Request):
        return JSONResponse({"status": "ok"})

    @server.tool()
    def search_compliance_policies(query: str) -> dict[str, list[dict[str, str]]]:
        """Find up to three relevant policy excerpts by keyword."""
        query = query.strip()
        if not query:
            raise ValueError("Search query must not be empty.")
        try:
            results = search_client.search(
                search_text=query,
                search_fields=[settings.content_field],
                select=[settings.source_field, settings.content_field],
                highlight_fields=settings.content_field,
                highlight_pre_tag="<hit>",
                highlight_post_tag="</hit>",
                top=3,
            )
            results_list = [
                {
                    "source_filename": result.get(settings.source_field) or "",
                    "excerpt": excerpt(
                        result.get(settings.content_field),
                        (result.get("@search.highlights") or {}).get(settings.content_field),
                    ),
                }
                for result in islice(results, 3)
            ]
            return {"results": results_list}
        except Exception:
            raise RuntimeError(
                "Policy search is unavailable or authentication failed. Please try again later."
            ) from None

    return server


def main():
    try:
        settings = Settings.from_environment()
    except ValueError as exc:
        raise SystemExit(str(exc)) from None
    credential = DefaultAzureCredential()
    client = SearchClient(settings.endpoint, settings.index_name, credential)
    try:
        create_server(settings, client, host=os.environ.get("POLICY_MCP_HOST", "127.0.0.1")).run(
            transport="streamable-http"
        )
    finally:
        client.close()
        credential.close()


if __name__ == "__main__":
    main()
