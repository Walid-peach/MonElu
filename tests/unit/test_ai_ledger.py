"""The AI spend ledger's metering, without a database (#802, ADR-054 §8).

The ledger's own statements run against Postgres in
tests/integration/test_ai_ledger.py; here its three operations are stubbed so
the metered clients' decisions can be read call by call: what each call
reserves, how each outcome settles, and that a refused call never reaches the
provider.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import patch

import groq
import httpx
import pytest

from rag import ai_ledger
from rag.ai_ledger import (
    CEILING,
    UNAVAILABLE,
    AISpendRefused,
    MeteredGroq,
    MeteredOpenAI,
    billed_tokens,
    chat_token_bounds,
    embedding_token_bounds,
    price_for,
    seconds_until_next_month,
)

_REQUEST = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")


def _status_error(cls, status: int, headers: dict | None = None):
    response = httpx.Response(status, request=_REQUEST, headers=headers or {})
    return cls(f"HTTP {status}", response=response, body=None)


class FakeEndpoint:
    def __init__(self, outcomes: list):
        self.outcomes = list(outcomes)
        self.requests: list[dict] = []
        self.with_raw_response = self

    def create(self, **request):
        self.requests.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return SimpleNamespace(headers={"x-request-id": "req_provider"}, parse=lambda: outcome)


def completion(prompt_tokens: int, completion_tokens: int):
    return SimpleNamespace(
        id="chatcmpl-1",
        usage=SimpleNamespace(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens),
        choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
    )


def metered_groq(outcomes: list, retries: int = 2) -> tuple[MeteredGroq, FakeEndpoint]:
    endpoint = FakeEndpoint(outcomes)
    client = MeteredGroq("chat", timeout=5.0, retries=retries)
    client._sdk_client = SimpleNamespace(chat=SimpleNamespace(completions=endpoint))
    return client, endpoint


CHAT = {
    "model": "openai/gpt-oss-120b",
    "messages": [{"role": "user", "content": "Qui a voté la loi ?"}],
    "max_tokens": 512,
}


@pytest.fixture
def ledger():
    calls: list[tuple] = []

    def reserve(purpose, provider, model, max_micros, now=None):
        call_id = uuid.uuid4()
        calls.append(("reserve", call_id, purpose, provider, model, max_micros))
        return call_id

    def settle(call_id, micros, request_id=None, prompt_tokens=None, completion_tokens=None):
        calls.append(("settle", call_id, micros, request_id))

    def charge_max(call_id, request_id=None):
        calls.append(("charge_max", call_id, request_id))

    with (
        patch.object(ai_ledger, "reserve", side_effect=reserve),
        patch.object(ai_ledger, "settle", side_effect=settle),
        patch.object(ai_ledger, "charge_max", side_effect=charge_max),
        patch.object(ai_ledger.time, "sleep"),
    ):
        yield calls


class TestPrices:
    def test_a_price_per_million_tokens_is_micro_dollars_per_token(self):
        assert price_for("groq", "openai/gpt-oss-120b").micros(1_000_000, 0) == 330_000
        assert price_for("groq", "openai/gpt-oss-120b").micros(0, 1_000_000) == 710_000

    def test_costs_round_up_to_the_micro_dollar(self):
        assert price_for("groq", "openai/gpt-oss-20b").micros(1, 0) == 1

    def test_a_model_without_a_price_is_refused(self):
        with pytest.raises(ValueError, match="nothing bounds its cost"):
            price_for("groq", "llama-3.3-70b-versatile")

    def test_the_models_the_code_calls_all_have_a_price(self):
        from rag.constants import CLASSIFIER_MODEL, EMBEDDING_MODEL, LLM_MODEL
        from scripts._summaries import MODEL

        for provider, model in (
            ("groq", LLM_MODEL),
            ("groq", CLASSIFIER_MODEL),
            ("groq", MODEL),
            ("openai", EMBEDDING_MODEL),
        ):
            price_for(provider, model)


class TestBounds:
    def test_the_prompt_bound_is_at_least_its_utf8_bytes(self):
        text = "Député·e élu·e à l'Assemblée " * 50
        prompt, output = chat_token_bounds(
            {"messages": [{"role": "user", "content": text}], "max_tokens": 100}
        )
        assert prompt > len(text.encode("utf-8"))
        assert output == 100

    def test_tools_count_toward_the_prompt(self):
        bare = chat_token_bounds({**CHAT})[0]
        with_tools = chat_token_bounds({**CHAT, "tools": [{"description": "x" * 400}]})[0]
        assert with_tools >= bare + 400

    def test_several_choices_multiply_the_output(self):
        assert chat_token_bounds({**CHAT, "n": 3})[1] == 3 * 512

    def test_a_call_without_max_tokens_is_refused(self):
        with pytest.raises(ValueError, match="max_tokens"):
            chat_token_bounds({"messages": CHAT["messages"]})

    def test_a_streamed_call_is_refused(self):
        with pytest.raises(ValueError, match="streamed"):
            chat_token_bounds({**CHAT, "stream": True})

    def test_an_embedding_bound_covers_every_input(self):
        tokens, output = embedding_token_bounds({"input": ["abc", "é"]})
        assert tokens >= 3 + 2
        assert output == 0


class TestMeteredCall:
    def test_a_call_reserves_its_maximum_then_settles_its_real_cost(self, ledger):
        client, endpoint = metered_groq([completion(100, 50)])
        client.chat.completions.create(**CHAT)
        price = price_for("groq", "openai/gpt-oss-120b")
        prompt, output = chat_token_bounds(CHAT)
        reserve, settle = ledger
        assert reserve[0] == "reserve" and reserve[5] == price.micros(prompt, output)
        assert settle == ("settle", reserve[1], price.micros(100, 50), "req_provider")

    def test_every_request_carries_its_ledger_call_id(self, ledger):
        client, endpoint = metered_groq([completion(1, 1)])
        client.chat.completions.create(**CHAT)
        sent = endpoint.requests[0]["extra_headers"][ai_ledger.CLIENT_REQUEST_ID_HEADER]
        assert sent == str(ledger[0][1])

    def test_a_refused_call_never_reaches_the_provider(self):
        client, endpoint = metered_groq([completion(1, 1)])
        with patch.object(ai_ledger, "reserve", side_effect=AISpendRefused(CEILING, 60)):
            with pytest.raises(AISpendRefused):
                client.chat.completions.create(**CHAT)
        assert endpoint.requests == []

    def test_a_rate_limited_attempt_settles_at_zero_and_retries_with_a_new_reservation(
        self, ledger
    ):
        limited = _status_error(groq.RateLimitError, 429, {"retry-after": "1"})
        client, _ = metered_groq([limited, completion(10, 10)])
        client.chat.completions.create(**CHAT)
        kinds = [(entry[0], entry[2] if entry[0] == "settle" else None) for entry in ledger]
        assert kinds[:2] == [("reserve", None), ("settle", 0)]
        assert ledger[2][0] == "reserve" and ledger[2][1] != ledger[0][1]

    def test_a_timed_out_attempt_is_charged_at_its_maximum(self, ledger):
        client, _ = metered_groq([groq.APITimeoutError(request=_REQUEST)], retries=0)
        with pytest.raises(groq.APITimeoutError):
            client.chat.completions.create(**CHAT)
        assert [entry[0] for entry in ledger] == ["reserve", "charge_max"]

    def test_a_bad_request_is_charged_at_its_maximum_and_not_retried(self, ledger):
        client, endpoint = metered_groq([_status_error(groq.BadRequestError, 400)])
        with pytest.raises(groq.BadRequestError):
            client.chat.completions.create(**CHAT)
        assert [entry[0] for entry in ledger] == ["reserve", "charge_max"]
        assert len(endpoint.requests) == 1

    def test_a_rejected_key_settles_at_zero(self, ledger):
        client, _ = metered_groq([_status_error(groq.AuthenticationError, 401)])
        with pytest.raises(groq.AuthenticationError):
            client.chat.completions.create(**CHAT)
        assert ledger[1][0] == "settle" and ledger[1][2] == 0

    def test_a_ledger_failure_after_the_call_still_returns_the_answer(self, ledger):
        client, _ = metered_groq([completion(1, 1)])
        with patch.object(ai_ledger, "settle", side_effect=RuntimeError("ledger down")):
            response = client.chat.completions.create(**CHAT)
        assert response.choices[0].message.content == "ok"

    def test_embeddings_are_metered_too(self, ledger):
        endpoint = FakeEndpoint([SimpleNamespace(usage=SimpleNamespace(prompt_tokens=7))])
        client = MeteredOpenAI("retrieval", timeout=5.0)
        client._sdk_client = SimpleNamespace(embeddings=endpoint)
        client.embeddings.create(input=["question"], model="text-embedding-3-small")
        assert ledger[0][3:5] == ("openai", "text-embedding-3-small")
        assert ledger[1][2] == price_for("openai", "text-embedding-3-small").micros(7, 0)

    def test_a_call_may_not_outlast_the_sweep(self):
        with pytest.raises(ValueError, match="at most"):
            MeteredGroq("summary", timeout=ai_ledger.ABANDONED_AFTER_SECONDS)


CHAT_PRICE = price_for("groq", "openai/gpt-oss-120b")
EMBEDDING_PRICE = price_for("openai", "text-embedding-3-small")

INCOMPLETE_CHAT_USAGE = [
    None,
    SimpleNamespace(),
    SimpleNamespace(prompt_tokens=None, completion_tokens=None),
    SimpleNamespace(prompt_tokens=100),
    SimpleNamespace(completion_tokens=50),
    SimpleNamespace(prompt_tokens=100, completion_tokens=None),
    SimpleNamespace(prompt_tokens=-1, completion_tokens=50),
    SimpleNamespace(prompt_tokens=100, completion_tokens=-5),
    SimpleNamespace(prompt_tokens="100", completion_tokens=50),
    SimpleNamespace(prompt_tokens=100.0, completion_tokens=50),
    SimpleNamespace(prompt_tokens=True, completion_tokens=50),
]


class TestUsageEvidence:
    def test_a_complete_chat_report_is_evidence(self):
        assert billed_tokens(CHAT_PRICE, 100, 50) == (100, 50)
        assert billed_tokens(CHAT_PRICE, 0, 0) == (0, 0)

    @pytest.mark.parametrize(
        ("prompt", "completion"),
        [
            (None, None),
            (100, None),
            (None, 50),
            (-1, 50),
            (100, -1),
            ("100", 50),
            (100, 50.0),
            (True, 50),
            (100, False),
        ],
    )
    def test_an_incomplete_chat_report_is_not(self, prompt, completion):
        assert billed_tokens(CHAT_PRICE, prompt, completion) is None

    def test_an_embedding_report_needs_only_its_prompt_count(self):
        assert billed_tokens(EMBEDDING_PRICE, 7, None) == (7, 0)
        assert billed_tokens(EMBEDDING_PRICE, None, None) is None
        assert billed_tokens(EMBEDDING_PRICE, 7, -1) is None


class TestIncompleteUsage:
    @pytest.mark.parametrize("usage", INCOMPLETE_CHAT_USAGE)
    def test_a_call_with_incomplete_usage_keeps_its_maximum(self, ledger, usage):
        response = SimpleNamespace(id="chatcmpl-1", usage=usage, choices=[])
        client, _ = metered_groq([response])
        assert client.chat.completions.create(**CHAT) is response
        assert [entry[0] for entry in ledger] == ["reserve", "charge_max"]
        assert ledger[1][1] == ledger[0][1]

    def test_an_embedding_without_its_prompt_count_keeps_its_maximum(self, ledger):
        endpoint = FakeEndpoint([SimpleNamespace(usage=SimpleNamespace(total_tokens=7))])
        client = MeteredOpenAI("retrieval", timeout=5.0)
        client._sdk_client = SimpleNamespace(embeddings=endpoint)
        client.embeddings.create(input=["question"], model="text-embedding-3-small")
        assert [entry[0] for entry in ledger] == ["reserve", "charge_max"]


class TestUnreachableLedger:
    def test_a_call_is_refused_when_the_ledger_cannot_be_reached(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "postgresql://unit-tests@127.0.0.1:1/unit_tests")
        ai_ledger.reset_store()
        client, endpoint = metered_groq([completion(1, 1)])
        try:
            with pytest.raises(AISpendRefused) as refused:
                client.chat.completions.create(**CHAT)
        finally:
            ai_ledger.reset_store()
        assert refused.value.reason == UNAVAILABLE
        assert refused.value.retry_after == ai_ledger.UNAVAILABLE_RETRY_AFTER_SECONDS
        assert endpoint.requests == []


class TestRetryAfter:
    def test_a_ceiling_refusal_waits_for_the_next_month(self):
        moment = datetime(2026, 12, 31, 23, 59, 0, tzinfo=UTC)
        assert seconds_until_next_month(moment) == 61

    def test_a_refusal_answers_503_with_retry_after(self, client):
        with patch("api.routers.search.ask", side_effect=AISpendRefused(CEILING, 3600)):
            response = client.post("/search/", json={"question": "Qui a voté la loi ?"})
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "3600"

    def test_verify_answers_503_with_retry_after(self, client, monkeypatch):
        monkeypatch.setenv("GROQ_API_KEY", "gsk-real-looking")
        monkeypatch.setenv("OPENAI_API_KEY", "sk-real-looking")
        with patch(
            "api.routers.verify.verify_claim",
            side_effect=AISpendRefused(UNAVAILABLE, 30),
        ):
            response = client.post("/verify/", json={"claim": "X a voté contre la loi Y."})
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "30"


class TestSummaries:
    def test_a_refusal_stops_the_summary_run_instead_of_counting_an_error(self):
        from scripts._summaries import call_groq

        client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **_: (_ for _ in ()).throw(AISpendRefused(CEILING, 60))
                )
            )
        )
        with pytest.raises(AISpendRefused):
            call_groq(client, "system", "user")
