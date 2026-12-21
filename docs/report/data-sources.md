# TomatoTrace Data and Reference Registry

## Public Images

- Dataset: PlantDoc: A Dataset for Visual Plant Disease Detection
- Repository: `https://github.com/pratikkayal/PlantDoc-Dataset`
- Split: `test`
- Categories used: 8 tomato categories, 5 images each
- License: CC BY 4.0, as declared by the source repository
- Snapshot tree version, source URL, path, file size, dimensions, and SHA-256 for every image are stored in `data/raw/plantdoc/manifest.csv`

## Simulated Greenhouse Data

- Generator: `scripts/generate_fixture.py`
- Seed: `20261102`
- Window: 2026-10-19 00:00 through 2026-11-01 23:55, Asia/Shanghai
- Cadence: 5 minutes
- Scope: 2 greenhouses, 4 zones, 24 devices, 6 metrics
- Rows: 96,768 sensor readings and 40 base farm events
- Status: completely simulated and explicitly marked `source_type = mock`

## Knowledge Cards

- Registry: `knowledge/sources.csv`
- Documents: `knowledge/documents/`
- The eight cards are derived educational summaries and are stored with `source_type = derived`.
- Source name, source URL, and local document version are stored on every document and returned with every retrieval citation.
- Retrieval uses metadata filtering plus Chinese character/n-gram and English token overlap. It does not claim vector similarity or a vector database.
- Source URLs currently identify source landing pages rather than page-level quotations. Production deployment requires local agronomist review and page-level source verification.

## Software References

- PostgreSQL 18 Documentation: constraints, transactions, indexes, backup and restore
- Flask and Flask-RESTful documentation
- React and Vite documentation
- Nginx reverse-proxy documentation
- Qwen3 and Qwen2.5-VL model documentation
- Ollama and Model Context Protocol documentation
- FastMCP 2.13 documentation

## Provenance Rules

- Raw files are immutable after registration.
- Derived data and simulated data remain distinguishable from public and original sources.
- Import batches store source type, query or download context, checksum, row counts, and rejection reasons.
- AI evidence records reference the knowledge chunk, image run, sensor metric, and farm event IDs used.
- Derived knowledge cards remain distinguishable from public source material through `source_type = derived` and the retained source URL.
- Missing values and zero values remain different.
