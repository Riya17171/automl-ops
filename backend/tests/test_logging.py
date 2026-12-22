import json
import logging
import sys

import pytest

from app.core.logging import JsonFormatter, RequestIdFilter, request_id_var


class ListHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.addFilter(RequestIdFilter())
        self.records: list[logging.LogRecord] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(record)


@pytest.fixture
def request_log():
    handler = ListHandler()
    logger = logging.getLogger("app.request")
    logger.addHandler(handler)
    yield handler.records
    logger.removeHandler(handler)


def make_record(msg: str = "hello", **extra) -> logging.LogRecord:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, msg, (), None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_json_formatter_writes_one_json_object_with_extras():
    line = JsonFormatter().format(make_record(dataset_id=42, rows=1000))
    payload = json.loads(line)

    assert payload["message"] == "hello"
    assert payload["level"] == "info"
    assert payload["logger"] == "test"
    assert payload["dataset_id"] == 42
    assert payload["rows"] == 1000
    assert "ts" in payload
    assert "pathname" not in payload  # standard LogRecord fields are left out


def test_json_formatter_includes_exception():
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord("test", logging.ERROR, __file__, 1, "failed", (), sys.exc_info())

    payload = json.loads(JsonFormatter().format(record))

    assert "ValueError: boom" in payload["exc_info"]


def test_request_id_filter_uses_context_variable():
    token = request_id_var.set("abc123")
    try:
        record = make_record()
        RequestIdFilter().filter(record)
    finally:
        request_id_var.reset(token)

    assert record.request_id == "abc123"


def test_request_id_filter_defaults_to_dash_outside_requests():
    record = make_record()
    RequestIdFilter().filter(record)

    assert record.request_id == "-"


def test_response_gets_generated_request_id_and_request_is_logged(client, request_log):
    response = client.get("/health")

    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32

    (record,) = request_log
    assert record.request_id == request_id
    assert record.method == "GET"
    assert record.path == "/health"
    assert record.status == 200
    assert record.duration_ms >= 0


def test_valid_incoming_request_id_is_reused(client, request_log):
    response = client.get("/health", headers={"X-Request-ID": "trace-from-frontend.1"})

    assert response.headers["x-request-id"] == "trace-from-frontend.1"
    assert request_log[0].request_id == "trace-from-frontend.1"


def test_unsafe_incoming_request_id_is_replaced(client):
    response = client.get("/health", headers={"X-Request-ID": 'bad id"\ninjected'})

    assert response.headers["x-request-id"] != 'bad id"\ninjected'
    assert len(response.headers["x-request-id"]) == 32


def test_unknown_route_is_logged_with_its_status(client, request_log):
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert request_log[0].status == 404


def test_cors_allows_configured_frontend_origin(client):
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "x-request-id" in response.headers["access-control-expose-headers"].lower()
