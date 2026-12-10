import pytest
from types import SimpleNamespace as NS
from unittest.mock import Mock, MagicMock
import agent
import spatial_tools as spatial

@pytest.mark.parametrize('location,expected', [
    (' Sacramento ', (38.5816, -121.4944)),
    ('SAN FRANCISCO', (37.7749, -122.4194)),
    ('38.5816,-121.4944', (38.5816, -121.4944)),
    ('-90,180', (-90.0, 180.0)),
])
def test_resolve(location, expected):
    assert spatial.resolve(location) == expected

@pytest.mark.parametrize('location', [
    None, 123, 'Paris', '95,10', '10,181', 'nan,1',
    '1,inf', '1,2,3', '', '0; DROP TABLE airports',
])
def test_invalid_location(location):
    with pytest.raises(ValueError):
        spatial.resolve(location)

@pytest.mark.parametrize('radius', [
    None, -1, 0, 501, float('nan'), float('inf'), True, '50',
])
def test_invalid_radius_before_database(radius, monkeypatch):
    connect = Mock(side_effect=AssertionError('Database must not be called'))
    monkeypatch.setattr(spatial.psycopg, 'connect', connect)
    with pytest.raises(ValueError):
        spatial.airports_within_radius('Sacramento', radius)
    connect.assert_not_called()

@pytest.mark.parametrize('limit', [0, 101, True, 1.5, '5', None])
def test_invalid_limit(limit):
    with pytest.raises(ValueError):
        spatial.nearest_airports('Sacramento', limit)

@pytest.mark.parametrize('radius', [None, 50, 500])
def test_query_parameters(radius, monkeypatch):
    connect = MagicMock()
    db = connect.return_value.__enter__.return_value
    db.execute.return_value.fetchall.return_value = []
    monkeypatch.setattr(spatial.psycopg, 'connect', connect)
    monkeypatch.setenv('READ_DSN', 'postgresql://test')
    result = spatial.query('Sacramento', 5, radius)
    sql, params = db.execute.call_args.args
    expected = [-121.4944, 38.5816]
    if radius is not None:
        expected.append(radius * 1000)
        assert 'ST_DWithin(geog, g, %s)' in sql
    else:
        assert 'ST_DWithin' not in sql
    assert params == expected + [5]
    assert 'ORDER BY distance_km, ident LIMIT %s' in sql
    assert result['origin'] == [38.5816, -121.4944]
    assert result['rows'] == []

def call(name, args):
    return NS(function=NS(name=name, arguments=args))

@pytest.mark.parametrize('calls', [
    [], [call('delete_table', {})],
    [call('nearest_airports', {}), call('nearest_airports', {})],
])
def test_reject_unavailable_or_multiple_tools(calls):
    assert 'error' in agent.dispatch(calls)

@pytest.mark.parametrize('args', [
    {}, {'location': 'Paris'}, {'location': 'Sacramento', 'sql': 'DROP'},
    {'location': 'Sacramento', 'limit': True}, 'not an object',
])
def test_reject_bad_tool_arguments(args):
    assert 'error' in agent.dispatch([call('nearest_airports', args)])

def test_dispatch_preserves_database_results(monkeypatch):
    rows = [{'ident': 'TEST', 'distance_km': 1.25}]
    tool = Mock(return_value={'rows': rows})
    monkeypatch.setitem(agent.TOOLS, 'nearest_airports', tool)
    result = agent.dispatch([call('nearest_airports',
                                  {'location': 'Sacramento', 'limit': 1})])
    assert result['rows'] is rows
    assert result['interpretation']['tool'] == 'nearest_airports'
    tool.assert_called_once_with(location='Sacramento', limit=1)

@pytest.mark.parametrize('question', [None, '', '  ', 'x' * 501])
def test_invalid_question(question):
    assert 'error' in agent.run_agent(question)

