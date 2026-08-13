"""External JSON settings loader."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ProviderSettings:
    """Configuration for a single upstream API provider."""

    enabled: bool
    base_url: str
    options: dict[str, Any]


@dataclass(frozen=True)
class Settings:
    """Runtime settings loaded from a JSON file."""

    http: dict[str, Any]
    search: dict[str, Any]
    providers: dict[str, ProviderSettings]

    @classmethod
    def load(cls, path: str | Path) -> "Settings":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        providers = {
            name: ProviderSettings(
                enabled=bool(config.get("enabled", True)),
                base_url=str(config["base_url"]).rstrip("/"),
                options={key: value for key, value in config.items() if key not in {"enabled", "base_url"}},
            )
            for name, config in data.get("providers", {}).items()
        }
        return cls(http=data.get("http", {}), search=data.get("search", {}), providers=providers)

    def provider(self, name: str) -> ProviderSettings:
        try:
            return self.providers[name]
        except KeyError as exc:
            raise KeyError(f"Provider '{name}' is not configured") from exc
