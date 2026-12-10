"""Small provider-neutral observability contract; OpenTelemetry remains optional."""
from __future__ import annotations
from contextlib import contextmanager
from typing import Iterator
import logging

logger=logging.getLogger("laap.math")
@contextmanager
def research_span(name: str, run_id: str) -> Iterator[None]:
    logger.info("research_span.start", extra={"span":name,"run_id":run_id})
    try: yield
    finally: logger.info("research_span.end", extra={"span":name,"run_id":run_id})
