"""
Tests for the retry helpers in scripts/_http.py.

download_with_retry (MON-222): permanent 4xx errors must not be retried, and the
final RuntimeError must carry the last HTTP status code instead of a bare
"Failed to download".

connect_with_retry (MON-255): transient proxy drops must be absorbed, and every
ingest script must go through the helper rather than psycopg2.connect directly.
"""

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import psycopg2
import pytest
import requests

from scripts import _http
from scripts._http import connect_with_retry, download_with_retry

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _response(status_code: int) -> Mock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.headers = {}
    resp.iter_content = Mock(return_value=iter([b"payload"]))
    resp.__enter__ = Mock(return_value=resp)
    resp.__exit__ = Mock(return_value=None)
    if status_code >= 400:
        error = requests.HTTPError(f"{status_code} error")
        error.response = resp
        resp.raise_for_status = Mock(side_effect=error)
    else:
        resp.raise_for_status = Mock()
    return resp


class TestDownloadWithRetryPermanentErrors:
    def test_404_raises_immediately_without_retrying(self):
        with patch("scripts._http.requests.get", return_value=_response(404)) as mock_get:
            with pytest.raises(RuntimeError, match="HTTP 404"):
                download_with_retry("https://example.com/missing.zip")
        assert mock_get.call_count == 1

    def test_403_raises_immediately_without_retrying(self):
        with patch("scripts._http.requests.get", return_value=_response(403)) as mock_get:
            with pytest.raises(RuntimeError, match="HTTP 403"):
                download_with_retry("https://example.com/forbidden.zip")
        assert mock_get.call_count == 1


class TestDownloadWithRetryTransientErrors:
    def test_429_retries_then_raises_with_last_status(self):
        with patch("scripts._http.requests.get", return_value=_response(429)) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="last status: 429"):
                    download_with_retry("https://example.com/rate-limited.zip")
        assert mock_get.call_count == 5

    def test_500_retries_then_raises_with_last_status(self):
        with patch("scripts._http.requests.get", return_value=_response(500)) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="last status: 500"):
                    download_with_retry("https://example.com/server-error.zip")
        assert mock_get.call_count == 5

    def test_success_after_transient_failure(self):
        with patch(
            "scripts._http.requests.get",
            side_effect=[_response(500), _response(200)],
        ):
            with patch("scripts._http.time.sleep"):
                assert download_with_retry("https://example.com/ok.zip") == b"payload"

    def test_network_error_with_no_response_is_retried_not_raised_immediately(self):
        with patch(
            "scripts._http.requests.get",
            side_effect=requests.ConnectionError("connection refused"),
        ) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="Failed to download"):
                    download_with_retry("https://example.com/unreachable.zip")
        assert mock_get.call_count == 5


PAYLOAD = bytes(range(256)) * 1024
HALF = len(PAYLOAD) // 2


class _AnServer(ThreadingHTTPServer):
    """A local stand-in for the AN server; `plan` says how each request ends."""

    daemon_threads = True

    def __init__(self, plan: list[str], resumable: bool = True, etags: list[str] | None = None):
        super().__init__(("127.0.0.1", 0), _AnHandler)
        self.plan = plan
        self.resumable = resumable
        self.etags = etags or ['"v1"']
        self.ranges: list[str | None] = []
        self.released = threading.Event()


class _AnHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        return None

    def do_GET(self):
        server = self.server
        turn = len(server.ranges)
        server.ranges.append(self.headers.get("Range"))
        ending = server.plan[min(turn, len(server.plan) - 1)]
        etag = server.etags[min(turn, len(server.etags) - 1)]
        start = 0
        if self.headers.get("Range") and self.headers.get("If-Range") == etag:
            start = int(self.headers["Range"].removeprefix("bytes=").rstrip("-"))
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(len(PAYLOAD) - start))
        if start:
            self.send_header("Content-Range", f"bytes {start}-{len(PAYLOAD) - 1}/{len(PAYLOAD)}")
        if server.resumable:
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("ETag", etag)
        self.end_headers()
        if ending == "whole":
            self.wfile.write(PAYLOAD[start:])
            return
        sent = max(start, HALF)
        self.wfile.write(PAYLOAD[start:sent])
        self.wfile.flush()
        while ending == "trickle" and not server.released.wait(0.02) and sent < len(PAYLOAD):
            try:
                self.wfile.write(PAYLOAD[sent : sent + 16])
            except OSError:
                return
            sent += 16
        if ending == "stall":
            server.released.wait(10)


