# Mini RAG Application

FastAPI service that uploads `.txt` / `.pdf` project files, extracts their text with LangChain, splits it into chunks, and stores projects, assets, and chunks in MongoDB. Embeddings, vector search, and question answering are **not implemented yet** (the next planned work is an LLM / vector-DB layer).

The README at the repository root is the source of truth for setup and API behavior. Read it first.

## Commands

Run everything from `src/` (the `.env` file and the `assets/` path are resolved relative to it).

```bash
cd src
python -m pip install -r requirements.txt     # Python 3.14, pinned versions
cp .env.example .env                          # then set the MongoDB credentials
uvicorn main:app --reload --port 5000         # API on http://127.0.0.1:5000, docs at /docs
```

MongoDB runs in Docker from the repository root:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml up -d
```

There is no automated test suite yet. Verify changes by running the API and using the Postman collection (see below).

## Architecture

Request flow: `routes` → `controllers` → `models` → MongoDB.

```text
src/
├── main.py              # app + lifespan: opens the Mongo client, creates collections/indexes once
├── core/config.py       # Settings (pydantic-settings, cached get_settings)
├── routes/              # HTTP layer only: base.py (health), data.py (upload, process)
│   └── schemas/data.py  # request bodies (ProcessRequest)
├── controllers/         # BaseController, DataController (upload validation, file names),
│                        # ProcessController (load + split), ProjectController (project folders)
├── models/              # MongoDB access: BaseDataModel + Project/Asset/Chunk models
│   ├── db_schemas/      # Pydantic schemas: Project, Asset, DataChunk (+ get_indexes)
│   └── enums/           # AssetTypeEnums, DataBaseEnums, ProcessingEnums, ResponseEnums
└── assets/files/<project_id>/   # uploaded files on disk (git-ignored)
```

Collections: `projects`, `assets`, `chunks`. Files live on disk; only metadata is in MongoDB.

## Conventions

- Files that define a class (controllers, models, schemas, enums) are `PascalCase` and named after the class. Folders and other modules (`core/config.py`, `routes/base.py`, `main.py`) are `lowercase`.
- Enum classes end with `Enums`. Response messages live in `ResponseEnums`; never hard-code them in routes.
- Functions, variables, and MongoDB field names use `snake_case`. Collection names and enum values are part of the stored data and API contract: do not rename them casually.
- Pydantic v2 style (`model_dump`, `field_validator`, `model_config`).
- `project_id` must be alphanumeric (`str.isalnum()`); routes return `400` otherwise. `ProjectController.get_project_path` also refuses invalid ids, which protects against path traversal.
- Models never create indexes per request. `main.py` calls `create_instance` once at startup; routes build models with the normal constructor.

## API behavior to keep consistent

- `POST /api/v1/data/upload/{project_id}` returns `file_id` = the asset's MongoDB `_id`.
- `POST /api/v1/data/process/{project_id}` takes an optional `file_id` that is the asset's `asset_name` (not the ObjectId). This mismatch is a known limitation.
- Processing builds all chunks first, then replaces the chunks of the processed assets (or of the whole project with `do_reset=1`). A failed run must not delete anything.
- Upload errors: `400` invalid project id, `413` too large, `415` wrong type/extension, `422` missing `file`, `500` save failure.

## Keep docs in sync

When an endpoint, response, or request field changes, update all three together:

1. `README.md` (API workflow, error tables, structure).
2. The Postman collection `Mini-Rag-Application` (descriptions, examples, tests) and its `Local Development` environment (`base_url`, `project_id`, `asset_id`). Postman CLI: `postman workspace pull` / `diff` / `push`.
3. This file, if architecture or conventions change.

## Known gaps

No authentication, no tests, `motor` is deprecated (PyMongo async API is the successor), and `routes/data.py` still holds business logic that could move into controllers.
