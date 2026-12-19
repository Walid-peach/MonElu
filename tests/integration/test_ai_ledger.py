"""The AI spend ledger against Postgres: the $10 ceiling holds (#802, ADR-054 §8).

Every test here runs the ledger's real statements on the test database. The
provider is never called: the metered clients get a fake SDK, and the kill test
points a real Groq SDK at a local socket that accepts the request and never
answers.
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import textwrap
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import psycopg2
import psycopg2.errors
import pytest

from rag import ai_ledger
from rag.ai_ledger import (
    CEILING,
    MONTHLY_CEILING_MICROS,
    AISpendRefused,
    MeteredGroq,
    chat_token_bounds,
    month_of,
    price_for,
)

ROOT = Path(__file__).resolve().parents[2]
MODEL = "openai/gpt-oss-120b"
CHAT = {
    "model": MODEL,
    "messages": [{"role": "user", "content": "Combien de votes cette semaine ?"}],
    "max_tokens": 150,
}
PRICE = price_for("groq", MODEL)
MAX_MICROS = PRICE.micros(*chat_token_bounds(CHAT))


@pytest.fixture
def ledger(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("TRUNCATE ai_spend_calls, ai_spend_months, ai_spend_refusals")
    ai_ledger.reset_store()
    yield db_conn
    ai_ledger.reset_store()


def this_month():
    return month_of(datetime.now(UTC))


def seed_spent(conn, spent_micros: int) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO ai_spend_months (month, ceiling_micros, spent_micros) VALUES (%s, %s, %s)",
            (this_month(), MONTHLY_CEILING_MICROS, spent_micros),
        )


def month_row(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM ai_spend_months WHERE month = %s", (this_month(),))
        return cur.fetchone()


def calls(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM ai_spend_calls ORDER BY reserved_at")
        return cur.fetchall()


class FakeEndpoint:
    def __init__(self, prompt_tokens: int = 80, completion_tokens: int = 40):
        self.requests: list[dict] = []
        self.with_raw_response = self
        self.usage = SimpleNamespace(
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
        )

    def create(self, **request):
        self.requests.append(request)
        response = SimpleNamespace(id="chatcmpl-fake", usage=self.usage, choices=[])
        return SimpleNamespace(headers={"x-request-id": "req_fake"}, parse=lambda: response)


def metered(endpoint: FakeEndpoint) -> MeteredGroq:
    client = MeteredGroq("chat", timeout=5.0, retries=0)
    client._sdk_client = SimpleNamespace(chat=SimpleNamespace(completions=endpoint))
    return client


@pytest.mark.integration
class TestCeiling:
    def test_a_call_settles_its_real_cost_and_releases_its_reservation(self, ledger):
        endpoint = FakeEndpoint(prompt_tokens=80, completion_tokens=40)
        metered(endpoint).chat.completions.create(**CHAT)
        row = month_row(ledger)
        assert row["reserved_micros"] == 0
        assert row["spent_micros"] == PRICE.micros(80, 40)
        (call,) = calls(ledger)
        assert call["state"] == "settled"
        assert call["max_micros"] == MAX_MICROS
        assert call["provider_request_id"] == "req_fake"
        assert (call["prompt_tokens"], call["completion_tokens"]) == (80, 40)

    def test_a_call_that_would_cross_the_ceiling_is_refused_before_it_is_made(self, ledger):
        seed_spent(ledger, MONTHLY_CEILING_MICROS - MAX_MICROS + 1)
        endpoint = FakeEndpoint()
        with pytest.raises(AISpendRefused) as refused:
            metered(endpoint).chat.completions.create(**CHAT)
        assert refused.value.reason == CEILING
        assert refused.value.retry_after > 0
        assert endpoint.requests == []
        assert calls(ledger) == []
        row = month_row(ledger)
        assert (row["reserved_micros"], row["spent_micros"]) == (
            0,
            MONTHLY_CEILING_MICROS - MAX_MICROS + 1,
        )
        with ledger.cursor() as cur:
            cur.execute("SELECT purpose, refusals FROM ai_spend_refusals")
            assert cur.fetchall() == [{"purpose": "chat", "refusals": 1}]

    def test_a_call_that_exactly_fits_is_made(self, ledger):
        seed_spent(ledger, MONTHLY_CEILING_MICROS - MAX_MICROS)
        endpoint = FakeEndpoint()
        metered(endpoint).chat.completions.create(**CHAT)
        assert len(endpoint.requests) == 1

    def test_concurrent_reservations_never_pass_the_ceiling(self, ledger):
        room_for = 5
        seed_spent(ledger, MONTHLY_CEILING_MICROS - room_for * MAX_MICROS)
        threads_count = 16
        barrier = threading.Barrier(threads_count)
        outcomes: list[str] = []
        lock = threading.Lock()

        def attempt():
            barrier.wait()
            try:
                ai_ledger.reserve("chat", "groq", MODEL, MAX_MICROS)
                outcome = "reserved"
            except AISpendRefused as refusal:
                outcome = refusal.reason
            with lock:
                outcomes.append(outcome)

        threads = [threading.Thread(target=attempt) for _ in range(threads_count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert outcomes.count("reserved") == room_for
        assert outcomes.count(CEILING) == threads_count - room_for
        row = month_row(ledger)
        assert row["reserved_micros"] + row["spent_micros"] == MONTHLY_CEILING_MICROS

    def test_the_database_refuses_spend_above_the_ceiling(self, ledger):
        seed_spent(ledger, 0)
        with pytest.raises(psycopg2.errors.CheckViolation):
            with ledger.cursor() as cur:
                cur.execute(
                    "UPDATE ai_spend_months SET reserved_micros = 1, spent_micros = %s",
                    (MONTHLY_CEILING_MICROS,),
                )

    def test_no_month_may_raise_its_ceiling_above_ten_dollars(self, ledger):
        with pytest.raises(psycopg2.errors.CheckViolation):
            with ledger.cursor() as cur:
                cur.execute(
                    "INSERT INTO ai_spend_months (month, ceiling_micros) VALUES (%s, %s)",
                    (this_month(), MONTHLY_CEILING_MICROS + 1),
                )


@pytest.mark.integration
class TestAbandonedReservations:
    def test_a_young_open_reservation_is_left_counted_at_its_maximum(self, ledger):
        ai_ledger.reserve("chat", "groq", MODEL, MAX_MICROS)
        assert ai_ledger.sweep() == 0
        (call,) = calls(ledger)
        assert call["state"] == "reserved"
        assert month_row(ledger)["reserved_micros"] == MAX_MICROS

    def test_a_reconciled_call_never_goes_below_zero_or_above_its_maximum(self, ledger):
        call_id = ai_ledger.reserve("chat", "groq", MODEL, MAX_MICROS)
        ai_ledger.charge_max(call_id)
        record = {"request_id": str(call_id), "prompt_tokens": 10**9, "completion_tokens": 10**9}
        assert ai_ledger.reconcile([record]).reconciled == 1
        assert month_row(ledger)["spent_micros"] == MAX_MICROS

    def test_a_usage_record_matches_the_provider_request_id_too(self, ledger):
        call_id = ai_ledger.reserve("chat", "groq", MODEL, MAX_MICROS)
        ai_ledger.charge_max(call_id, "req_provider_42")
        record = {"request_id": "req_provider_42", "prompt_tokens": 10, "completion_tokens": 5}
        assert ai_ledger.reconcile([record]).reconciled == 1
        assert month_row(ledger)["spent_micros"] == PRICE.micros(10, 5)

    def test_the_kill_test(self, ledger):
        """Kill a process mid-call: its reservation is charged at its maximum, then reconciled."""
        server = socket.socket()
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        port = server.getsockname()[1]
        accepted: list[socket.socket] = []
        request_arrived = threading.Event()

        def hold_the_request_open():
            connection, _ = server.accept()
            accepted.append(connection)
            connection.recv(65536)
            request_arrived.set()

        threading.Thread(target=hold_the_request_open, daemon=True).start()
        caller = textwrap.dedent(
            f"""
            from rag.ai_ledger import MeteredGroq
            MeteredGroq("summary", timeout=60.0, retries=0).chat.completions.create(**{CHAT!r})
            """
        )
        env = {
            **os.environ,
            "GROQ_API_KEY": "gsk-kill-test",  # pragma: allowlist secret
            "GROQ_BASE_URL": f"http://127.0.0.1:{port}",
        }
        process = subprocess.Popen([sys.executable, "-c", caller], cwd=ROOT, env=env)
        try:
            assert request_arrived.wait(timeout=30), "the call never reached the provider"
            (call,) = calls(ledger)
            assert call["state"] == "reserved"
            assert month_row(ledger)["reserved_micros"] == call["max_micros"] == MAX_MICROS
            process.send_signal(signal.SIGKILL)
            process.wait(timeout=10)
        finally:
            if process.poll() is None:
                process.kill()
            for connection in accepted:
                connection.close()
            server.close()

        time.sleep(0.05)
        (call,) = calls(ledger)
        assert call["state"] == "reserved"
        assert month_row(ledger)["reserved_micros"] == MAX_MICROS

        assert ai_ledger.sweep(older_than_seconds=0) == 1
        (call,) = calls(ledger)
        assert call["state"] == "charged_max"
        assert call["settled_micros"] == MAX_MICROS
        row = month_row(ledger)
        assert (row["reserved_micros"], row["spent_micros"]) == (0, MAX_MICROS)

        usage_record = {
            "request_id": str(call["call_id"]),
            "prompt_tokens": 120,
            "completion_tokens": 40,
        }
        assert ai_ledger.reconcile([usage_record]).reconciled == 1
        (call,) = calls(ledger)
        assert call["state"] == "reconciled"
        assert call["settled_micros"] == PRICE.micros(120, 40)
        assert month_row(ledger)["spent_micros"] == PRICE.micros(120, 40)

        assert ai_ledger.reconcile([usage_record]).reconciled == 0
        assert month_row(ledger)["spent_micros"] == PRICE.micros(120, 40)


def remaining_budget(conn) -> int:
    row = month_row(conn)
    return row["ceiling_micros"] - row["reserved_micros"] - row["spent_micros"]


def charged_call(conn, request_id: str | None = None) -> str:
    call_id = ai_ledger.reserve("chat", "groq", MODEL, MAX_MICROS)
    ai_ledger.charge_max(call_id, request_id)
    return str(call_id)


INCOMPLETE_RECORDS = [
    {},
    {"prompt_tokens": None, "completion_tokens": None},
    {"prompt_tokens": 120},
    {"completion_tokens": 40},
    {"prompt_tokens": 120, "completion_tokens": None},
    {"prompt_tokens": -1, "completion_tokens": 40},
    {"prompt_tokens": 120, "completion_tokens": -1},
    {"prompt_tokens": "120", "completion_tokens": 40},
    {"prompt_tokens": 120.5, "completion_tokens": 40},
    {"prompt_tokens": True, "completion_tokens": 40},
]


@pytest.mark.integration
class TestReconciliationNeedsEvidence:
    def test_the_review_reproduction_no_longer_refunds(self, ledger):
        seed_spent(ledger, 11)
        call_id = charged_call(ledger)
        spent = month_row(ledger)["spent_micros"]
        assert spent == 11 + MAX_MICROS
        report = ai_ledger.reconcile([{"request_id": call_id}])
        assert (report.reconciled, report.rejected) == (0, 1)
        assert month_row(ledger)["spent_micros"] == spent

    @pytest.mark.parametrize("usage", INCOMPLETE_RECORDS)
    def test_an_incomplete_record_is_rejected_then_a_complete_one_reconciles_once(
        self, ledger, usage
    ):
        call_id = charged_call(ledger)
        budget = remaining_budget(ledger)

        report = ai_ledger.reconcile([{"request_id": call_id, **usage}])
        assert (report.reconciled, report.rejected) == (0, 1)
        assert remaining_budget(ledger) == budget
        (call,) = calls(ledger)
        assert (call["state"], call["settled_micros"]) == ("charged_max", MAX_MICROS)

        complete = {"request_id": call_id, "prompt_tokens": 120, "completion_tokens": 40}
        assert ai_ledger.reconcile([complete]).reconciled == 1
        assert month_row(ledger)["spent_micros"] == PRICE.micros(120, 40)
        second = ai_ledger.reconcile([complete])
        assert (second.reconciled, second.not_charged) == (0, 1)
        assert month_row(ledger)["spent_micros"] == PRICE.micros(120, 40)

    @pytest.mark.parametrize(
        "record",
        [
            {"prompt_tokens": 1, "completion_tokens": 1},
            {"request_id": "", "prompt_tokens": 1, "completion_tokens": 1},
            {"request_id": None, "prompt_tokens": 1, "completion_tokens": 1},
            {"request_id": 42, "prompt_tokens": 1, "completion_tokens": 1},
        ],
    )
    def test_a_record_without_a_request_id_is_rejected(self, ledger, record):
        charged_call(ledger)
        budget = remaining_budget(ledger)
        assert ai_ledger.reconcile([record]).rejected == 1
        assert remaining_budget(ledger) == budget

    def test_a_record_for_a_settled_call_changes_nothing(self, ledger):
        metered(FakeEndpoint(prompt_tokens=80, completion_tokens=40)).chat.completions.create(
            **CHAT
        )
        (call,) = calls(ledger)
        spent = month_row(ledger)["spent_micros"]
        record = {"request_id": str(call["call_id"]), "prompt_tokens": 0, "completion_tokens": 0}
        assert ai_ledger.reconcile([record]).not_charged == 1
        assert month_row(ledger)["spent_micros"] == spent

    def test_the_database_refuses_a_reconciled_call_without_its_counts(self, ledger):
        call_id = charged_call(ledger)
        with pytest.raises(psycopg2.errors.CheckViolation):
            with ledger.cursor() as cur:
                cur.execute(
                    "UPDATE ai_spend_calls SET state = 'reconciled' WHERE call_id = %s",
                    (call_id,),
                )

    def test_concurrent_reconciliations_of_one_call_refund_it_once(self, ledger):
        call_id = charged_call(ledger)
        complete = {"request_id": call_id, "prompt_tokens": 120, "completion_tokens": 40}
        workers = 8
        barrier = threading.Barrier(workers)
        reports = []
        lock = threading.Lock()

        def attempt():
            barrier.wait()
            report = ai_ledger.reconcile([complete])
            with lock:
                reports.append(report)

        threads = [threading.Thread(target=attempt) for _ in range(workers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert sum(report.reconciled for report in reports) == 1
        assert sum(report.not_charged for report in reports) == workers - 1
        assert month_row(ledger)["spent_micros"] == PRICE.micros(120, 40)

    def test_concurrent_calls_with_incomplete_usage_all_keep_their_maximum(self, ledger):
        workers = 8
        barrier = threading.Barrier(workers)
        errors = []

        class NoUsage(FakeEndpoint):
            def create(self, **request):
                barrier.wait()
                response = SimpleNamespace(id="chatcmpl-fake", usage=None, choices=[])
                return SimpleNamespace(headers={}, parse=lambda: response)

        def attempt():
            try:
                metered(NoUsage()).chat.completions.create(**CHAT)
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=attempt) for _ in range(workers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        assert errors == []
        row = month_row(ledger)
        assert (row["reserved_micros"], row["spent_micros"]) == (0, workers * MAX_MICROS)
        assert {call["state"] for call in calls(ledger)} == {"charged_max"}

        budget = remaining_budget(ledger)
        partial = [
            {"request_id": str(call["call_id"]), "prompt_tokens": 1} for call in calls(ledger)
        ]
        assert ai_ledger.reconcile(partial).rejected == workers
        assert remaining_budget(ledger) == budget


@pytest.mark.integration
def test_status_reports_the_month(ledger):
    endpoint = FakeEndpoint(prompt_tokens=10, completion_tokens=10)
    metered(endpoint).chat.completions.create(**CHAT)
    status = ai_ledger.month_status()
    assert status["ceiling_micros"] == MONTHLY_CEILING_MICROS
    assert status["spent_micros"] == PRICE.micros(10, 10)
    assert status["paid_calls"] == 1
    assert status["refusals"] == 0
