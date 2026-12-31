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
from scripts._http import DOWNLOAD_ATTEMPTS, connect_with_retry, download_with_retry

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
EXPORT = b"PK payload"


def _response(status_code: int) -> Mock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.headers = {}
    resp.raw = Mock()
    resp.raw.read1 = Mock(side_effect=[EXPORT, b""])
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
        assert mock_get.call_count == DOWNLOAD_ATTEMPTS

    def test_500_retries_then_raises_with_last_status(self):
        with patch("scripts._http.requests.get", return_value=_response(500)) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="last status: 500"):
                    download_with_retry("https://example.com/server-error.zip")
        assert mock_get.call_count == DOWNLOAD_ATTEMPTS

    def test_success_after_transient_failure(self):
        with patch(
            "scripts._http.requests.get",
            side_effect=[_response(500), _response(200)],
        ):
            with patch("scripts._http.time.sleep"):
                assert download_with_retry("https://example.com/ok.zip") == EXPORT

    def test_network_error_with_no_response_is_retried_not_raised_immediately(self):
        with patch(
            "scripts._http.requests.get",
            side_effect=requests.ConnectionError("connection refused"),
        ) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="Failed to download"):
                    download_with_retry("https://example.com/unreachable.zip")
        assert mock_get.call_count == DOWNLOAD_ATTEMPTS


MAINTENANCE_PAGE = (
    b'<!DOCTYPE html>\n<html lang="fr">\n<head>\n<title>Site en cours de maintenance</title>\n'
)


def _page(body: bytes = MAINTENANCE_PAGE) -> Mock:
    resp = _response(200)
    resp.raw.read1 = Mock(side_effect=[body, b""])
    return resp


class TestDownloadRefusesAWebPageForAnExport:
    """2026-12-30: the AN's maintenance page came with a 200 and was saved as the export."""

    def test_a_maintenance_page_is_retried_then_named_in_the_error(self):
        pages = [_page() for _ in range(DOWNLOAD_ATTEMPTS)]
        with patch("scripts._http.requests.get", side_effect=pages) as mock_get:
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="Site en cours de maintenance"):
                    download_with_retry("https://example.com/export.zip")
        assert mock_get.call_count == DOWNLOAD_ATTEMPTS

    def test_the_export_is_returned_once_maintenance_ends(self):
        with patch("scripts._http.requests.get", side_effect=[_page(), _response(200)]):
            with patch("scripts._http.time.sleep"):
                assert download_with_retry("https://example.com/export.zip") == EXPORT

    @pytest.mark.parametrize(
        "body",
        [
            b"\xef\xbb\xbf" + MAINTENANCE_PAGE,
            b"<!-- down -->" + MAINTENANCE_PAGE,
            b'<?xml version="1.0"?>' + MAINTENANCE_PAGE,
            b"Service unavailable",
            b"",
        ],
    )
    def test_no_other_body_passes_for_an_export(self, body):
        with patch("scripts._http.requests.get", side_effect=lambda *a, **k: _page(body)):
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match="instead of the export"):
                    download_with_retry("https://example.com/export.zip")

    def test_a_title_on_several_lines_is_reported_on_one(self):
        page = b"<html><title lang='fr'>Site en\n::warning::maintenance\n</title>"
        with patch("scripts._http.requests.get", side_effect=lambda *a, **k: _page(page)):
            with patch("scripts._http.time.sleep"):
                with pytest.raises(RuntimeError, match=r"\(Site en ::warning::maintenance\)"):
                    download_with_retry("https://example.com/export.zip")

    def test_a_page_asked_for_as_html_is_returned(self):
        with patch("scripts._http.requests.get", return_value=_page()):
            assert download_with_retry("https://example.com/text.html") == MAINTENANCE_PAGE


PAYLOAD = b"PK" + bytes(range(256)) * 1024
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
        if ending == "drip headers":
            while not server.released.wait(0.02):
                try:
                    self.wfile.write(b"H")
                except OSError:
                    return
            return
        if start >= len(PAYLOAD):
            self.send_error(416)
            return
        end = start + 1024 if ending == "short range" and start else len(PAYLOAD)
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(end - start))
        if start:
            self.send_header("Content-Range", f"bytes {start}-{end - 1}/{len(PAYLOAD)}")
        if server.resumable:
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("ETag", etag)
        self.end_headers()
        if ending == "whole":
            self.wfile.write(PAYLOAD[start:])
            return
        if ending == "short range" and start:
            self.wfile.write(PAYLOAD[start:end])
            return
        if ending == "pause before the end":
            self.wfile.write(PAYLOAD[start:-16])
            self.wfile.flush()
            server.released.wait(0.25)
            self.wfile.write(PAYLOAD[-16:])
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

    def test_a_pause_before_the_last_bytes_does_not_fail_a_complete_file(
        self, an_server, monkeypatch
    ):
        monkeypatch.setattr(_http, "MIN_BYTES_PER_S", 10 * len(PAYLOAD))
        server, url = an_server(["pause before the end"])
        assert download_with_retry(url) == PAYLOAD
        assert server.ranges == [None]

    def test_a_range_shorter_than_asked_is_continued_not_returned(self, an_server):
        server, url = an_server(["cut", "short range", "whole"])
        assert download_with_retry(url) == PAYLOAD
        starts = [int(r.removeprefix("bytes=").rstrip("-")) for r in server.ranges[1:]]
        assert starts[1] == starts[0] + 1024

    def test_a_file_that_always_ends_early_is_never_returned(self, an_server):
        _, url = an_server(["cut"], resumable=False)
        with pytest.raises(RuntimeError, match=f"after {DOWNLOAD_ATTEMPTS} attempts"):
            download_with_retry(url)

    @pytest.mark.parametrize("ending", ["trickle", "drip headers"])
    def test_the_deadline_interrupts_a_connection_that_never_goes_quiet(
        self, an_server, monkeypatch, ending
    ):
        monkeypatch.setattr(_http, "SPEED_WINDOW_S", 60)
        _, url = an_server([ending])
        started = time.monotonic()
        with pytest.raises(RuntimeError, match="within 1s"):
            download_with_retry(url, deadline_s=1)
        assert time.monotonic() - started < 2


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
