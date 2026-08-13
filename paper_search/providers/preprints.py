"""Preprint and submission metadata providers."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import httpx

from paper_search.models import PaperRecord
from paper_search.providers.base import ApiProvider


class ArxivProvider(ApiProvider):
    name = "arxiv"

    def search(self, title: str, limit: int = 1) -> list[PaperRecord]:
        params = {"search_query": f'ti:"{title}"', "start": 0, "max_results": limit}
        with httpx.Client(timeout=self.timeout, headers=self.headers, follow_redirects=True) as client:
            response = client.get(self.provider.base_url, params=params)
            response.raise_for_status()
        root = ET.fromstring(response.text)
        namespace = {"atom": "http://www.w3.org/2005/Atom"}
        records: list[PaperRecord] = []
        for entry in root.findall("atom:entry", namespace):
            arxiv_url = entry.findtext("atom:id", default="", namespaces=namespace)
            arxiv_id = arxiv_url.rstrip("/").split("/")[-1]
            records.append(
                PaperRecord(
                    title=(entry.findtext("atom:title", default=title, namespaces=namespace) or title).strip(),
                    abstract=(entry.findtext("atom:summary", default="", namespaces=namespace) or None),
                    arxiv_id=arxiv_id or None,
                    full_text_url=f"https://arxiv.org/pdf/{arxiv_id}.pdf" if arxiv_id else None,
                    sources={self.name: {"id": arxiv_url}},
                )
            )
        return records


class OpenReviewProvider(ApiProvider):
    name = "openreview"

    def search(self, title: str, limit: int = 1) -> list[PaperRecord]:
        data = self.get("notes/search", params={"term": title, "limit": limit})
        notes = data.get("notes", []) or data.get("results", [])
        records: list[PaperRecord] = []
        for note in notes:
            content = note.get("content", {})
            record_title = _value(content.get("title")) or title
            records.append(
                PaperRecord(
                    title=record_title,
                    abstract=_value(content.get("abstract")),
                    openreview_id=note.get("id"),
                    sources={self.name: note},
                )
            )
        return records


def _value(value: object) -> str | None:
    if isinstance(value, dict):
        inner = value.get("value")
        return str(inner) if inner else None
    return str(value) if value else None
