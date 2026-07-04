from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

DB_PATH = "aviation.db"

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
        filters.append('"Injury.Severity" LIKE ?')
        params.append(f"%{severity}%")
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


if __name__ == "__main__":
    app.run(debug=True, port=5000)