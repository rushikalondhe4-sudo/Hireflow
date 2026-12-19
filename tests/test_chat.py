"""Chatbot tests. Gemini is replaced by an in-process mock: no network, no real API key."""
import json
import sys
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.app import chat  # noqa: E402
from backend.app.main import app  # noqa: E402

FAKE_KEY = "TEST-KEY-123456789"
REAL_CLIENT = httpx.AsyncClient


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def gemini(monkeypatch):
    """Install a fake Gemini. Returns a dict: set ['handler'] to customise, read ['calls'] to inspect."""
    monkeypatch.setenv("GEMINI_API_KEY", FAKE_KEY)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    state = {"calls": [], "handler": None}

    def default(request):
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "Mock **answer**"}]}, "finishReason": "STOP"}]})

    def route(request: httpx.Request):
        state["calls"].append(request)
        return (state["handler"] or default)(request)

    monkeypatch.setattr(chat.httpx, "AsyncClient",
                        lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(route), **kw))
    return state


def ask(client, text="hello", **extra):
    return client.post("/api/chat", json={"messages": [{"role": "user", "content": text}], **extra})


# ------------------------------------------------------------------ setup state
def test_status_without_key(client, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert client.get("/api/chat/status").json()["configured"] is False
    r = ask(client)
    assert r.status_code == 503 and ".env" in r.json()["detail"]


def test_placeholder_key_counts_as_missing(client, monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "paste_key_here")
    assert client.get("/api/chat/status").json()["configured"] is False


def test_status_with_key(client, gemini):
    s = client.get("/api/chat/status").json()
    assert s == {"configured": True, "model": "gemini-2.5-flash"}


# --------------------------------------------------------------------- success
def test_reply_and_request_shape(client, gemini):
    r = ask(client, "Who is the top candidate?", selected_id=1)
    assert r.status_code == 200 and r.json()["reply"] == "Mock **answer**"
    req = gemini["calls"][0]
    assert req.headers["x-goog-api-key"] == FAKE_KEY
    assert "gemini-2.5-flash:generateContent" in str(req.url) and FAKE_KEY not in str(req.url)
    body = json.loads(req.content)
    assert body["contents"] == [{"role": "user", "parts": [{"text": "Who is the top candidate?"}]}]
    system = body["system_instruction"]["parts"][0]["text"]
    assert "Priya Nair" in system and "Frontend Engineer" in system        # live data
    assert "50% skills match" in system                                     # project knowledge
    assert "any other question" in system.lower() or "Any other question" in system  # open-domain allowed
    assert FAKE_KEY not in r.text


def test_model_can_be_changed(client, gemini, monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.0-flash")
    ask(client)
    assert "gemini-2.0-flash:generateContent" in str(gemini["calls"][0].url)


def test_history_is_normalised(client, gemini):
    msgs = [{"role": "assistant", "content": "welcome"}, {"role": "user", "content": "one"},
            {"role": "user", "content": "two"}, {"role": "assistant", "content": "ans"},
            {"role": "user", "content": "three"}]
    assert client.post("/api/chat", json={"messages": msgs}).status_code == 200
    contents = json.loads(gemini["calls"][0].content)["contents"]
    assert [c["role"] for c in contents] == ["user", "model", "user"]
    assert contents[0]["parts"][0]["text"] == "one\n\ntwo"


def test_resume_text_only_sent_when_enabled(client, gemini, monkeypatch):
    ask(client)
    assert "masked resume text" not in json.loads(gemini["calls"][0].content)["system_instruction"]["parts"][0]["text"]
    monkeypatch.setenv("CHAT_INCLUDE_RESUME_TEXT", "1")
    ask(client)
    system = json.loads(gemini["calls"][1].content)["system_instruction"]["parts"][0]["text"]
    assert "masked resume text" in system and "priya.nair@gmail.com" not in system


def test_max_tokens_notice(client, gemini):
    gemini["handler"] = lambda r: httpx.Response(200, json={"candidates": [
        {"content": {"parts": [{"text": "partial"}]}, "finishReason": "MAX_TOKENS"}]})
    assert "cut off" in ask(client).json()["reply"]


# ---------------------------------------------------------------------- errors
@pytest.mark.parametrize("status,payload,code,fragment", [
    (400, {"error": {"message": "API key not valid. Please pass a valid API key."}}, 502, "rejected the API key"),
    (403, {"error": {"message": "denied"}}, 502, "rejected the API key"),
    (404, {"error": {"message": "model not found"}}, 502, "was not found"),
    (429, {"error": {"message": "quota"}}, 429, "rate limit"),
    (500, {"error": {"message": "boom"}}, 502, "Gemini error"),
])
def test_gemini_errors_are_friendly(client, gemini, status, payload, code, fragment):
    gemini["handler"] = lambda r: httpx.Response(status, json=payload)
    r = ask(client)
    assert r.status_code == code and fragment in r.json()["detail"]
    assert FAKE_KEY not in r.text


def test_safety_block_and_empty(client, gemini):
    gemini["handler"] = lambda r: httpx.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}})
    assert ask(client).status_code == 422
    gemini["handler"] = lambda r: httpx.Response(200, json={"candidates": []})
    assert ask(client).status_code == 502


def test_retry_once_on_503(client, gemini):
    n = {"i": 0}

    def flaky(request):
        n["i"] += 1
        if n["i"] == 1:
            return httpx.Response(503, json={"error": {"message": "overloaded"}})
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok now"}]}}]})
    gemini["handler"] = flaky
    assert ask(client).json()["reply"] == "ok now" and n["i"] == 2


def test_timeout_and_network_errors(client, gemini):
    def boom(exc):
        def h(request):
            raise exc
        return h
    gemini["handler"] = boom(httpx.ReadTimeout("slow"))
    assert ask(client).status_code == 504
    gemini["handler"] = boom(httpx.ConnectError("down"))
    assert ask(client).status_code == 502


# ------------------------------------------------------------------ validation
def test_input_validation(client, gemini):
    assert client.post("/api/chat", json={"messages": []}).status_code == 422
    assert client.post("/api/chat", json={"messages": [{"role": "user", "content": ""}]}).status_code == 422
    assert client.post("/api/chat", json={"messages": [{"role": "user", "content": "x" * 4001}]}).status_code == 422
    assert client.post("/api/chat", json={"messages": [{"role": "system", "content": "hi"}]}).status_code == 422
    assert client.post("/api/chat", json={"messages": [{"role": "assistant", "content": "hi"}]}).status_code == 422
    assert gemini["calls"] == []


# --------------------------------------------------------------------- secrets
def test_key_never_exposed(client, gemini):
    for path in ["/api/state", "/api/chat/status", "/api/insights", "/api/skills", "/api/health"]:
        assert FAKE_KEY not in client.get(path).text
    for p in (ROOT / "frontend").rglob("*"):
        if p.is_file():
            assert "GEMINI_API_KEY" not in p.read_text(encoding="utf-8", errors="ignore") or p.name == "chat.js"
    assert not list((ROOT / "frontend").rglob(".env"))
