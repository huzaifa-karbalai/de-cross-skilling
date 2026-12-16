"""Paginate through a DummyJSON collection (Task 1).

DummyJSON pages with `limit` and `skip` and reports the collection size in
`total`. Each response looks like:

    {"products": [...], "total": 194, "skip": 0, "limit": 50}

The loop stops when it has requested past `total`, or when a page comes back
empty (whichever happens first). A hard page cap guards against an API that
keeps returning data forever.
"""
import logging

from .http_client import get_json
from .validate import validate_page

log = logging.getLogger(__name__)

BASE_URL = "https://dummyjson.com"


class PaginationError(Exception):
    pass


def iter_pages(resource: str, *, page_size: int = 50, max_pages: int = 1000, get=get_json, base_url=BASE_URL):
    """Yield (page_number, records, total) for every page of `resource`.

    Never sends limit=0: on DummyJSON that means "return everything in one go",
    which would hide whether pagination works.
    """
    if page_size < 1:
        raise ValueError("page_size must be >= 1")

    skip = 0
    page = 0
    total = None
    while True:
        if page >= max_pages:
            raise PaginationError(f"Stopped after {max_pages} pages; the API kept returning data")

        body = get(f"{base_url}/{resource}", params={"limit": page_size, "skip": skip})
        if resource not in body or "total" not in body:
            raise PaginationError(f"Unexpected response shape, keys: {sorted(body)}")

        records = body[resource]
        total = body["total"]
        page += 1
        log.info("page %d: skip=%d got %d records (total reported: %d)", page, skip, len(records), total)

        if not records:
            log.info("empty page, stopping")
            break

        validate_page(records)
        yield page, records, total

        skip += len(records)
        if skip >= total:
            log.info("reached total (%d), stopping after page %d", total, page)
            break
