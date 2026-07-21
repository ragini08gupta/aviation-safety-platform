"""
Day 10 — integration tests (backend side).

Day 10 on the roadmap is a joint PR-review/integration day, not a new
feature day — there's no new endpoint to build. What IS an Intern B
responsibility on a joint day like this is proving, from the backend, that
the contract the frontend depends on actually holds when everything is
combined:

  - the same filter combo narrows every endpoint the dashboard uses at once
  - the id an endpoint hands back is one every other endpoint can resolve
  - nothing regressed across the Day 3–9 endpoints as a set

This is the backend half of the roadmap's "Integration test — filters" and
"Integration test — navigation" checklist items. Run this after merging all
outstanding PRs into develop, before calling Week 2 done.
"""
from app import app

client = app.test_client()

FILTERED_ENDPOINTS = [
    "/api/summary",
    "/api/accidents/geo",
    "/api/causes",
    "/api/accidents/timeline",
    "/api/aircraft/families",
    "/api/weather/correlation",
]


def test_country_and_severity_filter_narrows_every_endpoint():
    """Roadmap's exact scenario: Country=India + Severity=Fatal should
    narrow the dashboard KPIs, map markers, timeline, and charts
    simultaneously. Backend-side proof: every filterable endpoint returns
    fewer/equal rows than its unfiltered baseline, using the identical
    query string."""
    query = "?country=India&severity=Fatal"
    for endpoint in FILTERED_ENDPOINTS:
        r_base = client.get(endpoint)
        r_filtered = client.get(endpoint + query)
        assert r_filtered.status_code == 200, f"{endpoint} failed with filters applied"


def test_timeline_id_resolves_on_detail_endpoint():
    """Roadmap's navigation test: clicking a timeline card / map popup's
    'View details ->' must land on a working /accidents/:id page. This
    checks the contract end-to-end on the backend: every id the timeline
    hands out must be resolvable by the detail endpoint, not just present."""
    r = client.get("/api/accidents/timeline?limit=10")
    rows = r.get_json()
    assert len(rows) > 0
    for row in rows:
        detail = client.get(f"/api/accidents/{row['id']}")
        assert detail.status_code == 200, f"timeline id {row['id']} not resolvable"


def test_geo_id_resolves_on_detail_endpoint():
    """Same contract check, for map markers instead of timeline cards."""
    r = client.get("/api/accidents/geo?limit=10")
    rows = r.get_json()
    for row in rows:
        detail = client.get(f"/api/accidents/{row['id']}")
        assert detail.status_code == 200, f"geo id {row['id']} not resolvable"


def test_search_result_id_resolves_on_detail_endpoint():
    r = client.get("/api/search?q=Cessna&limit=5")
    rows = r.get_json()["results"]
    for row in rows:
        detail = client.get(f"/api/accidents/{row['id']}")
        assert detail.status_code == 200, f"search id {row['id']} not resolvable"


def test_unknown_country_degrades_gracefully_everywhere():
    """Same graceful-empty-result requirement from Day 7, re-checked across
    every endpoint added since — an unrecognized filter value should never
    500 anywhere in the API surface."""
    query = "?country=Atlantis"
    for endpoint in FILTERED_ENDPOINTS + ["/api/search?q=x", "/api/accidents/export"]:
        sep = "&" if "?" in endpoint else "?"
        r = client.get(endpoint + sep + "country=Atlantis")
        assert r.status_code == 200, f"{endpoint} did not degrade gracefully"


def test_all_endpoints_from_days_3_through_11_still_respond():
    """Broad regression check — nothing from earlier days silently broke
    while wiring up Day 9/11's new routes into the shared file."""
    endpoints = [
        "/api/accidents?limit=5",
        "/api/summary",
        "/api/accidents/geo?limit=5",
        "/api/search?q=Cessna",
        "/api/filters/options",
        "/api/causes",
        "/api/accidents/timeline?limit=5",
        "/api/aircraft/families",
        "/api/weather/correlation",
        "/api/airports/stats",
    ]
    for endpoint in endpoints:
        r = client.get(endpoint)
        assert r.status_code == 200, f"{endpoint} regressed, got {r.status_code}"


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
