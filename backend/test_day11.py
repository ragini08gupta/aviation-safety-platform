"""
Day 11 tests — accident detail endpoint + CSV export.
"""
import csv
import io
import sqlite3

from app import app, NON_NARRATIVE_VALUES

client = app.test_client()


def _get_real_id_with_narrative():
    """Pull a real Event.Id from the DB whose Report.Status is genuine
    narrative text (not a placeholder), so the narrative test has
    something real to check against."""
    conn = sqlite3.connect("aviation.db")
    cur = conn.cursor()
    placeholders = ",".join("?" for _ in NON_NARRATIVE_VALUES)
    cur.execute(
        f'SELECT "Event.Id" FROM accidents '
        f'WHERE "Report.Status" IS NOT NULL '
        f'AND lower(trim("Report.Status")) NOT IN ({placeholders}) LIMIT 1',
        list(NON_NARRATIVE_VALUES),
    )
    row = cur.fetchone()
    conn.close()
    return row[0]


def _get_real_id_without_narrative():
    """A record whose Report.Status is a placeholder ('Probable Cause',
    'Foreign', etc.) — narrative should come back null, not the placeholder
    string."""
    conn = sqlite3.connect("aviation.db")
    cur = conn.cursor()
    cur.execute(
        'SELECT "Event.Id" FROM accidents WHERE "Report.Status" = "Probable Cause" LIMIT 1'
    )
    row = cur.fetchone()
    conn.close()
    return row[0]


def test_detail_valid_id_returns_all_required_fields():
    accident_id = _get_real_id_with_narrative()
    r = client.get(f"/api/accidents/{accident_id}")
    assert r.status_code == 200
    body = r.get_json()
    required = [
        "id", "date", "aircraft_make", "aircraft_model", "aircraft_type",
        "phase", "city", "country", "fatalities", "injuries", "weather",
        "airport", "cause_category", "narrative", "lat", "lon", "severity",
    ]
    for field in required:
        assert field in body, f"missing field: {field}"


def test_detail_narrative_present_for_closed_case():
    accident_id = _get_real_id_with_narrative()
    r = client.get(f"/api/accidents/{accident_id}")
    body = r.get_json()
    assert body["narrative"] is not None
    assert len(body["narrative"]) > 0


def test_detail_narrative_null_for_placeholder_status():
    accident_id = _get_real_id_without_narrative()
    r = client.get(f"/api/accidents/{accident_id}")
    body = r.get_json()
    assert body["narrative"] is None


def test_detail_unknown_id_returns_404_with_json_error():
    r = client.get("/api/accidents/THIS_ID_DOES_NOT_EXIST")
    assert r.status_code == 404
    assert "error" in r.get_json()


def test_detail_lat_lon_are_numbers_not_strings():
    """Regression test for the TEXT-column lat/lon bug — the mini-map
    silently breaks if these come back as strings."""
    accident_id = _get_real_id_with_narrative()
    r = client.get(f"/api/accidents/{accident_id}")
    body = r.get_json()
    if body["lat"] is not None:
        assert isinstance(body["lat"], float)
        assert isinstance(body["lon"], float)


def test_export_returns_csv_content_type():
    r = client.get("/api/accidents/export?country=India")
    assert r.status_code == 200
    assert "text/csv" in r.content_type


def test_export_has_content_disposition_header():
    r = client.get("/api/accidents/export")
    assert "attachment" in r.headers.get("Content-Disposition", "")


def test_export_csv_is_parseable_and_respects_filter():
    r = client.get("/api/accidents/export?country=India")
    text = r.get_data(as_text=True)
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    assert len(rows) > 0
    for row in rows:
        assert row["country"] == "India"


def test_summary_bad_year_returns_400_json():
    r = client.get("/api/summary?year=not-a-year")
    assert r.status_code == 400
    assert "error" in r.get_json()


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
