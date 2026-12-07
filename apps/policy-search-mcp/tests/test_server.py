import json

import pytest
from starlette.testclient import TestClient

from app.main import Settings, create_server, excerpt


class FakeSearch:
    def __init__(self, results=(), error=None):
        self.results = results
        self.error = error
        self.calls = []

    def search(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return iter(self.results)


@pytest.fixture
def settings():
    return Settings("https://example.search.windows.net", "test-index", "content", "filename")


@pytest.fixture
def connect(settings):
    def open_client(search):
        return TestClient(
            create_server(settings, search).streamable_http_app(),
            base_url="http://127.0.0.1:8000",
        )

    return open_client


def rpc(client, method, params=None, request_id=1, session=None):
    headers = {"Accept": "application/json, text/event-stream"}
    if session:
        headers["Mcp-Session-Id"] = session
    response = client.post(
        "/mcp",
        headers=headers,
        json={"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}},
    )
    assert response.status_code == 200
    return response


def initialize(client):
    response = rpc(
        client,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1"},
        },
    )
    session = response.headers["mcp-session-id"]
    response = client.post(
        "/mcp",
        headers={"Accept": "application/json, text/event-stream", "Mcp-Session-Id": session},
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
    )
    assert response.status_code == 202
    return session


def call_tool(client, session, query):
    return rpc(
        client,
        "tools/call",
        {"name": "search_compliance_policies", "arguments": {"query": query}},
        session=session,
    ).json()["result"]


def test_search_over_mcp(connect):
    content = "x" * 800 + " Clause 4.2: VP of Finance approval is required over £10,000." + "y" * 800
    search = FakeSearch(
        [
            {
                "filename": "Vendor_Approval_Limits.pdf",
                "content": content,
                "@search.highlights": {"content": ["Clause 4.2: <hit>VP of Finance</hit> approval"]},
            },
            *[{"filename": f"{n}.pdf", "content": "other text"} for n in range(4)],
        ]
    )
    with connect(search) as client:
        assert client.get("/healthz").json() == {"status": "ok"}
        session = initialize(client)
        tools = rpc(client, "tools/list", session=session).json()["result"]["tools"]
        assert [tool["name"] for tool in tools] == ["search_compliance_policies"]
        result = call_tool(client, session, "VP of Finance software purchase approval")

    assert not result.get("isError", False)
    items = json.loads(result["content"][0]["text"])["results"]
    assert len(items) == 3
    assert items[0]["source_filename"] == "Vendor_Approval_Limits.pdf"
    assert "Clause 4.2" in items[0]["excerpt"]
    assert "£10,000" in items[0]["excerpt"]
    assert len(items[0]["excerpt"]) < 600
    assert search.calls[0]["top"] == 3
    assert search.calls[0]["search_fields"] == ["content"]
    assert search.calls[0]["select"] == ["filename", "content"]


def test_empty_query_and_no_matches(connect):
    search = FakeSearch()
    with connect(search) as client:
        session = initialize(client)
        invalid = call_tool(client, session, "  ")
        assert invalid["isError"]
        assert "must not be empty" in invalid["content"][0]["text"]
        assert not search.calls
        empty = call_tool(client, session, '"SR-HIGH"')
    assert not empty.get("isError", False)
    assert json.loads(empty["content"][0]["text"]) == {"results": []}
    assert search.calls[0]["search_text"] == '"SR-HIGH"'


@pytest.mark.parametrize("error", [TimeoutError("secret detail"), RuntimeError("credential secret")])
def test_upstream_failure_is_sanitized_and_liveness_stays_healthy(connect, error):
    with connect(FakeSearch(error=error)) as client:
        session = initialize(client)
        result = call_tool(client, session, "approval")
        assert client.get("/healthz").status_code == 200
    assert result["isError"]
    message = result["content"][0]["text"]
    assert "unavailable or authentication failed" in message
    assert "secret" not in message


def test_missing_settings_are_reported_by_name(monkeypatch):
    names = (
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_INDEX_NAME",
        "AZURE_SEARCH_CONTENT_FIELD",
        "AZURE_SEARCH_SOURCE_FIELD",
    )
    for name in names:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError) as exc:
        Settings.from_environment()
    assert all(name in str(exc.value) for name in names)


def test_excerpt_fallback():
    assert excerpt("plain text", None) == "plain text"
    assert excerpt("x" * 700, ["unmatched"]) == "x" * 600 + "…"
