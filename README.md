# Mini RAG Application

**Current application version: `1.0.0`** (from `APP_VERSION` in `src/.env.example`; the value in `src/.env` controls the running app).

A FastAPI application that accepts project documents, records uploaded assets, extracts text, splits it into chunks, and stores project, asset, and chunk records in MongoDB.

## What it does

- Checks that the API is running.
- Uploads `.txt` and `.pdf` files for a project.
- Saves uploaded source files locally under `src/assets/files/<project_id>/`.
- Creates an asset record in MongoDB with the stored filename, owning project, asset type, file size, and upload timestamp. The upload response returns the MongoDB asset `_id` as `file_id`.
- Loads and splits document text with LangChain.
- Stores project records in `projects`, uploaded asset metadata in `assets`, and processed chunks in `chunks`.

The original file is stored on disk, not in MongoDB. The current uploader creates assets with type `file`; the asset type enum also defines `image`, `video`, and `audio`, but separate upload support for those types is not implemented. Embeddings, vector search, and question answering are not implemented yet.

### MongoDB records

| Collection | Stored data |
| --- | --- |
| `projects` | Project identifier and MongoDB document ID |
| `assets` | Asset document ID, project document ID, stored filename, type, size, and upload timestamp |
| `chunks` | Chunk text, loader metadata, order, project document ID, and source asset document ID |

## Project structure

```text
Mini-Rag-Application/
├── docker/                        # MongoDB docker-compose + .env.example
└── src/
    ├── main.py                    # FastAPI app, startup/shutdown, routers
    ├── core/
    │   └── config.py              # Settings loaded from .env
    ├── routes/                    # HTTP layer
    │   ├── base.py                # GET /api/v1/health
    │   ├── data.py                # upload + process endpoints
    │   └── schemas/data.py        # request bodies (ProcessRequest)
    ├── controllers/               # application logic
    │   ├── BaseController.py
    │   ├── DataController.py      # upload validation, unique file names
    │   ├── ProcessController.py   # load files and split into chunks
    │   └── ProjectController.py   # project folders on disk
    ├── models/                    # MongoDB access
    │   ├── BaseDataModel.py
    │   ├── ProjectModel.py
    │   ├── AssetModel.py
    │   ├── ChunkModel.py
    │   ├── db_schemas/            # Project.py, Asset.py, DataChunk.py
    │   └── enums/                 # AssetTypeEnums, DataBaseEnums, ProcessingEnums, ResponseEnums
    └── assets/files/<project_id>/ # uploaded source files
```

Request flow: `routes` → `controllers` → `models` → MongoDB.

Naming convention:

- Files that define a class (controllers, models, schemas, enums) are `PascalCase` and named after their class, for example `ChunkModel.py`.
- Folders and other modules (`core/config.py`, `routes/base.py`, `main.py`) are `lowercase`.
- Enum classes always end with `Enums`, for example `ResponseEnums`.
- Functions, variables, and MongoDB fields use `snake_case`.

## Requirements

- Conda
- Python 3.14
- Docker Desktop with WSL integration enabled (for MongoDB when developing in WSL)
- The pinned Python packages in `src/requirements.txt`

| Package | Version | Purpose |
| --- | --- | --- |
| `fastapi` | `0.165.0` | API framework |
| `uvicorn[standard]` | `0.55.0` | Development server |
| `python-multipart` | `0.0.34` | Multipart file uploads |
| `python-dotenv` | `1.2.4` | Environment file support |
| `pydantic-settings` | `2.16.3` | Typed application settings |
| `aiofiles` | `25.1.0` | Asynchronous file saving |
| `langchain` | `1.5.2` | LangChain document foundations |
| `langchain-community` | `0.4.2` | Text and PDF loaders |
| `langchain-text-splitters` | `1.2.0` | Recursive text chunking |
| `pymupdf` | `2.2` | PDF text extraction |
| `motor` | `3.7.1` | Async MongoDB driver used by the current code |

