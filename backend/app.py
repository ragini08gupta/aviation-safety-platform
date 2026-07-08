from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import pandas as pd
import joblib
from train_model import prepare_features, encode_features

app = Flask(__name__)
CORS(app)

DB_PATH = "aviation.db"

# ── ML model (Day 8) ───────────────────────────────────────────────────
# Loaded once at startup, not per-request — joblib.load reads a pickle
# file from disk, which is slow enough that doing it on every POST would
# add real latency to every prediction.
try:
    MODEL_BUNDLE = joblib.load("model.pkl")
except FileNotFoundError:
    MODEL_BUNDLE = None
    print("WARNING: model.pkl not found. Run train_model.py first. "
          "/api/predict will return 503 until it exists.")

# ── Cause categorization ──────────────────────────────────────────────
# NOTE: SCHEMA.md lists "Report.Status" as just Probable Cause / Preliminary,
# but for resolved cases it actually holds the full NTSB probable-cause
# narrative sentence (e.g. "A loss of engine power due to..."). There is no
# separate narrative column in this dataset, so we bucket on Report.Status.
# Order matters: more specific buckets are checked before the broader
# "Pilot Error" catch-all.
CAUSE_KEYWORDS = [
    ("Weather", [
        "weather", "wind", "gust", "crosswind", "fog", "ice", "icing",
        "snow", "storm", "visibility", "ceiling", "imc conditions",
        "downdraft", "turbulence",
    ]),
    ("Engine Failure", [
        "engine power", "engine failure", "loss of engine", "carburetor",
        "fuel starvation", "fuel exhaustion", "powerplant", "connecting rod",
        "spark plug", "mechanical failure", "engine stoppage",
    ]),
    ("Runway", [
        "runway", "landing roll", "overrun", "touchdown", "directional control",
        "hard landing", "gear collapse",
    ]),
    ("Pilot Error", [
        "pilot", "failure to maintain", "inadequate", "improper",
        "student pilot", "flare", "lookout", "misjudged", "poor judgment",
        "loss of control",
    ]),
]

CAUSE_COLORS = {
    "Weather": "#f5a623",
    "Engine Failure": "#e0575d",
    "Runway": "#a78bfa",
    "Pilot Error": "#4d9de0",
    "Unknown": "#8899b4",
}

# Values that mean "no real narrative to categorize"
NON_NARRATIVE_VALUES = {"probable cause", "foreign", ""}


def categorize_cause(report_status):
    if not report_status or not isinstance(report_status, str):
        return "Unknown"

    text = report_status.strip().lower()
    if text in NON_NARRATIVE_VALUES:
        return "Unknown"

    for category, keywords in CAUSE_KEYWORDS:
        if any(kw in text for kw in keywords):
            return category

    return "Unknown"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def parse_filters(args):
    filters = []
    params = []

    country = args.get("country")
    year = args.get("year")
    aircraft_type = args.get("aircraft_type")
    severity = args.get("severity")
    phase = args.get("phase")

    if country:
        filters.append("Country = ?")
        params.append(country)
    if year:
        filters.append("year = ?")
        params.append(int(year))
    if aircraft_type:
        filters.append('"Aircraft.Category" = ?')
        params.append(aircraft_type)
    if severity:
        # Prefix match, not substring — "Injury.Severity" values are things like
        # "Fatal(2)" and "Non-Fatal". A substring LIKE "%Fatal%" would wrongly
        # match "Non-Fatal" rows when filtering for severity=Fatal.
        filters.append('"Injury.Severity" LIKE ?')
        params.append(f"{severity}%")
    if phase:
        filters.append('"Broad.phase.of.flight" = ?')
        params.append(phase)

    where = ("WHERE " + " AND ".join(filters)) if filters else ""
    return where, params


@app.route("/api/accidents", methods=["GET"])
def get_accidents():
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 50))
    offset = (page - 1) * limit

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM accidents LIMIT ? OFFSET ?", (limit, offset))
    rows = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])


