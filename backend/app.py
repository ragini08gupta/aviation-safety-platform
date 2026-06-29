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
    country = request.args.get("country")
    year = request.args.get("year")
    aircraft_type = request.args.get("aircraft_type")
    severity = request.args.get("severity")
    phase = request.args.get("phase")

    filters = []
    params = []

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
    country = request.args.get("country")
    year = request.args.get("year")
    aircraft_type = request.args.get("aircraft_type")
    severity = request.args.get("severity")
    phase = request.args.get("phase")
    limit = int(request.args.get("limit", 5000))

    filters = []
    params = []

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

    filters.append("Latitude IS NOT NULL")
    filters.append("Longitude IS NOT NULL")

    where = "WHERE " + " AND ".join(filters)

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


if __name__ == "__main__":
    app.run(debug=True, port=5000)