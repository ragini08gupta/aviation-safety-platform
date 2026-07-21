"""
Day 12 tests — the edge cases the roadmap specifically calls out
(empty query, bad date format, unknown accident ID), plus checks for the
two infra features added today: caching and request logging.
"""
import os
import time

from app import app, _response_cache

client = app.test_client()


def test_empty_search_query_returns_200_not_error():
    """An empty ?q= shouldn't be treated as invalid input — it just means
    'no text filter,' equivalent to omitting q entirely. Should fall back
    to (optionally filtered) unfiltered results, not error."""
    r = client.get("/api/search?q=")
    assert r.status_code == 200
    body = r.get_json()
    assert "results" in body


def test_empty_search_query_with_whitespace_only():
    r = client.get("/api/search?q=%20%20%20")
    assert r.status_code == 200


def test_bad_date_format_year_returns_400():
    """?year=2020-01 (a date, not a bare year int) should 400, not 500."""
    r = client.get("/api/summary?year=2020-01")
    assert r.status_code == 400
    assert "error" in r.get_json()


def test_bad_date_format_non_numeric_returns_400():
    r = client.get("/api/accidents/timeline?limit=5&year=twenty-twenty")
    assert r.status_code == 400


def test_unknown_accident_id_returns_404_json():
    r = client.get("/api/accidents/NOT-A-REAL-ID-99999")
    assert r.status_code == 404
    body = r.get_json()
    assert "error" in body


def test_unknown_accident_id_with_special_characters():
    """Shouldn't crash even with a weird/malformed-looking id in the URL."""
    r = client.get("/api/accidents/../../etc")
    assert r.status_code in (404, 400)


def test_repeated_request_is_served_from_cache():
    """Confirms /api/summary is actually being cached, not just that
    caching code exists — checks the cache dict gains no new entry on the
    second identical call."""
    _response_cache.clear()
    client.get("/api/summary?year=2010")
    size_after_first = len(_response_cache)
    client.get("/api/summary?year=2010")
    size_after_second = len(_response_cache)
    assert size_after_first == size_after_second
    assert size_after_first > 0


def test_different_query_strings_cache_separately():
    _response_cache.clear()
    client.get("/api/summary?year=2010")
    client.get("/api/summary?year=2011")
    assert len(_response_cache) == 2


def test_request_is_logged_to_app_log():
    """Confirms the after_request hook actually writes lines, not just that
    logging is configured."""
    log_path = "app.log"
    size_before = os.path.getsize(log_path) if os.path.exists(log_path) else 0
    client.get("/api/summary")
    time.sleep(0.1)
    size_after = os.path.getsize(log_path)
    assert size_after > size_before


def test_requirements_and_env_example_exist():
    assert os.path.exists("requirements.txt")
    assert os.path.exists(".env.example")


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"PASS: {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL: {t.__name__} — {e}")
    print(f"\n{passed}/{len(tests)} passed")
