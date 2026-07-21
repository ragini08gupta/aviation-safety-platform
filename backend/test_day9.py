"""
Day 9 tests — aircraft families, weather correlation, airport stats.

Same approach as test_day7.py: Flask's test_client(), run against the real
aviation.db, no mocking. The interesting checks are the data-quality fixes
found while building each endpoint, not just "does it return 200."
"""
from app import app

client = app.test_client()


def test_aircraft_families_merges_case_variants():
    """Make casing is inconsistent in the raw data (CESSNA vs Cessna).
    Regression test for the normalize_make() fix — if someone reverts to
    grouping on the raw column, this catches it by checking Cessna's count
    is the *combined* total, not just one casing variant's share of it."""
    r = client.get("/api/aircraft/families?limit=50")
    assert r.status_code == 200
    families = {row["family"]: row for row in r.get_json()}
    assert "Cessna" in families
    # Raw data has CESSNA=4597 and Cessna=4467 as of the Day 9 data check;
    # a correct merge must exceed either individual count.
    assert families["Cessna"]["accidents"] > 4597


def test_aircraft_families_respects_limit():
    r = client.get("/api/aircraft/families?limit=3")
    assert r.status_code == 200
    assert len(r.get_json()) == 3


def test_aircraft_families_filter_narrows_results():
    r_all = client.get("/api/aircraft/families?limit=50")
    r_filtered = client.get("/api/aircraft/families?limit=50&country=India")
    assert r_filtered.status_code == 200
    total_all = sum(f["accidents"] for f in r_all.get_json())
    total_filtered = sum(f["accidents"] for f in r_filtered.get_json())
    assert total_filtered < total_all


def test_weather_correlation_only_three_buckets():
    """Data reality check: Weather.Condition only has VMC/IMC/Unknown-ish
    values (UNK, Unk, null) once normalized. This must never silently grow
    a 4th bucket from an un-normalized raw value leaking through."""
    r = client.get("/api/weather/correlation")
    assert r.status_code == 200
    conditions = {row["weather_condition"] for row in r.get_json()}
    assert conditions <= {"VMC", "IMC", "Unknown"}


def test_weather_correlation_imc_has_higher_fatality_rate():
    """Known aviation fact this dataset should reflect: instrument
    meteorological conditions correlate with a much higher fatality rate
    than visual conditions. Not just a smoke test — this is what makes the
    endpoint's numbers plausible rather than just present."""
    r = client.get("/api/weather/correlation")
    rows = {row["weather_condition"]: row for row in r.get_json()}
    assert rows["IMC"]["fatality_rate"] > rows["VMC"]["fatality_rate"]


def test_airport_stats_excludes_placeholders():
    """Regression test for the "Private"/"NONE"/"PVT" placeholder-filtering
    fix — none of these should ever appear in the top-airports ranking."""
    r = client.get("/api/airports/stats?limit=20")
    assert r.status_code == 200
    names = {row["airport"].lower() for row in r.get_json()}
    assert "private" not in names
    assert "none" not in names
    assert "pvt" not in names


def test_airport_stats_sorted_descending():
    r = client.get("/api/airports/stats?limit=10")
    counts = [row["incident_count"] for row in r.get_json()]
    assert counts == sorted(counts, reverse=True)


def test_airport_stats_country_filter():
    r = client.get("/api/airports/stats?country=India&limit=10")
    assert r.status_code == 200
    for row in r.get_json():
        assert row["country"] == "India"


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
