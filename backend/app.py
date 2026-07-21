from flask import Flask, jsonify, request, Response
from flask_cors import CORS
import sqlite3
import pandas as pd
import joblib
import csv
import io
import os
import logging
from datetime import datetime
from functools import wraps
from werkzeug.exceptions import HTTPException
from train_model import prepare_features, encode_features

app = Flask(__name__)
CORS(app)

# ── Day 12: config from environment ────────────────────────────────────
# Falls back to the same defaults that were hardcoded through Day 8, so
# nothing breaks for anyone who hasn't copied .env.example → .env yet.
# python-dotenv isn't a dependency here on purpose: os.environ.get() alone
# is enough since Render (Week 3 deploy target) sets real env vars directly
# rather than shipping a .env file.
DB_PATH = os.environ.get("DB_PATH", "aviation.db")
MODEL_PATH = os.environ.get("MODEL_PATH", "model.pkl")
PORT = int(os.environ.get("PORT", 5000))

# ── ML model (Day 8) ───────────────────────────────────────────────────
# Loaded once at startup, not per-request — joblib.load reads a pickle
# file from disk, which is slow enough that doing it on every POST would
# add real latency to every prediction.
try:
    MODEL_BUNDLE = joblib.load(MODEL_PATH)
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


# ── Day 12: request logging ────────────────────────────────────────────
request_logger = logging.getLogger("request_logger")
request_logger.setLevel(logging.INFO)
_log_handler = logging.FileHandler("app.log")
_log_handler.setFormatter(logging.Formatter("%(message)s"))
request_logger.addHandler(_log_handler)


@app.after_request
def log_request(response):
    timestamp = datetime.utcnow().isoformat(timespec="seconds")
    request_logger.info(f"{timestamp} | {request.method} {request.path} | {response.status_code}")
    return response


# ── Day 12: in-memory response cache ───────────────────────────────────
# aviation.db is built once by the Day 2 pipeline and never written to by
# any endpoint in this app, so a cached response for a given filter
# combination never goes stale — a permanent dict with no TTL/eviction is
# the correct amount of complexity here, not a shortcut. Cache key is
# request.full_path, which includes the query string, so /api/summary and
# /api/summary?country=India are cached separately.
_response_cache = {}


