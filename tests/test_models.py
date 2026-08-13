from paper_search.models import PaperRecord


def test_merge_keeps_existing_and_deduplicates_lists():
    base = PaperRecord(title="A", doi="10/example", authors=["Ada"], references=["R1"])
    other = PaperRecord(title="A", doi="10/other", authors=["Ada", "Grace"], references=["R1", "R2"], citation_count=3)

    base.merge(other)

    assert base.doi == "10/example"
    assert base.authors == ["Ada", "Grace"]
    assert base.references == ["R1", "R2"]
    assert base.citation_count == 3
