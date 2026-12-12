"""Transports for the Serval public API.

Three implementations of one tiny interface:

  MockTransport  serves the documented API shapes deterministically, no network. This is the only
                 path built and tested, because no Serval instance is available.
  LiveTransport  talks to https://public.api.serval.com with a bearer API key. Written to the
                 documented shapes but UNTESTED against a real tenant.

  request(method, path, params=None, json=None) -> Response

Response is a small dataclass: status (int), body (dict or list).
"""

from __future__ import annotations

import json as _json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any, Protocol


class ServalAPIError(Exception):
    """Raised when the API returns a non-2xx status."""

    def __init__(self, status: int, message: str, body: Any = None) -> None:
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.body = body


@dataclass(frozen=True)
class Response:
    status: int
    body: Any


class Transport(Protocol):
    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Response: ...


class LiveTransport:
    """Bearer-token transport against the real API. UNTESTED; no tenant available."""

    def __init__(self, api_key: str, base_url: str = "https://public.api.serval.com") -> None:
        if not api_key:
            raise ValueError("api_key is required for LiveTransport")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    def request(self, method, path, params=None, json=None):
        url = self._base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        data = _json.dumps(json).encode() if json is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self._api_key}")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:  # noqa: S310 - fixed https host
                payload = resp.read().decode() or "{}"
                return Response(resp.status, _json.loads(payload))
        except urllib.error.HTTPError as exc:
            payload = exc.read().decode() or "{}"
            try:
                body = _json.loads(payload)
            except _json.JSONDecodeError:
                body = {"raw": payload}
            raise ServalAPIError(exc.code, str(exc.reason), body) from exc

