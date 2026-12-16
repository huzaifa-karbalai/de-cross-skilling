"""Task 4: a renamed required field must fail the run loudly, not write NULLs.

The assignment's example renames campaign_id -> campaignId. DummyJSON products
have no campaign_id, so the same scenario is applied to the product's key field:
id -> productId.
"""
import pytest
import responses

from loader import main
from loader.extract import iter_pages
from loader.validate import SchemaError, validate_page, validate_record
from tests.conftest import make_product

URL = "https://dummyjson.com/products"


def renamed(product: dict, old: str, new: str) -> dict:
    product = dict(product)
    product[new] = product.pop(old)
    return product


@responses.activate
def test_renamed_key_in_api_response_fails_loudly():
    good = [make_product(i) for i in (1, 2)]
    bad = renamed(make_product(3), "id", "productId")
    responses.get(URL, json={"products": good + [bad], "total": 3, "skip": 0, "limit": 50})

    with pytest.raises(SchemaError) as exc:
        list(iter_pages("products", page_size=50))

    message = str(exc.value)
    assert "missing required field(s) ['id']" in message
    assert "productId" in message  # the error shows what actually arrived


def test_renamed_field_writes_nothing(fake_db):
    """Even the valid records on the same run must not be written."""

    def pages():
        yield 1, [make_product(1), make_product(2)], 4
        records = [renamed(make_product(3), "id", "productId"), make_product(4)]
        validate_page(records)  # what iter_pages does for each page
        yield 2, records, 4

    with pytest.raises(SchemaError):
        main.run(fake_db.conn, pages=pages())

    assert fake_db.inserted == []
    assert fake_db.hwm is None  # high-water mark not moved either


def test_null_required_value_also_fails():
    product = make_product(1)
    product["price"] = None
    with pytest.raises(SchemaError, match="price"):
        validate_record(product)


def test_renamed_nested_field_fails():
    product = make_product(1)
    product["meta"] = {"updated_at": product["meta"].pop("updatedAt")}
    with pytest.raises(SchemaError, match="meta.updatedAt"):
        validate_record(product)


def test_assignment_example_campaign_id_renamed():
    """The literal example from the brief, through the same validator."""
    record = renamed({"campaign_id": 42, "name": "Spring sale"}, "campaign_id", "campaignId")
    with pytest.raises(SchemaError, match="campaign_id"):
        validate_record(record, required=("campaign_id", "name"))
