"""Full-text discovery through arXiv and Unpaywall."""

from __future__ import annotations

from paper_search.models import PaperRecord
from paper_search.providers.base import ApiProvider


class UnpaywallProvider(ApiProvider):
    name = "unpaywall"

    def locate(self, doi: str) -> PaperRecord | None:
        email = self.provider.options.get("email")
        data = self.get(doi, params={"email": email} if email else None)
        best = data.get("best_oa_location") or {}
        return PaperRecord(title=data.get("title") or doi, full_text_url=best.get("url_for_pdf") or best.get("url"), sources={self.name: data})


def arxiv_pdf_url(arxiv_id: str) -> str:
    return f"https://arxiv.org/pdf/{arxiv_id}.pdf"
