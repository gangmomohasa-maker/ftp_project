"""Shared retrieval data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PaperRecord:
    """Normalized paper metadata aggregated from multiple academic APIs."""

    title: str
    doi: str | None = None
    year: int | None = None
    authors: list[str] = field(default_factory=list)
    abstract: str | None = None
    venue: str | None = None
    openalex_id: str | None = None
    arxiv_id: str | None = None
    openreview_id: str | None = None
    citation_count: int | None = None
    references: list[str] = field(default_factory=list)
    full_text_url: str | None = None
    code_repositories: list[str] = field(default_factory=list)
    sources: dict[str, Any] = field(default_factory=dict)

    def merge(self, other: "PaperRecord") -> "PaperRecord":
        for field_name in ("doi", "year", "abstract", "venue", "openalex_id", "arxiv_id", "openreview_id", "citation_count", "full_text_url"):
            if getattr(self, field_name) in (None, "") and getattr(other, field_name) not in (None, ""):
                setattr(self, field_name, getattr(other, field_name))
        self.authors = list(dict.fromkeys([*self.authors, *other.authors]))
        self.references = list(dict.fromkeys([*self.references, *other.references]))
        self.code_repositories = list(dict.fromkeys([*self.code_repositories, *other.code_repositories]))
        self.sources.update(other.sources)
        return self
