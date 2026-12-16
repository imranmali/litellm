import json
from typing import Final

import pytest
import respx

import litellm

_MAPLE_BASE: Final = "http://127.0.0.1:8080/v1"


def test_maple_chat_routes_to_local_proxy_with_maple_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPLE_API_KEY", "local-test-value")
    monkeypatch.setenv("OPENAI_API_KEY", "unrelated-test-value")
    monkeypatch.delenv("MAPLE_API_BASE", raising=False)
    messages: Final = [{"role": "user", "content": "Say hello"}]
    with respx.mock() as upstream:
        route: Final = upstream.post(f"{_MAPLE_BASE}/chat/completions").respond(
            200,
            json={
                "id": "test-response",
                "object": "chat.completion",
                "created": 1,
                "model": "gpt-oss-120b",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "Hello"},
                        "finish_reason": "stop",
                    }
                ],
            },
        )
        response: Final = litellm.completion(model="maple/gpt-oss-120b", messages=messages)
    request: Final = route.calls.last.request
    assert request.headers["authorization"] == "Bearer local-test-value"
    body: Final = json.loads(request.content)
    assert body["model"] == "gpt-oss-120b"
    assert body["messages"] == messages
    assert response.choices[0].message.content == "Hello"


def test_maple_chat_does_not_fall_back_to_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MAPLE_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "unrelated-test-value")

    with pytest.raises(litellm.AuthenticationError, match="MAPLE_API_KEY"):
        litellm.completion(model="maple/gpt-oss-120b", messages=[{"role": "user", "content": "Say hello"}])


def test_maple_embeddings_use_configured_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAPLE_API_BASE", "https://maple.example/v1")
    monkeypatch.setenv("MAPLE_API_KEY", "local-test-value")

    with respx.mock() as upstream:
        route: Final = upstream.post("https://maple.example/v1/embeddings").respond(
            200,
            json={
                "object": "list",
                "model": "nomic-embed-text",
                "data": [{"object": "embedding", "index": 0, "embedding": [0.1, 0.2]}],
                "usage": {"prompt_tokens": 2, "total_tokens": 2},
            },
        )
        response: Final = litellm.embedding(model="maple/nomic-embed-text", input=["Hello"])
    request: Final = route.calls.last.request
    assert request.headers["authorization"] == "Bearer local-test-value"
    body: Final = json.loads(request.content)
    assert body["model"] == "nomic-embed-text"
    assert body["input"] == ["Hello"]
    assert response.data[0]["embedding"] == [0.1, 0.2]