def cache_response(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        cache_key = request.full_path
        if cache_key in _response_cache:
            return _response_cache[cache_key]
        result = f(*args, **kwargs)
        _response_cache[cache_key] = result
        return result
    return wrapper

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
@cache_response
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
@cache_response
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


# ── Day 9: aircraft family comparison ──────────────────────────────────
# Data check before writing this: Make comes straight from the raw NTSB
# export with wildly inconsistent casing — "CESSNA", "Cessna", and even
# lowercase variants all refer to the same manufacturer (grep the DB:
# ('CESSNA', 4597), ('Cessna', 4467) are two separate rows for what should
# be one family). Grouping on the raw column would silently split every
# major manufacturer's bar in two. We normalize to title case purely as the
# GROUP BY key; the roadmap never specified this, but without it the chart
# would just be wrong, not merely unpolished.
def normalize_make(make):
    if not make or not isinstance(make, str):
        return None
    cleaned = make.strip().title()
    return cleaned or None


@app.route("/api/aircraft/families", methods=["GET"])
@cache_response
def get_aircraft_families():
    where, params = parse_filters(request.args)
    limit = int(request.args.get("limit", 15))

    conn = get_db()
    query = f'SELECT Make, "Total.Fatal.Injuries" as fatalities FROM accidents {where}'
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    df["family"] = df["Make"].apply(normalize_make)
    # Rows with no manufacturer at all aren't a "family" — dropping them here
    # (rather than bucketing into "Unknown") keeps the bar chart meaningful;
    # unlike the causes pie chart, there's no fixed-slot contract a missing
    # bucket would break.
    df = df.dropna(subset=["family"])
    df["fatalities"] = pd.to_numeric(df["fatalities"], errors="coerce").fillna(0)

    grouped = (
        df.groupby("family")
        .agg(accidents=("family", "count"), fatalities=("fatalities", "sum"))
        .reset_index()
        .sort_values("accidents", ascending=False)
        .head(limit)
    )

    result = [
        {
            "family": row["family"],
            "accidents": int(row["accidents"]),
            "fatalities": int(row["fatalities"]),
        }
        for _, row in grouped.iterrows()
    ]
    return jsonify(result)


# ── Day 9: weather correlation ──────────────────────────────────────────
# Same "check the data before trusting the roadmap" habit as Day 7/8: the
# roadmap's frontend spec calls for a scatter plot of "visibility vs
# accident count," which implies a numeric visibility column (e.g. miles of
# visibility). PRAGMA table_info(accidents) has no such column — the only
# weather field in this dataset is Weather.Condition, a 3-way categorical
# (VMC / IMC / Unknown), not a continuous number. There is nothing to build
# a scatter plot's x-axis out of.
# Rather than fabricate a numeric visibility value, this endpoint returns
# accident count AND fatality rate per weather condition, which is the
# closest real correlation the data actually supports — Intern A's chart
# becomes a bar/grouped-bar instead of a scatter. Flagging this the same way
# the Day 11 narrative-field mismatch was flagged on Day 7, so it isn't a
# surprise mid-sprint.
def normalize_weather(value):
    if not value or not isinstance(value, str):
        return "Unknown"
    text = value.strip().upper()
    if text == "VMC":
        return "VMC"
    if text == "IMC":
        return "IMC"
    return "Unknown"  # covers "UNK", "Unk", and genuinely missing values


@app.route("/api/weather/correlation", methods=["GET"])
@cache_response
def get_weather_correlation():
    where, params = parse_filters(request.args)

    conn = get_db()
    query = f'''
        SELECT "Weather.Condition" as weather, "Injury.Severity" as severity
        FROM accidents {where}
    '''
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    df["weather_group"] = df["weather"].apply(normalize_weather)
    df["is_fatal"] = df["severity"].fillna("").str.lower().str.startswith("fatal")

    grouped = (
        df.groupby("weather_group")
        .agg(accident_count=("weather_group", "count"), fatal_count=("is_fatal", "sum"))
        .reset_index()
    )

    result = []
    for _, row in grouped.iterrows():
        accident_count = int(row["accident_count"])
        fatal_count = int(row["fatal_count"])
        fatality_rate = round((fatal_count / accident_count) * 100, 1) if accident_count else 0.0
        result.append({
            "weather_condition": row["weather_group"],
            "accident_count": accident_count,
            "fatal_count": fatal_count,
            "fatality_rate": fatality_rate,
        })

    # Fixed display order (VMC, IMC, Unknown) for the same reason /api/causes
    # hardcodes its category order — a stable order means the frontend can
    # render consistent bar positions/colors every time instead of whatever
    # order groupby happened to return.
    order = {"VMC": 0, "IMC": 1, "Unknown": 2}
    result.sort(key=lambda r: order.get(r["weather_condition"], 3))

    return jsonify(result)


# ── Day 9: airport stats ────────────────────────────────────────────────
# Airport.Name isn't a clean list of named airports — a lot of accidents
# happen off-airport, and NTSB records that with placeholder text rather
# than leaving the field null: "Private", "Private Airstrip", "NONE", "PVT",
# etc. all showed up in a quick `GROUP BY "Airport.Name"` check. Left in,
# these placeholders would dominate a "top 20 airports" ranking with
# meaningless entries. They're excluded below so the ranking reflects real,
# named airports only.
AIRPORT_PLACEHOLDER_VALUES = {
    "private", "private airstrip", "private strip", "none", "n/a", "na",
    "pvt", "unknown", "personal strip", "not reported", "off airport",
    "off airport/airstrip",
}


@app.route("/api/airports/stats", methods=["GET"])
@cache_response
def get_airport_stats():
    country = request.args.get("country")
    year = request.args.get("year")
    limit = int(request.args.get("limit", 20))

    filters = ['"Airport.Name" IS NOT NULL']
    params = []
    if country:
        filters.append("Country = ?")
        params.append(country)
    if year:
        filters.append("year = ?")
        params.append(int(year))
    where = "WHERE " + " AND ".join(filters)

    conn = get_db()
    query = f'SELECT "Airport.Name" as airport, Country as country FROM accidents {where}'
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()

    df["airport_clean"] = df["airport"].str.strip()
    is_placeholder = df["airport_clean"].str.lower().isin(AIRPORT_PLACEHOLDER_VALUES)
    df = df[~is_placeholder & (df["airport_clean"] != "")]

    # Grouped by (airport, country), not airport name alone — the same
    # airport name could theoretically exist in two countries, and the
    # frontend's click-to-filter behavior (airport row → sets Country
    # filter) needs a single, unambiguous country per row anyway.
    grouped = (
        df.groupby(["airport_clean", "country"])
        .size()
        .reset_index(name="incident_count")
        .sort_values("incident_count", ascending=False)
        .head(limit)
    )

    result = [
        {
            "airport": row["airport_clean"],
            "country": row["country"],
            "incident_count": int(row["incident_count"]),
        }
        for _, row in grouped.iterrows()
    ]
    return jsonify(result)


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


# ── Day 11: accident detail endpoint ───────────────────────────────────
@app.route("/api/accidents/<accident_id>", methods=["GET"])
def get_accident_detail(accident_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            "Event.Id" as id,
            "Event.Date" as date,
            Make as make,
            Model as model,
            "Aircraft.Category" as aircraft_type,
            "Broad.phase.of.flight" as phase,
            Location as city,
            Country as country,
            "Injury.Severity" as severity,
            "Total.Fatal.Injuries" as fatalities,
            "Total.Serious.Injuries" as serious_injuries,
            "Total.Minor.Injuries" as minor_injuries,
            "Weather.Condition" as weather,
            "Airport.Name" as airport,
            "Report.Status" as report_status,
            Latitude as lat,
            Longitude as lon
        FROM accidents
        WHERE "Event.Id" = ?
        """,
        (accident_id,),
    )
    row = cursor.fetchone()
    conn.close()

    # Roadmap explicitly asks for a 404 with a JSON error body here, not a
    # bare empty response — this is the one endpoint in the whole API keyed
    # by a single record, so "not found" is a real, expected case (a bad
    # link, a stale bookmark, a typo'd id), not an edge case to shrug off.
    if row is None:
        return jsonify({"error": f"No accident found with id '{accident_id}'"}), 404

    d = dict(row)

    # Same make+model join used in the Day 7 timeline endpoint, kept
    # consistent here so the frontend doesn't need two different ways of
    # rendering "aircraft" depending on which page it's on.
    make = (d.pop("make") or "").strip()
    model = (d.pop("model") or "").strip()
    d["aircraft_make"] = make or None
    d["aircraft_model"] = model or None

    # "Total Injuries" isn't a single column in this dataset — it's
    # Total.Serious.Injuries + Total.Minor.Injuries (fatalities are tracked
    # separately). Both can be NULL, so each is coerced to 0 before summing;
    # summing two NaNs directly would propagate NaN instead of giving 0.
    serious = d.pop("serious_injuries")
    minor = d.pop("minor_injuries")
    serious = float(serious) if serious not in (None, "") else 0.0
    minor = float(minor) if minor not in (None, "") else 0.0
    d["injuries"] = int(serious + minor)

    d["fatalities"] = int(d["fatalities"]) if d["fatalities"] not in (None, "") else 0

    # Cause category reuses the exact same categorize_cause() from Day 7 —
    # one classifier, used everywhere a cause bucket is needed, so the
    # detail page's cause badge always agrees with the pie chart's buckets.
    report_status = d.pop("report_status")
    d["cause_category"] = categorize_cause(report_status)

    # Same narrative gap flagged on Day 7/8: there is no dedicated narrative
    # column in this dataset. Report.Status holds the full probable-cause
    # sentence for closed investigations and a placeholder otherwise. We
    # surface the real sentence as `narrative` when it's genuinely narrative
    # text, and null when it's just a status placeholder — so the frontend's
    # narrative card can show "Narrative not available" instead of literally
    # printing the word "Foreign" or "Probable Cause" as if it were prose.
    if (
        report_status
        and isinstance(report_status, str)
        and report_status.strip().lower() not in NON_NARRATIVE_VALUES
    ):
        d["narrative"] = report_status.strip()
    else:
        d["narrative"] = None

    # Lat/Longitude were loaded into SQLite as TEXT, not REAL (Day 2's
    # to_sql() inferred column types from the cleaned CSV, and pandas had
    # already written them out as plain strings). They *look* numeric
    # ("36.922223") but jsonify() would return them as JSON strings, not
    # numbers, and React-Leaflet's <Marker position={[lat, lon]}> expects
    # actual numbers. Explicit float() conversion here is what prevents the
    # mini-map on the detail page from silently failing to place its pin.
    try:
        d["lat"] = float(d["lat"]) if d["lat"] not in (None, "") else None
        d["lon"] = float(d["lon"]) if d["lon"] not in (None, "") else None
    except (TypeError, ValueError):
        d["lat"] = None
        d["lon"] = None

    return jsonify(d)


# ── Day 11: CSV export ─────────────────────────────────────────────────
@app.route("/api/accidents/export", methods=["GET"])
def export_accidents_csv():
    where, params = parse_filters(request.args)

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        f"""
        SELECT
            "Event.Id" as id,
            "Event.Date" as date,
            Make as make,
            Model as model,
            "Aircraft.Category" as aircraft_type,
            "Broad.phase.of.flight" as phase,
            Location as location,
            Country as country,
            "Injury.Severity" as severity,
            "Total.Fatal.Injuries" as fatalities,
            "Weather.Condition" as weather
        FROM accidents {where}
        ORDER BY "Event.Date" DESC
        """,
        params,
    )
    rows = cursor.fetchall()
    conn.close()

    columns = [
        "id", "date", "make", "model", "aircraft_type", "phase",
        "location", "country", "severity", "fatalities", "weather",
    ]

    # Building the CSV in an in-memory buffer (io.StringIO) rather than a
    # temp file on disk — this endpoint can be hit concurrently by multiple
    # users applying different filters, and there's no need to touch the
    # filesystem (or clean up afterward) just to hand back a string.
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for row in rows:
        d = dict(row)
        # csv.writer writes Python None as an empty string automatically,
        # which is exactly "return null not an error for empty fields" —
        # the same graceful-null-handling requirement as every other
        # endpoint, just satisfied by CSV's native empty-cell convention
        # instead of JSON's null.
        writer.writerow([d.get(col) for col in columns])

    response = Response(buffer.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=accidents_export.csv"
    return response


# ── Day 11: global error handling ──────────────────────────────────────
# parse_filters() calls int(year) directly — a malformed ?year=abc from the
# URL bar (not just from well-behaved frontend code) would otherwise raise
# an uncaught ValueError and Flask would turn that into a generic, useless
# HTML 500 page. Registering a handler for the exception class, rather than
# wrapping every route's body in its own try/except, means every endpoint
# that filters by year gets this for free — the same "fix it once in the
# shared place" principle as the Day 6 parse_filters() helper itself.
@app.errorhandler(ValueError)
def handle_value_error(e):
    return jsonify({"error": f"Invalid request parameter: {e}"}), 400


# Flask/Werkzeug's own HTTPException (used internally for aborts, and for
# the 404s this app already returns intentionally) must be excluded from
# the catch-all below, or a deliberate `return ..., 404` would get
# re-wrapped into a generic 500 — the opposite of what "proper status
# codes" means.
@app.errorhandler(Exception)
def handle_unexpected_error(e):
    if isinstance(e, HTTPException):
        return e
    app.logger.error(f"Unhandled exception on {request.path}: {e}")
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=PORT)