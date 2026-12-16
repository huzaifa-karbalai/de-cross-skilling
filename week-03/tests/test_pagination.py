"""Task 1 (unit level): the loop stops on the last page and the count check works.

The live proof against the real API is in docs/ANSWERS.md; these tests pin the
behaviour with mocked pages.
"""
import pytest
import responses
from responses import matchers

from loader import main
from loader.extract import PaginationError, iter_pages
from tests.conftest import make_product

URL = "https://dummyjson.com/products"


def page_response(skip, limit, total):
    ids = range(skip + 1, min(skip + limit, total) + 1)
    return {"products": [make_product(i) for i in ids], "total": total, "skip": skip, "limit": limit}


@responses.activate
def test_stops_after_last_page():
    # 120 records, 50 per page -> pages of 50, 50, 20, then stop.
    for skip in (0, 50, 100):
        responses.get(
            URL,
            json=page_response(skip, 50, 120),
            match=[matchers.query_param_matcher({"limit": "50", "skip": str(skip)})],
        )

    pages = list(iter_pages("products", page_size=50))

    assert [len(records) for _, records, _ in pages] == [50, 50, 20]
    assert len(responses.calls) == 3  # never asks for skip=150
    assert sum(len(r) for _, r, _ in pages) == 120


@responses.activate
def test_stops_on_empty_page_even_if_total_is_wrong():
    # API claims 200 but runs out of data after 50.
    responses.get(URL, json=page_response(0, 50, 50) | {"total": 200},
                  match=[matchers.query_param_matcher({"limit": "50", "skip": "0"})])
    responses.get(URL, json={"products": [], "total": 200, "skip": 50, "limit": 0},
                  match=[matchers.query_param_matcher({"limit": "50", "skip": "50"})])

    pages = list(iter_pages("products", page_size=50))
    assert len(pages) == 1
    assert len(responses.calls) == 2


def test_page_cap_stops_a_runaway_api():
    def endless(url, params):
        return {"products": [make_product(params["skip"] + 1)], "total": 10**9}

    with pytest.raises(PaginationError, match="Stopped after 5 pages"):
        list(iter_pages("products", page_size=1, max_pages=5, get=endless))


def test_run_fails_when_fetched_count_differs_from_total(fake_db):
    # API reports 100 but only 50 records arrive: the run must not commit.
    pages = [(1, [make_product(i) for i in range(1, 51)], 100)]

    with pytest.raises(main.CountMismatchError, match="Fetched 50 records but the API reported total=100"):
        main.run(fake_db.conn, pages=pages)
    assert fake_db.inserted == []


def test_second_run_inserts_nothing(fake_db):
    """Task 2 (unit level): same data twice -> second run writes zero rows."""
    data = [(1, [make_product(i, f"2026-01-0{i}T00:00:00.000Z") for i in range(1, 4)], 3)]

    first = main.run(fake_db.conn, pages=data)
    second = main.run(fake_db.conn, pages=data)

    assert first["rows_inserted"] == 3
    assert second["rows_inserted"] == 0
    assert second["hwm_before"] == second["hwm_after"] == "2026-01-03T00:00:00+00:00"


def test_only_records_newer_than_hwm_are_loaded(fake_db):
    old = [make_product(1, "2026-01-01T00:00:00.000Z"), make_product(2, "2026-01-02T00:00:00.000Z")]
    main.run(fake_db.conn, pages=[(1, old, 2)])

    changed = [make_product(1, "2026-01-01T00:00:00.000Z"), make_product(2, "2026-03-01T00:00:00.000Z")]
    result = main.run(fake_db.conn, pages=[(1, changed, 2)])

    assert result["rows_inserted"] == 1  # only product 2 changed
    assert result["hwm_after"] == "2026-03-01T00:00:00+00:00"
