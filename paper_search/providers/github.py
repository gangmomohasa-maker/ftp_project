"""GitHub code availability provider."""

from __future__ import annotations

from paper_search.providers.base import ApiProvider


class GitHubProvider(ApiProvider):
    name = "github"

    def search_repositories(self, query: str, limit: int = 5) -> list[str]:
        headers = {"Accept": "application/vnd.github+json"}
        if token := self.env_option("token_env"):
            headers["Authorization"] = f"Bearer {token}"
        data = self.get("search/repositories", params={"q": query, "per_page": limit}, headers=headers)
        return [item["html_url"] for item in data.get("items", []) if item.get("html_url")]
