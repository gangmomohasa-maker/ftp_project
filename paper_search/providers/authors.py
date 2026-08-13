"""Author profile provider using OpenAlex author endpoints."""

from __future__ import annotations

from paper_search.providers.base import ApiProvider


class OpenAlexAuthorProvider(ApiProvider):
    name = "openalex_author"

    def search(self, author_name: str, limit: int = 5) -> list[dict]:
        data = self.get("authors", params={"search": author_name, "per-page": limit})
        return data.get("results", [])
