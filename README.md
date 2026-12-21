# Airline on-time performance: OpenMetadata POC

Everything here is synthetic. The Word guide is `airline/OpenMetadata_Airline_POC_Guide.docx` (a PDF copy sits next to it).

Quick start (run from this folder; details in guide section 8):
1. (from this folder) `python airline/generate_data.py` and `python airline/make_drive_docs.py`
2. `docker compose -f docker-compose.poc.yml up -d postgres`, then load `airline/databricks/load_to_databricks.sql` in a Databricks SQL warehouse (catalog `airline`)
3. Add the PostgreSQL service `airline_ops_postgres` and the Databricks service `airline_databricks` in the OpenMetadata UI and run their Metadata agents
4. Turn on RDF: `cd ../om-run && docker compose up -d   (loads docker-compose.override.yml, which turns RDF on)`
5. `$env:AIRLINE_LAKE = "airline_databricks.airline.ops_gold"`, then `python airline/build_ontology.py`, `python airline/build_glossary.py`, `python airline/bind_ontology.py`
6. set `DATABRICKS_HOST`, `DATABRICKS_HTTP_PATH`, `DATABRICKS_TOKEN`, then `python airline/agent_poc.py --dry-run --question 1` (verified against Databricks)

Not run (needs your credentials): Google Drive, Power BI (`airline/powerbi/`), and the LLM mode of `agent_poc.py`.
The scripts assume the default local login `admin@open-metadata.org` / `admin`; change it for anything beyond a local demo.