@app.route("/api/summary", methods=["GET"])
def get_summary():
    where, params = parse_filters(request.args)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(f"SELECT COUNT(*) FROM accidents {where}", params)
    total_accidents = cursor.fetchone()[0]

    cursor.execute(f'SELECT SUM("Total.Fatal.Injuries") FROM accidents {where}', params)
    total_fatalities = cursor.fetchone()[0] or 0

    cursor.execute(f"""
        SELECT year, COUNT(*) as count
        FROM accidents {where}
        GROUP BY year
        ORDER BY year
    """, params)
    by_year = [{"year": row[0], "count": row[1]} for row in cursor.fetchall()]

    cursor.execute(f"""
        SELECT "Injury.Severity", COUNT(*) as count
        FROM accidents {where}
        GROUP BY "Injury.Severity"
        ORDER BY count DESC
    """, params)
    by_severity = [{"severity": row[0], "count": row[1]} for row in cursor.fetchall()]

    cursor.execute(f"""
        SELECT "Broad.phase.of.flight", COUNT(*) as count
        FROM accidents {where}
        GROUP BY "Broad.phase.of.flight"
        ORDER BY count DESC
        LIMIT 10
    """, params)
    by_phase = [{"phase": row[0], "count": row[1]} for row in cursor.fetchall()]

    conn.close()

    return jsonify({
        "total_accidents": total_accidents,
        "total_fatalities": int(total_fatalities),
        "by_year": by_year,
        "by_severity": by_severity,
        "by_phase": by_phase
    })


@app.route("/api/accidents/geo", methods=["GET"])
def get_accidents_geo():
    limit = int(request.args.get("limit", 5000))

    where, params = parse_filters(request.args)

    # Add coordinate filters on top of any existing filters
    if where:
        where += " AND Latitude IS NOT NULL AND Longitude IS NOT NULL"
    else:
        where = "WHERE Latitude IS NOT NULL AND Longitude IS NOT NULL"

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(f"""
        SELECT
            "Event.Id" as id,
            Latitude as lat,
            Longitude as lon,
            "Event.Date" as date,
            "Aircraft.Category" as aircraft_type,
            "Injury.Severity" as severity,
            Location as location,
            Country as country,
            "Total.Fatal.Injuries" as fatalities
        FROM accidents
        {where}
        LIMIT ?
    """, params + [limit])

    rows = cursor.fetchall()
    conn.close()

    return jsonify([dict(row) for row in rows])


@app.route("/api/search", methods=["GET"])
def search_accidents():
    q = request.args.get("q", "").strip()
    page = int(request.args.get("page", 1))
    limit = int(request.args.get("limit", 50))
    offset = (page - 1) * limit

    where, params = parse_filters(request.args)

    if q:
        search_condition = """(
            Location LIKE ? OR
            Country LIKE ? OR
            "Aircraft.Category" LIKE ? OR
            Make LIKE ? OR
            Model LIKE ?
        )"""
        if where:
            where += f" AND {search_condition}"
        else:
            where = f"WHERE {search_condition}"
        params.extend([f"%{q}%"] * 5)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(f"SELECT COUNT(*) FROM accidents {where}", params)
    total = cursor.fetchone()[0]

    cursor.execute(f"""
        SELECT
            "Event.Id" as id,
            "Event.Date" as date,
            Location as location,
            Country as country,
            "Injury.Severity" as severity,
            "Aircraft.Category" as aircraft_type,
            Make as make,
            Model as model,
            "Total.Fatal.Injuries" as fatalities,
            "Broad.phase.of.flight" as phase
        FROM accidents {where}
        ORDER BY "Event.Date" DESC
        LIMIT ? OFFSET ?
    """, params + [limit, offset])

    rows = cursor.fetchall()
    conn.close()

    return jsonify({
        "total": total,
        "page": page,
        "results": [dict(row) for row in rows]
    })


