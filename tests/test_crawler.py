from contextlib import asynccontextmanager

import pytest
from sqlalchemy import select

from database import AsyncSessionLocal
from models.crawl import URL, CrawlLog, CrawlStatus, URLType
from models.domain import Domain
from worker.functions import crawler as crawler_module


class _FakeRedis:
    async def get(self, _key):
        return None

    async def setex(self, _key, _ttl, _value):
        return None

    async def enqueue_job(self, *_args, **_kwargs):
        raise AssertionError("enqueue_job should not be called on a failed decode")


class _FakeResponse:
    def __init__(self, status: int, body: bytes, content_type: str):
        self.status = status
        self._body = body
        self.headers = {"content-type": content_type}

    async def read(self) -> bytes:
        return self._body


class _FakeSession:
    def __init__(self, response: _FakeResponse):
        self._response = response

    @asynccontextmanager
    async def get(self, _url: str):
        yield self._response


@pytest.mark.asyncio
async def test_decode_failure_marks_url_failed_and_allows_retry(monkeypatch):
    async with AsyncSessionLocal() as db:
        domain = Domain(
            domain="decode-fail.example",
            slug="decode-fail-example",
            is_active=True,
        )
        db.add(domain)
        await db.flush()
        url_row = URL(
            url="https://decode-fail.example/sitemap.xml.gz",
            url_type=URLType.SITEMAP,
            url_hash="decode-fail-hash-1",
            domain_id=domain.id,
        )
        db.add(url_row)
        await db.commit()
        url_id = url_row.id

    response = _FakeResponse(status=200, body=b"not-valid-gzip", content_type="application/gzip")

    @asynccontextmanager
    async def fake_public_session():
        yield _FakeSession(response)

    monkeypatch.setattr(crawler_module, "public_session", fake_public_session)

    result = await crawler_module.crawl_url({"redis": _FakeRedis()}, url_id, "")
    assert result is not None
    assert result["status"] == "error"

    async with AsyncSessionLocal() as db:
        refreshed = await db.get(URL, url_id)
        assert refreshed.last_crawl_status == CrawlStatus.FAILED
        assert refreshed.last_crawl_log_id is not None

        logs = (
            await db.execute(select(CrawlLog).where(CrawlLog.url_id == url_id))
        ).scalars().all()
        assert len(logs) == 1
        assert logs[0].status == CrawlStatus.FAILED
        assert logs[0].http_status == 200
        assert logs[0].id == refreshed.last_crawl_log_id

    # A subsequent response that decodes cleanly should be allowed to crawl again.
    response._body = b"<urlset/>"
    response.headers = {"content-type": "application/xml"}
    # Replace enqueue_job so retry completes cleanly.
    queued = []

    class _RetryRedis(_FakeRedis):
        async def enqueue_job(self, *args, **kwargs):
            queued.append((args, kwargs))

    retry_result = await crawler_module.crawl_url({"redis": _RetryRedis()}, url_id, "")
    assert retry_result["status"] == "success"
    assert len(queued) == 1
    async with AsyncSessionLocal() as db:
        refreshed = await db.get(URL, url_id)
        assert refreshed.last_crawl_status == CrawlStatus.DONE
