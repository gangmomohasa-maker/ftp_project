"""Base provider primitives."""

from __future__ import annotations

import os
from typing import Any

import httpx

from paper_search.settings import ProviderSettings, Settings


class ApiProvider:
    """Small HTTP wrapper shared by provider modules."""

    name: str

    def __init__(self, settings: Settings, provider: ProviderSettings) -> None:
        self.settings = settings
        self.provider = provider
        self.timeout = float(settings.http.get("timeout_seconds", 20))
        self.headers = {"User-Agent": settings.http.get("user_agent", "paper-search-engine/0.1")}

    @property
    def enabled(self) -> bool:
        return self.provider.enabled

    def env_option(self, option_name: str) -> str | None:
        env_name = self.provider.options.get(option_name)
        return os.getenv(env_name) if env_name else None

    def get(self, path: str = "", *, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None) -> dict[str, Any]:
        url = self.provider.base_url if not path else f"{self.provider.base_url}/{path.lstrip('/')}"
        merged_headers = {**self.headers, **(headers or {})}
        with httpx.Client(timeout=self.timeout, headers=merged_headers, follow_redirects=True) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            return response.json()
