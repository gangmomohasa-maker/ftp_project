"""Orchestration layer for academic paper retrieval."""

from __future__ import annotations

from paper_search.models import PaperRecord
from paper_search.providers.crossref import CrossrefProvider
from paper_search.providers.fulltext import UnpaywallProvider, arxiv_pdf_url
from paper_search.providers.github import GitHubProvider
from paper_search.providers.openalex import OpenAlexProvider
from paper_search.providers.semantic_scholar import SemanticScholarProvider
from paper_search.settings import Settings


class PaperSearchEngine:
    """Search and enrich papers using specialized API modules."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.openalex = OpenAlexProvider(settings, settings.provider("openalex"))
        self.crossref = CrossrefProvider(settings, settings.provider("crossref"))
        self.semantic_scholar = SemanticScholarProvider(settings, settings.provider("semantic_scholar"))
        self.unpaywall = UnpaywallProvider(settings, settings.provider("unpaywall"))
        self.github = GitHubProvider(settings, settings.provider("github"))

    def search(self, query: str, limit: int | None = None) -> list[PaperRecord]:
        """Run OpenAlex as the main index, then enrich each result from other APIs."""

        result_limit = limit or int(self.settings.search.get("default_limit", 10))
        records = self.openalex.search(query, result_limit) if self.openalex.enabled else []
        return [self.enrich(record) for record in records]

    def enrich(self, record: PaperRecord) -> PaperRecord:
        """Apply DOI, citation/reference, full-text, and code repository enrichment."""

        if self.crossref.enabled and not record.doi:
            completion = self.crossref.complete_by_title(record.title)
            if completion:
                record.merge(completion)

        if self.semantic_scholar.enabled:
            semantic = self.semantic_scholar.enrich(record)
            if semantic:
                record.merge(semantic)

        if record.arxiv_id and not record.full_text_url:
            record.full_text_url = arxiv_pdf_url(record.arxiv_id)
        elif self.unpaywall.enabled and record.doi and not record.full_text_url:
            oa = self.unpaywall.locate(record.doi)
            if oa:
                record.merge(oa)

        if self.github.enabled:
            record.code_repositories = self.github.search_repositories(f'"{record.title}" code', limit=3)

        return record
