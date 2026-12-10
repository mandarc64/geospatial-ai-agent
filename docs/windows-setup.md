# Windows setup and troubleshooting

Return to the [tutorial](tutorial.md) or [README](../README.md).

## What Setup.ps1 does

Setup creates a short Python environment under Documents/Codex/geoai-env to avoid Windows path-length limits. It copies PostgreSQL 18 into this project’s private `.runtime/pgsql`, adds the official PostGIS 3.7 bundle, generates credentials and initializes a separate cluster on loopback port 55433. It does not modify the existing PostgreSQL installation or its databases.

The package’s root libcurl.dll has missing dependencies; setup uses the compatible copy from bin/postgisgui in the same checksum-verified bundle. This platform workaround is confined to the project runtime.

## Prerequisites

Install Python 3.11 or later, PostgreSQL 18 and Ollama from their official distributors. Keep Ollama running. The default PostgreSQL location is `C:\Program Files\PostgreSQL\18`. Supply `-PostgresHome` and `-Python` to Setup.ps1 when necessary.

## Commands

```powershell
.\Setup.ps1
ollama pull llama3.2:3b
.\Start.ps1
```

Start.ps1 opens http://127.0.0.1:8501. Launch.cmd is a double-click entry point. Stop.ps1 stops this project’s database and interface and keeps its data. Test.ps1 runs the unit, database and direct-interface checks; `Test.ps1 -Live` also checks independent geodesics, privileges and local-model acceptance cases.

## If startup fails

- Missing Python or PostgreSQL: provide the installed executable or directory to Setup.ps1.
- Missing model: run `ollama pull llama3.2:3b` and keep Ollama running.
- Busy port: native PostgreSQL uses 55433 and the interface uses 8501. Check which application owns the port before changing it.
- Database failures: inspect `.runtime/postgres.log`.
- Interface failures: inspect `.runtime/streamlit-error.log`.
- PowerShell script restrictions: follow your organization’s approved script-execution policy; do not change system policy merely to run this project.

The private .env and .runtime folders contain local credentials and are ignored by Git. Setup only imports automatically into an empty table. Running ingest.py explicitly replaces the demonstration table in one transaction.

## Native versus Docker configuration

Native setup generates .env with port 55433 and random credentials. Docker uses `.env.example`, port 5433 and example local credentials. Do not replace a working native .env when trying Docker: set the Docker DSNs as environment variables in that terminal, as shown in the README.
