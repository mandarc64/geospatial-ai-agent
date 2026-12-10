# GeoAI Airport Explorer

A local natural-language airport explorer built with Python, PostGIS and Ollama. Streamlit shows the exact database results in a Folium map and a downloadable table.

[Read the tutorial](docs/tutorial.md) · [Complete source guide](docs/source-guide.md) · [Docker installation runs](https://github.com/mandarc64/geospatial-ai-agent/actions/workflows/docker.yml)

## Quick start on Windows

Prerequisites: Python 3.11+, PostgreSQL 18 and Ollama.

```powershell
git clone https://github.com/mandarc64/geospatial-ai-agent.git
cd geospatial-ai-agent
.\Setup.ps1
ollama pull llama3.2:3b
.\Start.ps1
```

Open http://127.0.0.1:8501. Setup creates a separate project database and leaves existing databases untouched. See [Windows setup and troubleshooting](docs/windows-setup.md) for non-default paths, runtime details and logs.

## Docker database installation

This path runs PostgreSQL/PostGIS in Docker and Python/Ollama on the host. It is not an all-in-one container deployment. Use a Python virtual environment and a terminal whose environment variables override any native .env.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export ADMIN_DSN=postgresql://geo_admin:local_admin_change_me@127.0.0.1:5433/geoai
export READ_DSN=postgresql://geo_reader:local_reader_change_me@127.0.0.1:5433/geoai
export OLLAMA_HOST=http://127.0.0.1:11434
export OLLAMA_MODEL=llama3.2:3b
docker compose up -d --wait
python ingest.py
ollama pull llama3.2:3b
python -m streamlit run app.py
```

Keep Ollama running. On Windows PowerShell, use `$env:ADMIN_DSN="..."` and the equivalent variables instead of export. The native cluster uses port 55433; the container uses 5433. Container init SQL runs only on a new volume. `docker compose down` stops the test environment and keeps its data volume. Do not remove an existing data volume as an installation shortcut.

The [Docker workflow](.github/workflows/docker.yml) starts the documented Compose file on a clean Linux runner, imports the frozen data, runs unit and PostGIS integration tests, checks Streamlit, and exercises the local model. The [December 10, 2026 run](https://github.com/mandarc64/geospatial-ai-agent/actions/runs/48637706747) succeeded with 70 tests and 15/15 live acceptance cases. [Recorded Docker evidence](docs/docker-validation) is kept separately from native measurements.

## Try these searches

- Find airports within 50 km of Sacramento.
- Find the five nearest airports to San Francisco.
- Find airports within 10 miles of Los Angeles.
- Find airports within 25 km of 38.5816,-121.4944.

The host supports one radius or nearest query, one explicit supported location, a radius no greater than 500 km and at most 100 results. Supported cities are Sacramento, San Francisco and Los Angeles; explicit latitude,longitude also works. Counts can be digits or words from one to one hundred. Direct spatial mode exposes the same query layer without using a model.

## Complete implementation

The repository includes complete [agent.py](agent.py), [constraints.py](constraints.py), [app.py](app.py), [spatial_tools.py](spatial_tools.py), [mapping.py](mapping.py) and [setup scripts](docs/source-guide.md). Tutorial excerpts are labeled and link to their complete files.

The model proposes a tool and location. The host checks them against the bounded request contract, converts explicit units and binds values into fixed SQL. Results go directly to the table, map and CSV. Model failures are shown as errors; there is no hidden direct-query fallback.

## Verify the installation

Native Windows:

```powershell
.\Test.ps1
.\Test.ps1 -Live
```

Docker database, from the configured host environment:

```bash
RUN_DB_TESTS=1 python -m pytest -q
python tests/check_ui.py
python tests/validate_system.py
```

The [recorded native run](docs/local-validation.md) imported 16,134 airports, passed 70 tests and passed 15 complete-pipeline acceptance checks. The [frozen input](data/airports.csv), [raw validation](evidence/validation.json), [query plan](evidence/radius_query_plan.json) and actual screenshots preserve that run. Native warm-request timings are not Docker performance measurements.

## Data and limits

OurAirports releases its data to the public domain without accuracy guarantees. The included snapshot is filtered during import to US small, medium and large airports. CSV SHA-256: `f936b228812bb74ade92d0e07e9d1a2ebd45ace1840d366035c032eefc961801`.

The application does not establish airport operational status or route suitability. Distances are surface geodesics. Basemap tiles use external services. The bounded parser is not a general geocoder or proof against every adversarial paraphrase. A shared deployment needs authentication, request limits, distinct administrative ingestion and controlled data refreshes.