> **MongoDB driver:** MongoDB has deprecated Motor and recommends PyMongo's async API for new development. This project currently uses Motor. See [MongoDB's migration guide](https://www.mongodb.com/docs/languages/python/pymongo-driver/current/reference/migration/) when planning a migration.

## Set up Python

From the project root, create and activate the environment:

```bash
conda create -n mini-rag-app-py314 python=3.14
conda activate mini-rag-app-py314
```

Install the project dependencies:

```bash
cd src
python -m pip install -r requirements.txt
```

## Start MongoDB with Docker Desktop

For a WSL development setup, start Docker Desktop on Windows and enable your WSL distribution under **Settings → Resources → WSL Integration**.

From the project root in WSL, copy the Docker environment example and edit it:

```bash
cp docker/.env.example docker/.env
```

Set non-empty credentials in `docker/.env`:

```dotenv
MONGO_INITDB_ROOT_USERNAME=mini_rag_admin
MONGO_INITDB_ROOT_PASSWORD=replace-with-a-strong-password
```

Keep `docker/.env` private; it is ignored by Git. Start MongoDB from the project root and pass that file explicitly:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml up -d
docker ps
```

Confirm that the `mongodb` container is running and port `27017` is published. The Compose file creates a MongoDB root user in the `admin` authentication database. Use the same username and password in the API and MongoDB Compass.

MongoDB data is stored in the named Docker volume declared as `mongodata` (Compose creates it as `docker_mongodata` for this project), so it survives container restarts and `docker compose down`. The previous Compose setup used the `docker/mongodb` folder; data in that old folder is not automatically copied into the new named volume.

To stop the container and keep its data, run:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml down
```

To permanently delete the MongoDB data volume as well, run the following only when you intentionally want a fresh, empty database:

```bash
docker compose --env-file docker/.env -f docker/docker-compose.yml down -v
```

Deleting the volume removes all MongoDB databases and collections stored in it. It does not remove uploaded source files under `src/assets/files/`.

## Configure environment variables

From the `src` directory, copy the example file:

```bash
cp .env.example .env
```

`src/.env.example` already lists `MONGODB_URI` and `MONGODB_DATABASE`. Because the Docker MongoDB requires authentication, set them in `src/.env` using the same credentials you put in `docker/.env`:

```dotenv
MONGODB_URI=mongodb://mini_rag_admin:replace-with-a-strong-password@localhost:27017/mini_rag_application?authSource=admin
MONGODB_DATABASE=mini_rag_application
```

Because the FastAPI application runs directly inside WSL, use `localhost` for its MongoDB URI. Replace the sample username and password with the values in `docker/.env`. If your password contains reserved URL characters (such as `@`, `:`, `/`, or `#`), percent-encode those characters in the URI. The sample settings accept `text/plain` and `application/pdf` uploads up to 10 MB (the file must also have a matching `.txt` or `.pdf` extension). Adjust those values in `.env` if needed.

The API creates its MongoDB collections and indexes at startup, so MongoDB must be running before you start it.

## Connect MongoDB Compass from Windows

In WSL, get the WSL network address:

```bash
hostname -I
```

Use the first WSL IPv4 address in MongoDB Compass, port `27017`, and the credentials from `docker/.env`:

```text
mongodb://mini_rag_admin:replace-with-a-strong-password@<WSL-IP>:27017/mini_rag_application?authSource=admin
```

Replace the sample credentials with the ones you configured. If you enter connection details in Compass instead of using the URI, set **Authentication** to **Username / Password**, use authentication database `admin`, and leave TLS/SSL disabled for this local Compose setup.

Do not use `mongodb://localhost:27017` in Compass on Windows: Windows `localhost` can point to a different MongoDB instance than the one reached by the application inside WSL. After connecting, refresh the database list. The application database is `mini_rag_application`; its collections are `projects`, `assets`, and `chunks` and appear after the application writes records.

The WSL address may change after WSL restarts. If Compass stops connecting, run `hostname -I` again and update the saved Compass connection address. The MongoDB container publishes port `27017`; to inspect the mapping from WSL, run:

```bash
docker port mongodb 27017
```

If MongoDB reports an authentication failure after you change `docker/.env`, remember that the root user is created only when the data volume is first initialized. Changing the environment file does not change a user already stored in `docker_mongodata`. Use the original credentials, or intentionally reset the database with the destructive `down -v` command above.

## Run the API

From `src` in the activated Conda environment:

```bash
uvicorn main:app --reload --port 5000
```

- API base URL: `http://127.0.0.1:5000`
- Interactive API documentation: `http://127.0.0.1:5000/docs`

## API workflow

Use an alphanumeric `project_id` consistently across requests. The upload endpoint returns `file_id` as the MongoDB `_id` of the new asset record (a 24-character ObjectId string), not as the on-disk filename. Processing can now be requested for one file or, by omitting the optional `file_id`, for all file assets belonging to the project.

### Health check

```http
GET /api/v1/health
Accept: application/json
```

**`200 OK`**

```json
{
  "message": "Welcome to Mini-Rag-Application version 1.0.0!"
}
```

### Upload a file

```http
POST /api/v1/data/upload/{project_id}
Content-Type: multipart/form-data
```

In Postman, choose **Body → form-data**, add a row with key `file`, change its type to **File**, then select a `.txt` or `.pdf` file. Do not manually set the multipart `Content-Type`; Postman adds the required boundary.

**`200 OK`**

```json
{
  "message": "File Uploaded Success",
  "file_id": "507f1f77bcf86cd799439011"
}
```

The asset document in `assets` stores the on-disk filename in `asset_name`; the original file remains under `src/assets/files/<project_id>/`. The `file_id` in the API response is the asset document ID. A project record is also created in `projects` when needed.

**Upload errors**

| Status | Example response |
| --- | --- |
| `400 Bad Request` | `{"message":"Project id must be alphanumeric"}` |
| `413 Content Too Large` | `{"message":"File size is too large."}` |
| `415 Unsupported Media Type` | `{"message":"File type is not allowed."}` when the content type or the extension is not allowed |
| `422 Unprocessable Entity` | FastAPI validation response when the `file` field is missing |
| `500 Internal Server Error` | `{"message":"File upload failed"}` |

### Process an uploaded file

```http
POST /api/v1/data/process/{project_id}
Content-Type: application/json
Accept: application/json
```

To process all file assets for the project, omit `file_id` from the JSON body:

```json
{
  "chunk_size": 100,
  "overlap_size": 20,
  "do_reset": 0
}
```

Request fields:

| Field | Required? | Default | Description |
| --- | --- | --- | --- |
| `file_id` | No | Not set | Select one file asset by its `asset_name`. If omitted, process all file assets for the project. |
| `chunk_size` | No | `100` | Maximum chunk length in characters. Must be greater than `0`. |
| `overlap_size` | No | `20` | Number of overlapping characters between chunks. Must be `0` or more and not greater than `chunk_size`. |
| `do_reset` | No | `0` | Only `0` or `1`. Use `1` to delete all existing chunks of the project before processing. With `0`, only the chunks of the files being processed are replaced. |

Text files are loaded with LangChain `TextLoader`; PDFs are loaded with `PyMuPDFLoader`; both are split by `RecursiveCharacterTextSplitter`. Each saved chunk includes both its project ID and source asset ID.

To process one specific file, the current handler looks up an asset by its stored `asset_name` (the generated filename), for example:

```json
{
  "file_id": "randomname_Example.pdf",
  "chunk_size": 100,
  "overlap_size": 20,
  "do_reset": 0
}
```

> **Note about the current API values:** The upload response's `file_id` is the Asset MongoDB ObjectId, while the single-file processing lookup currently uses `asset_name`. Therefore, that upload response value cannot be used directly as the single-file `file_id`; omit `file_id` to process all files, or use the asset's stored `asset_name` when selecting one file.

**`200 OK`**

```json
{
  "message": "File processed successfully",
  "file_id": "randomname_Example.pdf",
  "total_chunks": 12,
  "total_files": 1
}
```

The endpoint stores the generated chunks in MongoDB's `chunks` collection and returns the number inserted and files processed. When processing multiple files, `file_id` in the response is the filename of the last file processed. Processing a file again replaces that file's previous chunks, so repeated runs do not create duplicates. Set `do_reset` to `1` to delete the existing chunks of the **whole project** before saving this run.

All selected files are processed before anything is deleted or stored, so a failed run leaves the existing chunks untouched.

**Processing errors**

| Status | Example response |
| --- | --- |
| `400 Bad Request` | `{"message":"Project id must be alphanumeric"}` |
| `400 Bad Request` | `{"message":"File processing failed"}` when a file produces no chunks, or none of the selected files could be loaded from disk |
| `400 Bad Request` | `{"message":"No files found for processing"}` when the project has no file assets |
| `404 Not Found` | `{"message":"File not found"}` when the selected `asset_name` does not belong to the project |
| `422 Unprocessable Entity` | FastAPI validation response when a supplied JSON field has an invalid type or value |

## Postman collection

Open the [Mini-Rag-Application collection](https://go.postman.co/collection/50804200-ea22c701-70bf-48e9-a015-369542047ae8), select the **Local Development** environment (variables `base_url` and `project_id`), and use the requests in order:

1. **Health Check** confirms the API is reachable.
2. **Upload File** sends a multipart file. Its test saves the returned `file_id` (the asset's MongoDB `_id`) to the environment as `asset_id`.
3. **Process File** accepts an optional `file_id`. Omit it to process every file asset in the project, or provide the asset's stored `asset_name` (not the upload's `file_id`) to select one file. It returns the number of processed files and saved chunks; the chunks themselves are stored in MongoDB.

The collection has saved examples for every response described above: upload success, `400`, `413`, `415`, `422` and `500` errors, processing of all files or one file, `400` (invalid project id, no files found, processing failed), `404` (file not found), and `422` (invalid body).

## Known limitations

- There is no authentication and there are no automated tests.
- Upload returns the asset `_id` as `file_id`, while single-file processing expects the asset's `asset_name`.
- The `motor` driver is deprecated by MongoDB in favour of PyMongo's async API; migrating is planned work.
- The route handlers still contain business logic that could move into controllers. Its description and the saved examples mirror this README, so update both together when the API changes.
