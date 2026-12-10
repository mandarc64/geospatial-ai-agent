import math
import os
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

load_dotenv()
PLACES = {"sacramento": (38.5816, -121.4944),
          "san francisco": (37.7749, -122.4194),
          "los angeles": (34.0522, -118.2437)}

def resolve(location: str) -> tuple[float, float]:
    if not isinstance(location, str):
        raise ValueError("Location must be text.")
    key = location.strip().lower()
    if key in PLACES:
        return PLACES[key]
    try:
        lat, lon = map(float, key.split(","))
    except ValueError:
        raise ValueError("Use a supported city or latitude,longitude.")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Coordinates outside valid range.")
    return lat, lon

def query(location: str, limit: int, radius_km=None) -> dict:
    lat, lon = resolve(location)
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be an integer from 1 to 100.")
    params = [lon, lat]
    sql = """WITH origin AS (
      SELECT ST_SetSRID(ST_MakePoint(%s, %s),4326)::geography AS g
    ) SELECT ident, name, airport_type, latitude, longitude,
      ST_Distance(geog, g) / 1000.0 AS distance_km
      FROM airports CROSS JOIN origin"""
    if radius_km is not None:
        if (type(radius_km) not in (int, float) or
            not math.isfinite(radius_km) or not 0 < radius_km <= 500):
            raise ValueError("Radius must be between 0 and 500 km.")
        sql += " WHERE ST_DWithin(geog, g, %s)"
        params.append(radius_km * 1000)
    sql += " ORDER BY distance_km, ident LIMIT %s"
    params.append(limit)
    with psycopg.connect(os.environ["READ_DSN"], row_factory=dict_row,
                         connect_timeout=5) as db:
        rows = db.execute(sql, params).fetchall()
    return {"origin": [lat, lon], "radius_km": radius_km,
            "limit": limit, "rows": rows}

def airports_within_radius(location: str, radius_km: float,
                           limit: int = 100) -> dict:
    """Find airports within radius_km of a supported city or lat,lon.
    Args:
        location: Sacramento, San Francisco, Los Angeles, or lat,lon.
        radius_km: Search radius in kilometers, greater than 0 to 500.
        limit: Maximum returned airports, 1 to 100.
    """
    if radius_km is None:
        raise ValueError("Radius is required.")
    return query(location, limit, radius_km)

def nearest_airports(location: str, limit: int = 5) -> dict:
    """Find nearest airports to a supported city or lat,lon.
    Args:
        location: Sacramento, San Francisco, Los Angeles, or lat,lon.
        limit: Number of nearest airports, 1 to 100.
    """
    return query(location, limit)
