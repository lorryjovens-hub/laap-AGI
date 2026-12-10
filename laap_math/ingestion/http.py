"""Production HTTP ingestion primitives."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
import json, time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

@dataclass(frozen=True)
class HttpResponse:
    url: str
    status: int
    headers: dict[str, str]
    body: bytes
    elapsed_ms: int
    @property
    def body_sha256(self) -> str:
        return sha256(self.body).hexdigest()

class HttpClient:
    def __init__(self, user_agent: str = "LAAP-Math-Research-OS/1.0",
                 timeout: float = 30.0, retries: int = 3, min_interval: float = 0.25) -> None:
        self.user_agent, self.timeout, self.retries, self.min_interval = user_agent, timeout, retries, min_interval
        self._last_request = 0.0

    def get(self, url: str, headers: dict[str, str] | None = None) -> HttpResponse:
        delay = 1.0
        for attempt in range(self.retries + 1):
            wait = self.min_interval - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            req = Request(url, headers={"User-Agent": self.user_agent, **(headers or {})}, method="GET")
            started = time.monotonic()
            try:
                with urlopen(req, timeout=self.timeout) as r:
                    body = r.read()
                    self._last_request = time.monotonic()
                    return HttpResponse(url, int(r.status), dict(r.headers.items()), body,
                                        int((time.monotonic()-started)*1000))
            except HTTPError as exc:
                self._last_request = time.monotonic()
                if exc.code in (429, 500, 502, 503, 504) and attempt < self.retries:
                    retry_after = exc.headers.get("Retry-After")
                    time.sleep(float(retry_after) if retry_after and retry_after.isdigit() else delay)
                    delay *= 2
                    continue
                raise
            except URLError:
                if attempt >= self.retries:
                    raise
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("unreachable")

def json_body(response: HttpResponse) -> object:
    return json.loads(response.body.decode("utf-8"))
