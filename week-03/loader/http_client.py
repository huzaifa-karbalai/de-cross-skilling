"""HTTP GET with retries.

Retry policy (Task 3):
- 429 Too Many Requests and any 5xx -> retry with exponential backoff.
- Network errors (connection reset, timeout) -> retry the same way.
- Any other 4xx -> fail immediately: the request itself is wrong, and repeating
  it will not fix it.
"""
import logging
import time

import requests

log = logging.getLogger(__name__)

USER_AGENT = "de-crash-course-loader/1.0"


class NonRetryableHTTPError(Exception):
    """A 4xx (other than 429): our request is wrong, retrying won't help."""


class RetriesExhaustedError(Exception):
    """Still failing after the last retry."""


def is_retryable(status_code: int) -> bool:
    return status_code == 429 or 500 <= status_code <= 599


def get_json(
    url: str,
    params: dict | None = None,
    *,
    session: requests.Session | None = None,
    max_retries: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    timeout: float = 30.0,
    sleep=time.sleep,
) -> dict:
    """GET url and return parsed JSON, retrying transient failures.

    Waits base_delay * 2**attempt seconds between tries (1s, 2s, 4s, 8s, ...),
    capped at max_delay. A Retry-After header on a 429 takes priority.
    `sleep` is injectable so tests don't actually wait.
    """
    session = session or requests.Session()
    session.headers.setdefault("User-Agent", USER_AGENT)

    for attempt in range(max_retries + 1):
        retry_after = None
        try:
            response = session.get(url, params=params, timeout=timeout)
        except (requests.ConnectionError, requests.Timeout) as exc:
            reason = f"network error: {exc}"
        else:
            if response.ok:
                return response.json()
            if not is_retryable(response.status_code):
                raise NonRetryableHTTPError(
                    f"GET {response.url} returned {response.status_code} "
                    f"(client error, not retrying): {response.text[:200]}"
                )
            reason = f"HTTP {response.status_code}"
            retry_after = response.headers.get("Retry-After")

        if attempt == max_retries:
            raise RetriesExhaustedError(f"GET {url} failed after {max_retries + 1} attempts ({reason})")

        delay = min(base_delay * 2**attempt, max_delay)
        if retry_after and retry_after.isdigit():
            delay = min(float(retry_after), max_delay)
        log.warning("Attempt %d/%d failed (%s); retrying in %.1fs", attempt + 1, max_retries + 1, reason, delay)
        sleep(delay)
