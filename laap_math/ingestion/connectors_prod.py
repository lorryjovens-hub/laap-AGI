"""Production public-source connectors."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
from typing import Iterable
from .base import SourceRecord
from .http import HttpClient, json_body

@dataclass
class HttpSourceConnector:
    source_id: str
    source_kind: str
    endpoint: str
    license: str | None = None
    parser_version: str = "1"
    client: HttpClient | None = None

    def fetch(self, cursor: str | None = None, limit: int = 100) -> Iterable[SourceRecord]:
        client = self.client or HttpClient()
        url = self.endpoint.format(cursor=cursor or "", limit=limit)
        response = client.get(url, headers={"Accept": "application/json"})
        payload = json_body(response)
        now = datetime.now(timezone.utc).isoformat()
        if isinstance(payload, dict) and isinstance(payload.get("results"), list):
            items = payload["results"][:limit]
        elif isinstance(payload, list):
            items = payload[:limit]
        else:
            items = [payload]
        for i, item in enumerate(items):
            external = str(item.get("id") if isinstance(item, dict) and item.get("id") is not None else i)
            yield SourceRecord(self.source_id, url, self.source_kind, external, "record",
                               item if isinstance(item, dict) else {"value": item},
                               self.license, now, self.parser_version)

@dataclass
class ArxivAtomConnector:
    source_id: str = "arxiv"
    source_kind: str = "scholarly_archive"
    endpoint: str = "https://export.arxiv.org/api/query?search_query=all:%7Bmath%7D&start={cursor}&max_results={limit}"
    license: str | None = "arXiv terms apply"
    client: HttpClient | None = None

    def fetch(self, cursor: str | None = None, limit: int = 100) -> Iterable[SourceRecord]:
        response = (self.client or HttpClient()).get(
            self.endpoint.format(cursor=int(cursor or 0), limit=limit),
            headers={"Accept": "application/atom+xml"})
        root = ET.fromstring(response.body)
        ns = {"a": "http://www.w3.org/2005/Atom"}
        now = datetime.now(timezone.utc).isoformat()
        for entry in root.findall("a:entry", ns):
            ident = entry.findtext("a:id", default="", namespaces=ns).strip()
            yield SourceRecord(self.source_id, ident, self.source_kind, ident, "paper",
                {"id": ident, "title": entry.findtext("a:title", "", ns),
                 "summary": entry.findtext("a:summary", "", ns),
                 "published": entry.findtext("a:published", "", ns),
                 "updated": entry.findtext("a:updated", "", ns),
                 "authors": [a.findtext("a:name", "", ns) for a in entry.findall("a:author", ns)]},
                self.license, now, "1")

@dataclass
class GithubJsonConnector:
    source_id: str
    owner: str
    repo: str
    path: str = ""
    ref: str = "HEAD"
    source_kind: str = "formal_repository"
    license: str | None = None
    client: HttpClient | None = None

    def fetch(self, cursor: str | None = None, limit: int = 100) -> Iterable[SourceRecord]:
        api = f"https://api.github.com/repos/{self.owner}/{self.repo}/contents/{self.path}?ref={self.ref}"
        response = (self.client or HttpClient()).get(api, headers={"Accept": "application/vnd.github+json"})
        data = json_body(response)
        if isinstance(data, dict):
            data = [data]
        now = datetime.now(timezone.utc).isoformat()
        for item in data[:limit]:
            yield SourceRecord(self.source_id, item.get("html_url", api), self.source_kind,
                item.get("sha", item.get("path", "")), "repository_file", item,
                self.license, now, "1")
