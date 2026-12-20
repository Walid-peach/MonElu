"""What a visitor sends stays out of logs and Sentry (docs/app-store/app-privacy.md).

A question, a claim, quiz answers, a location or the followed deputies must not
reach the Railway logs or a Sentry event: /confidentialite and the iPhone app's
privacy manifest both say so.
"""

import logging
from unittest.mock import patch

import pytest

from api.main import (
    _drop_private_request_data,
    _drop_private_span_attributes,
    _DropQueryString,
)

TYPED_TEXT = "ma question très personnelle"


def test_sentry_event_keeps_method_and_path_only():
    event = {
        "request": {
            "method": "GET",
            "url": "https://api.example/feed?deputies=PA1&theme=sante",
            "query_string": "deputies=PA1&theme=sante",
            "data": {"question": TYPED_TEXT},
            "cookies": {"a": "b"},
        }
    }
    request = _drop_private_request_data(event, None)["request"]
    assert request == {"method": "GET", "url": "https://api.example/feed"}


def test_sentry_event_without_request_is_untouched():
    event = {"message": "boom"}
    assert _drop_private_request_data(event, None) == {"message": "boom"}


def test_sentry_span_keeps_method_and_path_only():
    span = {
        "name": "GET /feed",
        "attributes": {
            "http.request.method": "GET",
            "url.path": "/feed",
            "url.full": "https://api.example/feed?deputies=PA1&theme=sante",
            "http.query": "deputies=PA1&theme=sante",
            "url.query": "deputies=PA1",
            "http.request.body.data": TYPED_TEXT,
            "http.request.header.cookie": ["a=b"],
            "client.address": "1.2.3.4",
            "user.ip_address": "1.2.3.4",
        },
    }
    attributes = _drop_private_span_attributes(span, {})["attributes"]
    assert attributes == {
        "http.request.method": "GET",
        "url.path": "/feed",
        "url.full": "https://api.example/feed",
    }


def test_sentry_span_without_attributes_is_untouched():
    assert _drop_private_span_attributes({"name": "x"}, {}) == {"name": "x"}


def test_sentry_sdk_reads_no_body_no_locals_and_no_pii():
    import sentry_sdk

    options = sentry_sdk.get_client().options
    assert options["max_request_body_size"] == "never"
    assert options["before_send"] is _drop_private_request_data
    assert options["before_send_span"] is _drop_private_span_attributes
    collection = options["data_collection"]
    assert collection["http_bodies"] == []
    assert collection["stack_frame_variables"] is False
    assert collection["user_info"] is False
    assert collection["cookies"]["mode"] == "off"
    assert collection["url_query_params"]["mode"] == "off"
    assert collection["gen_ai"] == {"inputs": False, "outputs": False}
    assert collection["database_query_data"] is False


@pytest.mark.parametrize("header", ["x-forwarded-for", "x-real-ip", "remote-addr", "via"])
def test_sentry_sdk_filters_ip_headers(header):
    import sentry_sdk
    from sentry_sdk.data_collection import _apply_key_value_collection_filtering

    behaviour = sentry_sdk.get_client().options["data_collection"]["http_headers"]["request"]
    filtered = _apply_key_value_collection_filtering({header: "1.2.3.4"}, behaviour)
    assert filtered[header] != "1.2.3.4"


def _access_record(path: str) -> logging.LogRecord:
    return logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        0,
        '%s - "%s %s HTTP/%s" %d',
        ("1.2.3.4:5678", "GET", path, "1.1", 200),
        None,
    )


def test_access_log_drops_the_query_string():
    record = _access_record("/feed?deputies=PA1&deputies=PA2&theme=sante")
    assert _DropQueryString().filter(record) is True
    assert record.getMessage() == '1.2.3.4:5678 - "GET /feed HTTP/1.1" 200'


def test_access_log_filter_is_installed():
    filters = logging.getLogger("uvicorn.access").filters
    assert any(isinstance(f, _DropQueryString) for f in filters)


