"""Task 3: retry 429/5xx with exponential backoff, fail fast on other 4xx.

All HTTP is mocked with `responses`; no live API calls.
"""
import pytest
import requests
import responses

from loader.http_client import NonRetryableHTTPError, RetriesExhaustedError, get_json

URL = "https://dummyjson.com/products"
OK_BODY = {"products": [], "total": 0, "skip": 0, "limit": 50}


@responses.activate
def test_429_is_retried_then_succeeds(sleeps):
    responses.get(URL, status=429)
    responses.get(URL, json=OK_BODY)

    assert get_json(URL, sleep=sleeps.append) == OK_BODY
    assert len(responses.calls) == 2
    assert sleeps == [1.0]


@responses.activate
def test_5xx_backoff_doubles_each_attempt(sleeps):
    for status in (500, 502, 503):
        responses.get(URL, status=status)
    responses.get(URL, json=OK_BODY)

    assert get_json(URL, sleep=sleeps.append) == OK_BODY
    assert len(responses.calls) == 4
    assert sleeps == [1.0, 2.0, 4.0]  # exponential: base * 2**attempt


@responses.activate
def test_backoff_is_capped(sleeps):
    for _ in range(6):
        responses.get(URL, status=503)
    responses.get(URL, json=OK_BODY)

    get_json(URL, max_retries=6, base_delay=1.0, max_delay=10.0, sleep=sleeps.append)
    assert sleeps == [1.0, 2.0, 4.0, 8.0, 10.0, 10.0]


@responses.activate
def test_429_retry_after_header_is_respected(sleeps):
    responses.get(URL, status=429, headers={"Retry-After": "7"})
    responses.get(URL, json=OK_BODY)

    get_json(URL, sleep=sleeps.append)
    assert sleeps == [7.0]


@responses.activate
def test_gives_up_after_max_retries(sleeps):
    responses.get(URL, status=503)  # registered once, returned for every call

    with pytest.raises(RetriesExhaustedError, match="after 4 attempts"):
        get_json(URL, max_retries=3, sleep=sleeps.append)
    assert len(responses.calls) == 4
    assert sleeps == [1.0, 2.0, 4.0]


@responses.activate
def test_network_error_is_retried(sleeps):
    responses.get(URL, body=requests.ConnectionError("connection reset"))
    responses.get(URL, json=OK_BODY)

    assert get_json(URL, sleep=sleeps.append) == OK_BODY
    assert sleeps == [1.0]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
@responses.activate
def test_other_4xx_fails_immediately(status, sleeps):
    responses.get(URL, status=status, json={"message": "bad request"})
    responses.get(URL, json=OK_BODY)  # would succeed if we (wrongly) retried

    with pytest.raises(NonRetryableHTTPError, match=str(status)):
        get_json(URL, sleep=sleeps.append)
    assert len(responses.calls) == 1  # exactly one attempt
    assert sleeps == []  # never waited
