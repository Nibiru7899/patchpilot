import json

import httpx
import pytest

from patchpilot import llm
from patchpilot.config import Settings
from patchpilot.llm import DeepSeekClient, LLMError, ScriptedLLM, Usage, extract_json


# ---------------------------------------------------------------- extract_json


def test_extract_json_plain():
    assert extract_json('{"a": 1, "b": [1, 2]}') == {"a": 1, "b": [1, 2]}


def test_extract_json_fenced():
    text = 'Here you go:\n```json\n{"edits": [], "done": true}\n```\nThanks.'
    assert extract_json(text) == {"edits": [], "done": True}


def test_extract_json_fenced_without_language():
    assert extract_json('```\n{"x": "y"}\n```') == {"x": "y"}


def test_extract_json_with_prose():
    text = 'Sure! The answer is {"file": "calc.py", "nested": {"k": 2}} -- hope it helps.'
    assert extract_json(text) == {"file": "calc.py", "nested": {"k": 2}}


@pytest.mark.parametrize("bad", ["not json at all", "[1, 2, 3]", "{broken: json", ""])
def test_extract_json_invalid(bad):
    with pytest.raises(LLMError):
        extract_json(bad)


# ---------------------------------------------------------------- DeepSeekClient


def settings(**kw) -> Settings:
    base = dict(api_key="sk-test", base_url="https://api.example.test/", max_retries=3)
    base.update(kw)
    return Settings(**base)


def ok_response(content: str, prompt_tokens=11, completion_tokens=7) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
        },
    )


@pytest.fixture
def no_sleep(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr(llm.time, "sleep", lambda s: sleeps.append(s))
    return sleeps


MSGS = [{"role": "system", "content": "Reply in JSON."}, {"role": "user", "content": "hi"}]


def test_success_parses_content_and_records_usage(no_sleep):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return ok_response('{"answer": 42}', prompt_tokens=100, completion_tokens=20)

    client = DeepSeekClient(settings(), transport=httpx.MockTransport(handler))
    try:
        assert client.complete_json(MSGS) == {"answer": 42}
        assert client.complete_json(MSGS) == {"answer": 42}
    finally:
        client.close()

    assert client.usage.prompt_tokens == 200
    assert client.usage.completion_tokens == 40
    assert client.usage.calls == 2
    assert no_sleep == []

    req = seen[0]
    assert req.method == "POST"
    assert str(req.url) == "https://api.example.test/chat/completions"
    assert req.headers["Authorization"] == "Bearer sk-test"
    body = json.loads(req.content)
    assert body["model"] == "deepseek-chat"
    assert body["messages"] == MSGS
    assert body["temperature"] == 0.0
    assert body["response_format"] == {"type": "json_object"}
    assert body["max_tokens"] == 4096


def test_retries_on_429_then_succeeds(no_sleep):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(429, json={"error": "rate limited"})
        return ok_response('{"ok": true}')

    client = DeepSeekClient(settings(), transport=httpx.MockTransport(handler))
    assert client.complete_json(MSGS) == {"ok": True}
    assert calls["n"] == 2
    assert len(no_sleep) == 1
    assert client.usage.calls == 1


def test_retries_on_transport_error(no_sleep):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        if calls["n"] < 3:
            raise httpx.ConnectError("connection refused", request=request)
        return ok_response('{"ok": 1}')

    client = DeepSeekClient(settings(), transport=httpx.MockTransport(handler))
    assert client.complete_json(MSGS) == {"ok": 1}
    assert calls["n"] == 3
    assert len(no_sleep) == 2


def test_gives_up_after_max_retries(no_sleep):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(503, text="overloaded")

    client = DeepSeekClient(settings(max_retries=2), transport=httpx.MockTransport(handler))
    with pytest.raises(LLMError, match="after retries"):
        client.complete_json(MSGS)
    assert calls["n"] == 3  # initial + 2 retries
    assert len(no_sleep) == 2


def test_401_raises_immediately_without_retry(no_sleep):
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(401, json={"error": {"message": "invalid api key"}})

    client = DeepSeekClient(settings(), transport=httpx.MockTransport(handler))
    with pytest.raises(LLMError, match="401"):
        client.complete_json(MSGS)
    assert calls["n"] == 1
    assert no_sleep == []


def test_non_json_content_raises_llm_error(no_sleep):
    client = DeepSeekClient(
        settings(), transport=httpx.MockTransport(lambda r: ok_response("I cannot help."))
    )
    with pytest.raises(LLMError):
        client.complete_json(MSGS)


def test_reasoner_payload_omits_json_mode_and_temperature(no_sleep):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return ok_response('Thinking done.\n```json\n{"x": 1}\n```')

    client = DeepSeekClient(
        settings(model="deepseek-reasoner"), transport=httpx.MockTransport(handler)
    )
    assert client.complete_json(MSGS, temperature=0.7) == {"x": 1}
    body = bodies[0]
    assert body["model"] == "deepseek-reasoner"
    assert "response_format" not in body
    assert "temperature" not in body
    assert body["messages"] == MSGS


def test_missing_api_key_raises():
    with pytest.raises(LLMError, match="DEEPSEEK_API_KEY"):
        DeepSeekClient(Settings(api_key=None))
    with pytest.raises(LLMError):
        DeepSeekClient(Settings(api_key=""))


# ---------------------------------------------------------------- Usage / ScriptedLLM


def test_usage_cost_usd():
    u = Usage()
    u.add(1_000_000, 0)
    u.add(500_000, 2_000_000)
    assert u.calls == 2
    s = Settings(price_input_per_m=0.27, price_output_per_m=1.10)
    expected = 1.5 * 0.27 + 2.0 * 1.10
    assert u.cost_usd(s) == pytest.approx(expected)
    assert Usage().cost_usd(s) == 0.0


def test_scripted_llm_replays_responses():
    fake = ScriptedLLM(responses=[{"step": 1}, {"step": 2}])
    m1 = [{"role": "user", "content": "a" * 40}]
    m2 = [{"role": "user", "content": "second"}]
    assert fake.complete_json(m1) == {"step": 1}
    assert fake.complete_json(m2) == {"step": 2}
    assert fake.prompts == [m1, m2]
    assert fake.usage.calls == 2
    assert fake.usage.prompt_tokens == 10 + 1
    assert fake.usage.completion_tokens == 100
    with pytest.raises(LLMError, match="exhausted"):
        fake.complete_json(m1)
