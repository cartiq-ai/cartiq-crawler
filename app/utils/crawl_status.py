from models.crawl import CrawlStatus


def crawl_status_for(http_status: int) -> tuple[CrawlStatus, bool]:
    """Return (crawl_status, keep_active) for an HTTP response status code."""
    if 200 <= http_status < 300:
        return CrawlStatus.DONE, True
    if http_status in (404, 410):
        return CrawlStatus.NOT_FOUND, False
    if http_status == 429:
        return CrawlStatus.RATE_LIMIT_EXCEEDED, True
    return CrawlStatus.FAILED, True
