import os
import pytest
from spatial_tools import airports_within_radius, nearest_airports

pytestmark = pytest.mark.skipif(
    os.getenv('RUN_DB_TESTS') != '1', reason='Set RUN_DB_TESTS=1 with loaded DB')

def test_radius_integration():
    rows = airports_within_radius('Sacramento', 50)['rows']
    assert rows
    assert all(r['distance_km'] <= 50.000001 for r in rows)
    keys = [(r['distance_km'], r['ident']) for r in rows]
    assert keys == sorted(keys)

def test_nearest_integration():
    rows = nearest_airports('Sacramento', 5)['rows']
    assert len(rows) == 5
    keys = [(r['distance_km'], r['ident']) for r in rows]
    assert keys == sorted(keys)
