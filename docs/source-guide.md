# Complete source guide

All linked files are complete modules; the tutorial marks short excerpts explicitly.

- [agent.py](../agent.py): model request, tool dispatch and proposed-argument audit.
- [constraints.py](../constraints.py): supported intent, location, units and count contract.
- [spatial_tools.py](../spatial_tools.py): validated parameterized PostGIS operations.
- [app.py](../app.py): complete Streamlit interface and state handling.
- [mapping.py](../mapping.py): database-backed Folium map.
- [ingest.py](../ingest.py): snapshot filtering and transactional import.
- [Setup.ps1](../Setup.ps1), [Start.ps1](../Start.ps1), [Stop.ps1](../Stop.ps1), [Test.ps1](../Test.ps1): Windows setup, lifecycle and verification.
- [scripts/setup_native.py](../scripts/setup_native.py): isolated native database bootstrap.
- [compose.yaml](../compose.yaml) and [sql/init.sql](../sql/init.sql): container database and spatial schema.
- [Docker installation workflow](../.github/workflows/docker.yml): clean Linux installation, integration and live acceptance tests.

The frozen [airport CSV](../data/airports.csv) and [recorded local validation](../evidence/validation.json) accompany the implementation.
