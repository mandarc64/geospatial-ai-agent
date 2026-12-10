import csv
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
TYPES = {"small_airport", "medium_airport", "large_airport"}
rows = []
with open("data/airports.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        if r["iso_country"] != "US" or r["type"] not in TYPES:
            continue
        try:
            lat, lon = float(r["latitude_deg"]), float(r["longitude_deg"])
        except (ValueError, TypeError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        rows.append((r["ident"], r["name"], r["type"],
                     r["municipality"], lat, lon))
if not rows:
    raise ValueError("No valid airport rows; existing data left unchanged.")
with psycopg.connect(os.environ["ADMIN_DSN"], connect_timeout=5) as conn:
    conn.execute("TRUNCATE airports")
    with conn.cursor().copy("COPY airports (ident, name, airport_type, "
                            "municipality, latitude, longitude) FROM STDIN") as c:
        for row in rows:
            c.write_row(row)
    conn.execute("ANALYZE airports")
print(f"Imported {len(rows)} airports")