@pytest.fixture
def an_server(monkeypatch):
    monkeypatch.setattr(_http, "IDLE_TIMEOUT_S", 0.3)
    monkeypatch.setattr(_http, "SPEED_WINDOW_S", 0.2)
    monkeypatch.setattr(_http, "CHUNK_BYTES", 16)
    monkeypatch.setattr(_http, "BACKOFF_BASE", 0.01)
    servers = []

    def start(*args, **kwargs) -> tuple[_AnServer, str]:
        server = _AnServer(*args, **kwargs)
        threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        servers.append(server)
        return server, f"http://127.0.0.1:{server.server_port}/export.zip"

    yield start
    for server in servers:
        server.released.set()
        server.shutdown()
        server.server_close()


class TestDownloadResumesAStalledTransfer:
    """2026-12-25: stalled AN connections were waited on, then restarted from zero."""

    @pytest.mark.parametrize("ending", ["cut", "stall", "trickle"])
    def test_the_next_connection_continues_where_the_last_one_stopped(self, an_server, ending):
        server, url = an_server([ending, "whole"])
        assert download_with_retry(url) == PAYLOAD
        first, second = server.ranges
        assert first is None
        assert int(second.removeprefix("bytes=").rstrip("-")) >= HALF

    def test_a_file_replaced_mid_download_is_read_again_from_the_start(self, an_server):
        server, url = an_server(["cut", "whole"], etags=['"v1"', '"v2"'])
        assert download_with_retry(url) == PAYLOAD
        assert server.ranges[1] is not None

    def test_a_server_without_ranges_is_read_again_from_the_start(self, an_server):
        server, url = an_server(["cut", "whole"], resumable=False)
        assert download_with_retry(url) == PAYLOAD
        assert server.ranges == [None, None]

    def test_the_deadline_ends_a_download_that_never_finishes(self, an_server):
        _, url = an_server(["trickle"])
        started = time.monotonic()
        with pytest.raises(RuntimeError, match="within 1s"):
            download_with_retry(url, deadline_s=1)
        assert time.monotonic() - started < 3


class TestConnectWithRetry:
    """connect_with_retry is what absorbs a PgBouncer drop mid-run (MON-255)."""

    def test_retries_operational_errors_then_raises(self):
        with patch(
            "scripts._http.psycopg2.connect",
            side_effect=psycopg2.OperationalError("server closed the connection"),
        ) as mock_connect:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="Could not connect to DB"):
                    connect_with_retry("postgresql://x/y")
        assert mock_connect.call_count == 5

    def test_succeeds_after_a_transient_drop(self):
        conn = Mock()
        with patch(
            "scripts._http.psycopg2.connect",
            side_effect=[psycopg2.OperationalError("proxy drop"), conn],
        ):
            with patch("scripts._http.time.sleep"):
                assert connect_with_retry("postgresql://x/y") is conn


class TestIngestScriptsUseConnectWithRetry:
    """Drift guard (MON-255).

    ingest_deputies and ingest_votes are `critical=True` steps in
    run_ingestion_prod.py - their failure aborts the whole daily run, including
    the RAG rebuild, dbt and the monitoring probes downstream. They connected
    with a bare psycopg2.connect() while the two *tolerated* steps retried, so a
    single 06:00 UTC proxy reset took the pipeline down. Assert on the source so
    the next ingest script cannot quietly reintroduce the unprotected connect.
    """

    INGEST_MODULES = [
        "ingest_deputies.py",
        "ingest_votes.py",
        "ingest_positions.py",
        "ingest_agenda.py",
        "ingest_dossiers.py",
        "ingest_amendments.py",
        "ingest_articles.py",
        "ingest_bills.py",
    ]

    @pytest.mark.parametrize("module", INGEST_MODULES)
    def test_no_bare_psycopg2_connect(self, module):
        source = (SCRIPTS_DIR / module).read_text(encoding="utf-8")
        assert "psycopg2.connect(" not in source, (
            f"{module} opens a connection without retry - use connect_with_retry() "
            "from scripts._http so a transient proxy drop does not abort ingestion."
        )

    @pytest.mark.parametrize("module", INGEST_MODULES)
    def test_imports_connect_with_retry(self, module):
        source = (SCRIPTS_DIR / module).read_text(encoding="utf-8")
        assert "connect_with_retry" in source, f"{module} does not use connect_with_retry"
