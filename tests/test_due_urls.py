from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from models.base import Base
from models.crawl import URL, CrawlStatus, URLType
from models.domain import Domain
from utils.crawl_schedule import due_urls_query


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with sessions() as session:
            yield session
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_due_urls_query_sqlite_recrawl_check(db_session):
    now = datetime.utcnow()
    domain = Domain(domain="example.com", slug="example-com")
    db_session.add(domain)
    await db_session.flush()

    never_crawled = URL(
        url="https://example.com/never",
        url_hash="hash-never",
        url_type=URLType.PAGE,
        domain_id=domain.id,
        url_frequency=3600,
        last_crawl_at=None,
    )
    recent = URL(
        url="https://example.com/recent",
        url_hash="hash-recent",
        url_type=URLType.PAGE,
        domain_id=domain.id,
        url_frequency=3600,
        last_crawl_at=now - timedelta(seconds=10),
        last_crawl_status=CrawlStatus.DONE,
    )
    stale = URL(
        url="https://example.com/stale",
        url_hash="hash-stale",
        url_type=URLType.PAGE,
        domain_id=domain.id,
        url_frequency=3600,
        last_crawl_at=now - timedelta(days=2),
        last_crawl_status=CrawlStatus.DONE,
    )
    db_session.add_all([recent, stale, never_crawled])
    await db_session.commit()

    dialect_name = db_session.get_bind().dialect.name
    query = due_urls_query(domain.id, limit=10, dialect_name=dialect_name)
    result = await db_session.execute(query)
    assert [row.url for row in result.scalars().all()] == [
        "https://example.com/never",
        "https://example.com/stale",
    ]


def test_due_urls_query_uses_epoch_extract_on_postgresql():
    query = due_urls_query(domain_id=1, limit=10, dialect_name="postgresql")
    sql = str(query.compile(dialect=postgresql.dialect()))
    assert "EXTRACT(epoch FROM now() - urls.last_crawl_at) >= urls.url_frequency" in sql
    assert "NULLS FIRST" in sql
    assert "LIMIT" in sql