def test_access_log_filter_leaves_other_records_alone():
    record = logging.LogRecord("uvicorn.access", logging.INFO, __file__, 0, "plain", None, None)
    assert _DropQueryString().filter(record) is True
    assert record.getMessage() == "plain"


@pytest.mark.parametrize(
    ("path", "target", "payload"),
    [
        ("/search/", "api.routers.search.ask", {"question": TYPED_TEXT}),
        ("/verify/", "api.routers.verify.verify_claim", {"claim": TYPED_TEXT}),
    ],
)
def test_pipeline_error_log_does_not_name_the_text(client, caplog, path, target, payload):
    with patch(target, side_effect=RuntimeError("pipeline down")):
        with caplog.at_level(logging.ERROR):
            resp = client.post(path, json=payload)
    assert resp.status_code == 500
    assert caplog.records, "the error is still logged"
    for record in caplog.records:
        assert TYPED_TEXT not in record.getMessage()


def test_sentry_envelopes_exclude_private_request_data():
    import httpx
    import sentry_sdk
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sentry_sdk.transport import Transport

    envelopes = []
    attached_body = "privateAttachedBody"
    attached_query = "q=privateAttachedQuery"

    class Capture(Transport):
        def capture_envelope(self, envelope):
            envelopes.append(envelope)

    app = FastAPI()

    def attach_request_data(event, hint):
        event.setdefault("request", {})["data"] = {"question": attached_body}
        return event

    @app.post("/boom")
    async def boom(payload: dict):
        raise RuntimeError("synthetic failure")

    @app.get("/out")
    async def outbound():
        sentry_sdk.get_current_span().set_attribute("http.query", attached_query)
        transport = httpx.MockTransport(lambda request: httpx.Response(200))
        async with httpx.AsyncClient(transport=transport) as client:
            await client.get("https://example.invalid/lookup?q=privateOutbound")

    options = sentry_sdk.get_client().options
    sdk = sentry_sdk.Client(
        dsn="https://public@example.invalid/1",
        transport=Capture(),
        traces_sample_rate=1.0,
        **{
            key: options[key]
            for key in (
                "data_collection",
                "max_request_body_size",
                "before_send",
                "before_send_span",
            )
        },
    )
    with sentry_sdk.isolation_scope() as scope:
        scope.set_client(sdk)
        scope.add_event_processor(attach_request_data)
        try:
            with TestClient(app, raise_server_exceptions=False) as client:
                response = client.post(
                    "/boom?deputies=privateError",
                    json={"question": "privateQuestion"},
                    headers={"X-Forwarded-For": "192.0.2.42", "Cookie": "a=privateCookie"},
                )
                assert response.status_code == 500
                assert client.get("/out?deputies=privateInbound").status_code == 200
        finally:
            sdk.close()

    items = [item for envelope in envelopes for item in envelope.items]
    (event,) = [item.get_event() for item in items if item.type == "event"]
    request = event["request"]
    assert request["method"] == "POST"
    assert request["url"] == "http://testserver/boom"
    assert not {"data", "cookies", "query_string"}.intersection(request)
    headers = {key.lower(): value for key, value in request["headers"].items()}
    assert headers["x-forwarded-for"] == headers["cookie"] == "[Filtered]"
    frames = event["exception"]["values"][-1]["stacktrace"]["frames"]
    assert frames and all("vars" not in frame for frame in frames)

    spans = [span for item in items if item.type == "span" for span in item.payload.json["items"]]
    assert {"/out", "GET https://example.invalid/lookup"} <= {span["name"] for span in spans}
    wire = b"".join(envelope.serialize() for envelope in envelopes)
    for value in (
        b"privateError",
        b"privateQuestion",
        b"privateCookie",
        b"192.0.2.42",
        b"privateInbound",
        b"privateOutbound",
        b"privateAttachedBody",
        b"privateAttachedQuery",
    ):
        assert value not in wire
