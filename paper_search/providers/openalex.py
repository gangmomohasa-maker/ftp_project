"""OpenAlex primary indexing provider."""

from __future__ import annotations

from paper_search.models import PaperRecord
from paper_search.providers.base import ApiProvider


class OpenAlexProvider(ApiProvider):
    name = "openalex"

    def search(self, query: str, limit: int) -> list[PaperRecord]:
        params = {"search": query, "per-page": limit}
        if mailto := self.provider.options.get("mailto"):
            params["mailto"] = mailto
        data = self.get("works", params=params)
        return [self._to_record(item) for item in data.get("results", [])]

    def _to_record(self, item: dict) -> PaperRecord:
        authors = [a.get("author", {}).get("display_name") for a in item.get("authorships", [])]
        return PaperRecord(
            title=item.get("title") or "Untitled",
            doi=(item.get("doi") or "").removeprefix("https://doi.org/") or None,
            year=item.get("publication_year"),
            authors=[a for a in authors if a],
            abstract=item.get("abstract_inverted_index") and self._restore_abstract(item["abstract_inverted_index"]),
            venue=(item.get("primary_location") or {}).get("source", {}).get("display_name"),
            openalex_id=item.get("id"),
            citation_count=item.get("cited_by_count"),
            full_text_url=((item.get("primary_location") or {}).get("landing_page_url")),
            sources={self.name: item},
        )

    @staticmethod
    def _restore_abstract(index: dict[str, list[int]]) -> str:
        words: list[str | None] = [None] * (max(position for positions in index.values() for position in positions) + 1)
        for word, positions in index.items():
            for position in positions:
                words[position] = word
        return " ".join(word for word in words if word)
