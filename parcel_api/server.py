"""The HTTP layer: POST /quotes, on the standard library server."""

import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from parcel_api.pricing import MAX_WEIGHT_KG, Quote, QuoteRequest

type Quoter = Callable[[QuoteRequest], Quote]


class InvalidRequestError(ValueError):
    """The request body is not a valid quote request."""


def parse_request(body: bytes) -> QuoteRequest:
    """Validate the known fields. Unknown fields are ignored, as in many APIs."""
    try:
        data = json.loads(body)
    except ValueError as error:
        raise InvalidRequestError("body must be valid JSON") from error
    if not isinstance(data, dict):
        raise InvalidRequestError("body must be a JSON object")

    zone = data.get("zone")
    if zone not in ("domestic", "europe"):
        raise InvalidRequestError("zone must be 'domestic' or 'europe'")

    service = data.get("service", "standard")
    if service not in ("standard", "express"):
        raise InvalidRequestError("service must be 'standard' or 'express'")

    weight = data.get("weight_kg")
    if (
        not isinstance(weight, int | float)
        or isinstance(weight, bool)
        or not 0 < weight <= MAX_WEIGHT_KG
    ):
        raise InvalidRequestError(
            f"weight_kg must be above 0 and at most {MAX_WEIGHT_KG}"
        )

    return QuoteRequest(zone=zone, weight_kg=weight, service=service)


def _handler_for(quoter: Quoter) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if self.path != "/quotes":
                self._reply(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return
            try:
                request = parse_request(body)
            except InvalidRequestError as error:
                self._reply(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": str(error)})
                return
            self._reply(HTTPStatus.CREATED, asdict(quoter(request)))

        def _reply(self, status: HTTPStatus, payload: dict[str, object]) -> None:
            body = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_: object) -> None:
            """Keep test output free of access logs."""

    return Handler


@contextmanager
def running_server(quoter: Quoter) -> Iterator[str]:
    """Serve on a free local port and yield the base URL."""
    with ThreadingHTTPServer(("127.0.0.1", 0), _handler_for(quoter)) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()
