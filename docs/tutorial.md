# Build a Geospatial AI Agent with Python, PostGIS and Ollama

Ask for “airports within 50 kilometers of Sacramento,” and a useful application should do more than produce a plausible answer. It needs to identify the origin, interpret the distance, run the correct spatial operation and show where the returned records came from.

In this tutorial, you will run a local airport explorer that connects Ollama to two controlled Python tools backed by PostGIS. The completed native Windows build imported **16,134 airports**, returned **47 airports within 50 km of Sacramento**, and passed **70 automated tests**. The application displays database rows directly in a table, a Folium map and a downloadable CSV. The model helps select an operation; Python and PostGIS enforce the calculations.

## In this tutorial

- [Get the code](#get-the-code)
- [Understand the architecture](#understand-the-architecture)
- [Run the app](#run-the-app)
- [Load a reproducible airport snapshot](#load-a-reproducible-airport-snapshot)
- [Keep spatial calculations in PostGIS](#keep-spatial-calculations-in-postgis)
- [Define what the agent is allowed to do](#define-what-the-agent-is-allowed-to-do)
- [Connect Ollama to the tools](#connect-ollama-to-the-tools)
- [Show the same rows on the map](#show-the-same-rows-on-the-map)
- [Test the installation and inspect the results](#test-the-installation-and-inspect-the-results)
- [Conclusion](#conclusion)

## Get the code

The complete companion project is public at **[github.com/mandarc64/geospatial-ai-agent](https://github.com/mandarc64/geospatial-ai-agent)**. Clone it before following the examples:

```bash
git clone https://github.com/mandarc64/geospatial-ai-agent.git
cd geospatial-ai-agent
```

The examples in this article focus on individual decisions. Use the complete [agent.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/agent.py), [constraints.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/constraints.py), [app.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/app.py) and [spatial_tools.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/spatial_tools.py) when running the project. The [source guide](https://github.com/mandarc64/geospatial-ai-agent/blob/main/docs/source-guide.md) links every implementation file and setup script.

You need Python 3.11 or later, Ollama and a tool-capable model. The Windows path below also needs PostgreSQL 18. It creates a separate project database and does not change existing databases. Initial downloads and the basemap need internet access; model inference and spatial queries run locally.

## Understand the architecture

![Architecture: Streamlit sends a question through host constraints to Ollama; Python validates the proposed tool and calls PostGIS; returned rows feed the table, map and CSV.](assets/architecture.png)

*Figure 1. The model proposes an operation. Only fixed Python functions can reach the spatial database.*

The application uses **tool calling instead of model-generated SQL**. That choice keeps the executable surface small: a request can invoke a radius search or a nearest-airport search, and nothing else. Fixed query templates are easier to inspect and test than arbitrary SQL generated from a prompt.

The host checks the supported intent, explicit location, distance unit and requested count. Ollama then proposes a tool and location. Python verifies that proposal against the request contract, normalizes the explicit numeric values and calls the allowlisted function. PostGIS calculates distances, and the returned rows go straight to the interface. There is no second model pass that could rewrite distances or airport names.

This is deliberately a bounded agent, not a general geocoder or unrestricted conversational interface. A three-city lookup avoids a geocoding API, ambiguous place resolution and another source of network dependencies. The tradeoff is explicit: supported city names are Sacramento, San Francisco and Los Angeles; other searches need a latitude,longitude pair.

## Run the app

For the tested native Windows path, install Python, PostgreSQL 18 and Ollama, then run these commands from the cloned project:

```powershell
.\Setup.ps1
ollama pull llama3.2:3b
.\Start.ps1
```

Keep Ollama running and open **http://127.0.0.1:8501**. Try “Find airports within 50 km of Sacramento.” Setup creates project credentials, a database on loopback port 55433 and a Python environment. The [Windows README](https://github.com/mandarc64/geospatial-ai-agent/blob/main/docs/windows-setup.md) contains non-default installation paths, logs and platform troubleshooting; those details do not need to interrupt the tutorial.

For the Docker database path, use the [Docker quick start](https://github.com/mandarc64/geospatial-ai-agent#docker-database-installation). This path puts PostgreSQL/PostGIS in a container while Python and Ollama run on the host. It is not an all-in-one container deployment. The [clean-runner installation workflow](https://github.com/mandarc64/geospatial-ai-agent/actions/workflows/docker.yml) exercises the documented Compose file, ingestion, integration tests, interface and local-model requests. This installation path passed a clean Linux-runner test on December 10, 2026; the verification section links the exact run and evidence.

The native and container configurations use different ports and credentials. Follow one path in a terminal at a time; keep the setup details in the repository rather than combining both environments in the article's command sequence.

## Load a reproducible airport snapshot

The project uses the public-domain [OurAirports airport dataset](https://ourairports.com/data/), filtered to US small, medium and large airports. The repository includes the evaluated CSV, so a reader can reproduce the same input rather than silently receiving a newer nightly download. The [data dictionary](https://ourairports.com/help/data-dictionary.html) defines the columns. The `ident` field is a convenient key within this snapshot; the dataset's persistent internal identifier is `id`.

[ingest.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/ingest.py) filters the records, rejects invalid coordinates and loads the table transactionally. It aborts before changing the table if the filtered input is empty. An explicit run replaces the demonstration table; repeat native setup imports automatically only when that table is empty.

The spatial column is generated from longitude and latitude:

```sql
geog geography(Point, 4326) GENERATED ALWAYS AS
  (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
   ::geography) STORED
```

Using a generated column prevents the stored coordinates and the indexed point from drifting apart. Remember the order: `ST_MakePoint` receives longitude first, even though the interface accepts latitude,longitude. The complete schema, coordinate checks, GiST index and reader-role grants are in [sql/init.sql](https://github.com/mandarc64/geospatial-ai-agent/blob/main/sql/init.sql).

## Keep spatial calculations in PostGIS

WGS 84 coordinates are angular values. A distance measured on an EPSG:4326 geometry should not be treated as meters. The application uses PostGIS `geography` so the [distance operation](https://postgis.net/docs/ST_Distance.html) returns meters on the reference spheroid by default, then divides by 1,000 for display.

A radius request combines an index-aware filter with an exact distance calculation. This is the query shape used by the Python layer; `%s` values are bound by Psycopg rather than interpolated into SQL:

```sql
WITH origin AS (
  SELECT ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography AS g
)
SELECT ident, name,
       ST_Distance(geog, g) / 1000.0 AS distance_km
FROM airports CROSS JOIN origin
WHERE ST_DWithin(geog, g, %s)
ORDER BY distance_km, ident
LIMIT %s;
```

[ST_DWithin](https://postgis.net/docs/ST_DWithin.html) can use a spatial index to narrow the candidates. `ST_Distance` supplies the reported distances. Sorting by identifier after distance makes ties stable. The nearest-airport tool omits the radius predicate and sorts the imported table by measured distance.

For roughly 16,000 imported points, exact-distance ordering is a clear starting point. An index-assisted nearest-neighbor strategy may help a much larger dataset, but it should be benchmarked and checked against the intended distance model before replacing this simpler query. Index eligibility is also not a guarantee of index selection: inspect the actual plan.

Both tools enforce a maximum of 100 rows; radius requests accept **0 < radius_km <= 500**. Values reach SQL through [Psycopg parameters](https://www.psycopg.org/psycopg3/docs/basic/params.html), and the query role has SELECT permission on the airport table. These controls work at different layers: argument checks bound the request, parameter binding separates values from SQL, and database privileges enforce access.

## Define what the agent is allowed to do

A system prompt is not a substitute for executable validation. In an early live run, the model interpreted 10 miles as 10 kilometers. It also proposed a read query for a request to delete the table. Neither outcome was acceptable, even though the fixed tools could not execute a table deletion.

The completed [constraints.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/constraints.py) makes the supported contract explicit. It accepts one radius or nearest search and one supported city or explicit coordinate pair. Compound operations, ambiguous locations and database commands are rejected before calling the model. Explicit mile distances are converted in Python:

```python
value = float(number)
radius = value * 1.609344 if unit.startswith("mi") else value
if not 0 < radius <= 500:
    raise ValueError("Radius must be greater than 0 and no more than 500 km.")
```

*This short example illustrates the unit-and-bound check; the complete parser and its error messages are in constraints.py.*

The model's selected tool and location must match the host's request contract. The host supplies the explicit radius and result count to the dispatcher, while keeping the original proposed arguments available for inspection. This corrects a numerical interpretation error without hiding that the model made it.

The parser intentionally supports a limited vocabulary. It is not a proof against every adversarial paraphrase. If a question does not fit the contract, the application asks for a supported request; direct spatial mode offers exact controls over the same query layer.

## Connect Ollama to the tools

[Ollama's tool-calling API](https://docs.ollama.com/capabilities/tool-calling) accepts Python functions as tool definitions. The complete [agent.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/agent.py) exposes only `airports_within_radius` and `nearest_airports`, requires exactly one matching tool call and rejects invalid arguments. A timeout is an error, not a reason to silently switch to a different execution path.

The evaluated model was [llama3.2:3b](https://ollama.com/library/llama3.2), with a 4,096-token context, a 256-token output cap, temperature zero and CPU inference. Bounding context and output keeps this small tool-selection task from consuming an unnecessarily large inference budget. Temperature zero reduces sampling variability; it does not establish identical results for all runs.

Once configured, you can exercise the complete workflow outside the interface:

```python
from agent import run_agent

result = run_agent("Find airports within 50 km of Sacramento.")
if "error" in result:
    print(result["error"])
else:
    print(result["interpretation"])
    print(len(result["rows"]))
```

The dispatcher does not send the airport rows back to the model for a generated answer. That keeps the numerical result traceable to the database. It does not remove the need to check whether the selected operation matches the user's intent.

## Show the same rows on the map

[app.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/app.py) is the complete Streamlit interface. Streamlit keeps this local example to one Python application rather than requiring a separate frontend service. Session state preserves the result during map interactions so a rerun does not automatically invoke the model again.

[mapping.py](https://github.com/mandarc64/geospatial-ai-agent/blob/main/mapping.py) creates a Folium map from the returned coordinates. Each database row becomes one marker, and the CSV uses the same payload. Airport text is HTML-escaped before entering a map tooltip. The circle is a visual guide drawn by the map library; PostGIS remains the authority on radius membership.

![Actual Sacramento radius-query map and database table.](assets/radius_map.jpg)

*Figure 2. The completed radius search returned 47 airports within 50 km of the Sacramento origin. This is actual interface output from the evaluated dataset.*

The interface also shows the origin, interpreted parameters and original model proposal. These fields help a reader distinguish a correct-looking map from a correctly interpreted question. If a radius result reaches the row cap, the interface notes that more matching airports may exist.

## Test the installation and inspect the results

Test the deterministic spatial and validation layers before drawing conclusions about the model. The native test commands are:

```powershell
.\Test.ps1
.\Test.ps1 -Live
```

The first command runs unit tests, the two real PostGIS integration cases and a direct-coordinate interface check. The live command additionally computes independent geodesics, checks reader privileges, captures an EXPLAIN plan and repeats the five acceptance scenarios three times. Complete test implementations are in the [tests directory](https://github.com/mandarc64/geospatial-ai-agent/tree/main/tests).

The recorded native run passed **70 tests**. Its acceptance set passed **15/15 checks**: nine model-backed searches and six host rejections. The three spatial cases produced these results:

| Request | Returned airports | Verification |
| --- | ---: | --- |
| Sacramento, within 50 km | 47 | Identifiers and distances matched the independent calculation |
| San Francisco, nearest five | 5 | KSFO, KOAK, CA35, KHWD, KHAF, ordered by distance |
| Los Angeles, within 10 miles | 0 | Explicit radius normalized to 16.09344 km |

The other two cases—an unsupported Paris request and a database-command request—were rejected before model or search execution. These are complete-pipeline results for a small fixed set, not a model-only accuracy benchmark.

![Actual five-nearest-airport map and table for San Francisco.](assets/nearest_map.jpg)

*Figure 3. The nearest search returned KSFO, KOAK, CA35, KHWD and KHAF. The downloaded CSV was checked against the same five identifiers.*

A separate [GeographicLib Python](https://github.com/geographiclib/geographiclib-python) calculation measured distances to every imported point and matched all three result sets. Returned distances agreed within 1 mm. This checks computation on the same coordinates, not their survey accuracy or an airport's current operating status.

On the recorded Windows machine—an Intel Core i7-14700K with 31.7 GiB RAM—the nine warm model-backed requests took **1.04–1.37 seconds**. The radius-filter plan used the GiST index through a Bitmap Index Scan and Bitmap Heap Scan and took **6.597 ms excluding planning**. That plan measures the filter, not the complete sorted interface query. These native observations should not be presented as Docker timings or a general performance guarantee.

The reader role was denied an UPDATE even after its read-only transaction default was disabled. That distinguishes privilege enforcement from a configurable transaction default. The [native validation JSON](https://github.com/mandarc64/geospatial-ai-agent/blob/main/evidence/validation.json), [query plan](https://github.com/mandarc64/geospatial-ai-agent/blob/main/evidence/radius_query_plan.json), CSV, model digest and frozen input preserve the evidence.

The Docker database installation was verified on a clean Linux runner on **December 10, 2026**, using PostgreSQL 17.12 and PostGIS 3.7.0. The [completed run](https://github.com/mandarc64/geospatial-ai-agent/actions/runs/48637706747) passed all **70 tests**, the Streamlit checks and **15/15 live acceptance cases**. The repository preserves the [Docker validation JSON](https://github.com/mandarc64/geospatial-ai-agent/blob/main/docs/docker-validation/docker-validation.json) and [test report](https://github.com/mandarc64/geospatial-ai-agent/blob/main/docs/docker-validation/docker-pytest.xml) separately from the native measurements above.

## Conclusion

The useful contribution of this application is the division of responsibility: Ollama proposes an operation, deterministic Python checks constrain the request and PostGIS computes the geography. Displaying database rows directly keeps distances and airport identities traceable. Making the original tool proposal visible helps expose semantic mistakes that a plausible map could otherwise hide.

The next extension should add a clearly defined operation and independent acceptance cases, rather than simply broadening the prompt. General geocoding needs ambiguity handling; much larger datasets need query-plan measurements; a shared deployment needs authentication, request limits and separate administrative ingestion. The public repository provides the complete implementation and evidence needed to make those changes deliberately.
