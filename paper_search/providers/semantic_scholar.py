"""Semantic Scholar references and citation provider."""

from __future__ import annotations

from paper_search.models import PaperRecord
from paper_search.providers.base import ApiProvider


class SemanticScholarProvider(ApiProvider):
    name = "semantic_scholar"

    def enrich(self, record: PaperRecord) -> PaperRecord | None:
        paper_id = record.doi or record.title
        headers = {}
        if api_key := self.env_option("api_key_env"):
            headers["x-api-key"] = api_key
        data = self.get(f"paper/{paper_id}", params={"fields": "title,citationCount,references.title"}, headers=headers)
        return PaperRecord(
            title=data.get("title") or record.title,
            citation_count=data.get("citationCount"),
            references=[ref.get("title") for ref in data.get("references", []) if ref.get("title")],
            sources={self.name: data},
        )
