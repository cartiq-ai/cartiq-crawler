# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- Response decode failures during a crawl record a `failed` crawl log with the HTTP status instead of leaving the URL stuck in `processing`.
- Gzipped sitemaps served as XML are decompressed even when the URL has a query string.
- Error responses are recorded as `failed` (and `410 Gone` as `not_found`) instead of `done` (#54).
- URLs are recrawled after `url_frequency` seconds on SQLite as well as PostgreSQL (#48).
- `GET /domain/{domain}` returns the domain and its settings instead of a 500 error (#47).
- New domains seed every `Sitemap:` listed in robots.txt, not just the first (#59).
- URL listings are ordered by ID for stable pagination, and existing domains return empty lists for empty pages; only unknown domains return 404 (#55, #56).
- Domain names with an upper-case scheme, leading spaces before the scheme, or a trailing dot are accepted (#57).

CartIQ Crawler has no tagged releases yet.

### Added

- CI validates each domain JSON fixture and reports the filename on failure (#60).
- Sitemap-driven URL discovery, page classification and product data extraction with local GGUF models (llama-cpp-python).
- FastAPI service with a FastWorker task queue and Redis, plus per-domain leaky-bucket rate limiting.
- Liveness and readiness probes (#43).
- Logging is configured once, honours `LOG_LEVEL` and supports a JSON format (#41).
- Unit test suite and CI; Dependabot version updates.

### Changed

- Models use Pydantic v2 `field_validator` and `ConfigDict` (#58).
- `parse_sitemap` looks up existing URLs in batches and reports `urls_new` (#61).
- FastWorker is installed from PyPI; deploy-specific files were removed for open source.
- The Docker image is built on Python 3.12, as `pyproject.toml` requires (#30).
- Domains with multi-label names are accepted.

### Fixed

- Pages in non-UTF-8 encodings are decoded with their declared charset instead of failing the crawl (#52).
- Gzipped sitemaps (`.xml.gz`) are crawled instead of failing with `AttributeError` (#51).
- Crawl logs store a stable SHA-256 `content_hash` instead of Python's per-process `hash()` (#49).
- Sitemap entries with a missing or blank `<loc>` are skipped (#34).
- Rate limiter JSON bucket handling (#32).

### Security

- Crawl destinations are validated before they are fetched (#1).
- Locked dependencies refreshed (#16).

[Unreleased]: https://github.com/cartiq-ai/cartiq-crawler/commits/main
