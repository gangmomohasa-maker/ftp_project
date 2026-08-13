"""Crossref DOI metadata completion provider."""

from __future__ import annotations

from paper_search.models import PaperRecord
from paper_search.providers.base import ApiProvider


class CrossrefProvider(ApiProvider):
    name = "crossref"

    def complete_by_title(self, title: str) -> PaperRecord | None:
        params = {"query.title": title, "rows": 1}
        if mailto := self.provider.options.get("mailto"):
            params["mailto"] = mailto
        items = self.get("works", params=params).get("message", {}).get("items", [])
        if not items:
            return None
        item = items[0]
        return PaperRecord(
            title=(item.get("title") or [title])[0],
            doi=item.get("DOI"),
            year=((item.get("published-print") or item.get("published-online") or {}).get("date-parts") or [[None]])[0][0],
            authors=[" ".join(filter(None, [a.get("given"), a.get("family")])) for a in item.get("author", [])],
            venue=(item.get("container-title") or [None])[0],
            sources={self.name: item},
        )