@app.route("/api/filters/options", methods=["GET"])
def get_filter_options():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT Country FROM accidents
        WHERE Country IS NOT NULL
        ORDER BY Country
    """)
    countries = [row[0] for row in cursor.fetchall()]

    cursor.execute("""
        SELECT DISTINCT "Aircraft.Category" FROM accidents
        WHERE "Aircraft.Category" IS NOT NULL
        ORDER BY "Aircraft.Category"
    """)
    aircraft_types = [row[0] for row in cursor.fetchall()]

    cursor.execute("""
        SELECT DISTINCT "Broad.phase.of.flight" FROM accidents
        WHERE "Broad.phase.of.flight" IS NOT NULL
        ORDER BY "Broad.phase.of.flight"
    """)
    phases = [row[0] for row in cursor.fetchall()]

    cursor.execute("""
        SELECT DISTINCT year FROM accidents
        WHERE year IS NOT NULL
        ORDER BY year
    """)
    years = [row[0] for row in cursor.fetchall()]

    conn.close()

    return jsonify({
        "countries": countries,
        "aircraft_types": aircraft_types,
        "phases": phases,
        "years": years,
        "severities": ["Fatal", "Non-Fatal", "Incident"]
    })


@app.route("/api/causes", methods=["GET"])
def get_causes():
    where, params = parse_filters(request.args)

    conn = get_db()

    # Pull just what we need to categorize; keep it filtered via the shared helper.
    query = f'SELECT "Report.Status" FROM accidents {where}'
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    df["category"] = df["Report.Status"].apply(categorize_cause)
    counts = df["category"].value_counts()

    # Make sure every category shows up even if its count is 0 for this filter set.
    all_categories = ["Weather", "Engine Failure", "Pilot Error", "Runway", "Unknown"]
    result = [
        {
            "category": category,
            "count": int(counts.get(category, 0)),
            "color": CAUSE_COLORS[category],
        }
        for category in all_categories
    ]

    return jsonify(result)


@app.route("/api/accidents/timeline", methods=["GET"])
def get_accidents_timeline():
    limit = int(request.args.get("limit", 200))
    offset = int(request.args.get("offset", 0))

    where, params = parse_filters(request.args)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(f"""
        SELECT
            "Event.Id" as id,
            "Event.Date" as date,
            Make as make,
            Model as model,
            Location as location,
            Country as country,
            "Injury.Severity" as severity,
            "Total.Fatal.Injuries" as fatalities
        FROM accidents
        {where}
        ORDER BY "Event.Date" DESC
        LIMIT ? OFFSET ?
    """, params + [limit, offset])

    rows = cursor.fetchall()
    conn.close()

    def to_dict(row):
        d = dict(row)
        make = d.pop("make") or ""
        model = d.pop("model") or ""
        d["aircraft"] = (make + " " + model).strip() or None
        d["fatalities"] = int(d["fatalities"]) if d["fatalities"] is not None else 0
        return d

    return jsonify([to_dict(row) for row in rows])


@app.route("/api/predict", methods=["POST"])
def predict_severity():
    if MODEL_BUNDLE is None:
        return jsonify({"error": "Model not loaded. Run train_model.py first."}), 503

    body = request.get_json(silent=True)
    if not body:
        return jsonify({"error": "Request body must be JSON"}), 400

    # Required inputs from the prediction form (Intern A's Day 8 UI).
    # Missing fields default the same way training data nulls were handled,
    # not rejected outright — a user leaving weather blank shouldn't be a
    # 400, since "Unknown" is a valid, common value in the real data too.
    row = pd.DataFrame([{
        "Broad.phase.of.flight": body.get("phase"),
        "Aircraft.Category": body.get("aircraft_type"),
        "Weather.Condition": body.get("weather"),
        "Number.of.Engines": body.get("engines"),
    }])

    try:
        row["Number.of.Engines"] = pd.to_numeric(row["Number.of.Engines"], errors="coerce")
    except Exception:
        return jsonify({"error": "engines must be a number"}), 400

    row = prepare_features(row)
    row, _ = encode_features(row, encoders=MODEL_BUNDLE["encoders"])

    X = row[MODEL_BUNDLE["feature_order"]]

    model = MODEL_BUNDLE["model"]
    prediction = model.predict(X)[0]
    probabilities = model.predict_proba(X)[0]

    # Confidence = the model's own probability for the class it predicted,
    # not just "1.0 if correct" — this is what lets the frontend show a
    # meaningful percentage instead of a fake always-100% badge.
    class_index = list(model.classes_).index(prediction)
    confidence = round(float(probabilities[class_index]) * 100, 1)

    return jsonify({
        "prediction": prediction,
        "confidence": confidence,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5000)