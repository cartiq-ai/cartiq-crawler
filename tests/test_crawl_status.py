import pytest

from models.crawl import CrawlStatus
from utils.crawl_status import crawl_status_for


@pytest.mark.parametrize(
    ("http_status", "expected_status", "expected_active"),
    [
        (200, CrawlStatus.DONE, True),
        (204, CrawlStatus.DONE, True),
        (404, CrawlStatus.NOT_FOUND, False),
        (410, CrawlStatus.NOT_FOUND, False),
        (429, CrawlStatus.RATE_LIMIT_EXCEEDED, True),
        (403, CrawlStatus.FAILED, True),
        (500, CrawlStatus.FAILED, True),
        (503, CrawlStatus.FAILED, True),
    ],
)
def test_crawl_status_for(http_status, expected_status, expected_active):
    assert crawl_status_for(http_status) == (expected_status, expected_active)
