"""iss-00864: the dashboard's own pages keep their Origin on an answer; another origin is still refused.

Under `Referrer-Policy: no-referrer` the Fetch standard sends `Origin: null` with a non-CORS POST. WebKit (Safari and
every iPhone browser) follows it, so the answer admission refused the dashboard's own answers with 403.
"""

from __future__ import annotations

from http.client import HTTPConnection
from typing import TYPE_CHECKING

import pytest

from tests.integration.test_todo_answer_http import BODY, ROUTE, listener, post

if TYPE_CHECKING:
    from collections.abc import Iterator

__all__ = ["listener"]

# Fetch "append a request Origin header": these policies never null the Origin of a same-origin http POST.
KEEPS_SAME_ORIGIN = {"same-origin", "origin", "origin-when-cross-origin", "unsafe-url"}
UNKNOWN = ROUTE.replace("t-0001", "t-zzzz")


def _policy(port: int, path: str) -> str | None:
    conn = HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", path, headers={"Host": f"127.0.0.1:{port}"})
        response = conn.getresponse()
        response.read()
        return response.getheader("Referrer-Policy")
    finally:
        conn.close()


@pytest.mark.parametrize("path", ["/", "/todos", "/r/github.com/example/repo/todos/t-0001", "/api/v1/repositories"])
def test_pages_keep_the_origin_of_their_own_answers(listener: int, path: str) -> None:
    assert _policy(listener, path) in KEEPS_SAME_ORIGIN


def test_another_origin_is_still_refused(listener: int) -> None:
    for origin in ("null", "http://evil.example", f"http://localhost:{listener}", f"https://127.0.0.1:{listener}"):
        assert post(listener, UNKNOWN, BODY, replace={"Origin": origin})[0] == 403
    # The page's own origin passes the admission and reaches the target lookup.
    assert post(listener, UNKNOWN, BODY)[0] != 403


@pytest.fixture
def webkit() -> Iterator[object]:
    sync_api = pytest.importorskip(
        "playwright.sync_api", reason="needs Playwright with WebKit (uv run --with playwright)"
    )
    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.webkit.launch()
        except Exception as error:  # a missing browser build is an environment, not a result
            pytest.skip(f"WebKit is not installed: {error}".splitlines()[0])
        try:
            yield browser
        finally:
            browser.close()


def test_webkit_answer_from_the_dashboard_passes_the_admission(listener: int, webkit: object) -> None:
    page = webkit.new_page()  # type: ignore[attr-defined]
    page.goto(f"http://127.0.0.1:{listener}/todos")
    status = page.evaluate(
        """async ([route, body]) => {
          const { answer } = await import("/assets/core/api.js");
          const [, , , , host, owner, name, , id] = route.split("/");
          const { text, revision } = JSON.parse(body);
          try { await answer(`${host}/${owner}/${name}`, id, text, revision); return 200; }
          catch (error) { return error.status ?? String(error); }
        }""",
        [UNKNOWN, BODY.decode()],
    )
    # The real client sends the answer; the server looks for the task (none here) instead of refusing the origin.
    assert status == 404, status
