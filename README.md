# Academic Paper Information Retrieval Engine

A modular academic literature retrieval engine. OpenAlex is used as the primary index, while provider modules enrich records with DOI metadata, preprint/conference metadata, citations, references, full-text links, author context, and code repositories.

## Retrieval pipeline

```text
OpenAlex primary search
├─ Crossref DOI metadata completion
├─ arXiv/OpenReview-ready preprint and submission extension points
├─ Semantic Scholar references and citation counts
├─ Full text: arXiv direct PDF, then Unpaywall OA location
├─ Author profiles: OpenAlex author endpoint and scholar-plugin extension point
└─ Code: GitHub Search API and future full-text "Code availability" extraction
```

## Configuration

All runtime settings are externalized in JSON. Copy the example before use:

```bash
cp config/settings.example.json config/settings.json
```

Set optional API tokens through environment variables referenced in the JSON, for example `SEMANTIC_SCHOLAR_API_KEY` and `GITHUB_TOKEN`.

## Usage

```bash
python -m paper_search.cli "graph neural networks" --settings config/settings.json --limit 5
```

or after installation:

```bash
paper-search "graph neural networks" --settings config/settings.json --limit 5
```
