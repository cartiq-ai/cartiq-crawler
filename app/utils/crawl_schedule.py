from sqlalchemy import and_, func, or_, select

from models.crawl import URL, CrawlStatus


def seconds_since(column, dialect_name: str):
    """Return a SQL expression for seconds elapsed since ``column``."""
    if dialect_name == "sqlite":
        return (func.julianday("now") - func.julianday(column)) * 86400.0
    return func.extract("epoch", func.now() - column)


def due_urls_query(domain_id: int, limit: int, dialect_name: str):
    """Select active URLs for a domain that are due for crawling."""
    return (
        select(URL)
        .where(
            and_(
                URL.domain_id == domain_id,
                URL.is_active == True,  # noqa: E712
                URL.url_frequency != 0,
                or_(
                    URL.last_crawl_status != CrawlStatus.PROCESSING,
                    URL.last_crawl_status == None,  # noqa: E711
                ),
                or_(
                    URL.last_crawl_at == None,  # noqa: E711
                    seconds_since(URL.last_crawl_at, dialect_name) >= URL.url_frequency,
                ),
            )
        )
        .order_by(URL.last_crawl_at.asc().nulls_first())
        .limit(limit)
    )
