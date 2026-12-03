# Mini RAG Application

A FastAPI application that accepts project documents, extracts their text, splits the text into chunks, and stores project and chunk records in MongoDB.

## What it does

- Checks that the API is running.
- Uploads `.txt` and `.pdf` files for a project.
- Saves uploaded source files locally under `src/assets/files/<project_id>/`.
- Loads and splits document text with LangChain.
- Stores project records in the `projects` MongoDB collection and processed chunks in the `chunks` collection.

The original file is stored on disk, not in MongoDB. Embeddings, vector search, and question answering are not implemented yet.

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

The current settings class also requires MongoDB variables. Add these to `src/.env`, using the same credentials you set in `docker/.env`:

```dotenv
MONGODB_URI=mongodb://mini_rag_admin:replace-with-a-strong-password@localhost:27017/mini_rag_application?authSource=admin
MONGODB_DATABASE=mini_rag_application
```

Because the FastAPI application runs directly inside WSL, use `localhost` for its MongoDB URI. Replace the sample username and password with the values in `docker/.env`. If your password contains reserved URL characters (such as `@`, `:`, `/`, or `#`), percent-encode those characters in the URI. The sample settings accept `text/plain` and `application/pdf` uploads up to 10 MB. Adjust those values in `.env` if needed.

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

Do not use `mongodb://localhost:27017` in Compass on Windows: Windows `localhost` can point to a different MongoDB instance than the one reached by the application inside WSL. After connecting, refresh the database list. The application database is `mini_rag_application`; its collections are `projects` and `chunks` and appear after the application writes records.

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

Use an alphanumeric `project_id`. Upload a file first, then pass the returned `file_id` and the same project ID to the processing endpoint.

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
  "file_id": "randomname_Example.pdf"
}
```

The response's `file_id` is the stored filename to use for processing. A project record is created in MongoDB; the source file itself remains on disk.

**Upload errors**

| Status | Example response |
| --- | --- |
| `415 Unsupported Media Type` | `{"message":"File type is not allowed."}` |
| `415 Unsupported Media Type` | `{"message":"File size is too large."}` |
| `500 Internal Server Error` | `{"message":"File upload failed"}` |

### Process an uploaded file

```http
POST /api/v1/data/process/{project_id}
Content-Type: application/json
Accept: application/json
```

Example request body:

```json
{
  "file_id": "randomname_Example.pdf",
  "chunk_size": 100,
  "overlap_size": 20,
  "do_reset": 0
}
```

`file_id` is required. `chunk_size` defaults to `100`, `overlap_size` defaults to `20`, and `do_reset` defaults to `0`. Text files are loaded with LangChain `TextLoader`; PDFs are loaded with `PyMuPDFLoader`; both are split by `RecursiveCharacterTextSplitter`.

**`200 OK`**

```json
{
  "message": "File processed successfully",
  "file_id": "randomname_Example.pdf",
  "total_chunks": 12
}
```

The endpoint stores the generated chunks in MongoDB's `chunks` collection and returns the number inserted. Set `do_reset` to `1` to delete existing chunks for the **whole project** before saving this processing run. Use `0` to keep existing chunks.

**Processing errors**

| Status | Example response |
| --- | --- |
| `400 Bad Request` | `{"message":"File processing failed"}` when processing returns no chunks |
| `422 Unprocessable Entity` | FastAPI validation response when the JSON body is invalid or required `file_id` is missing |

## Postman collection

Open the [Mini RAG Application collection](https://go.postman.co/collection/50804200-ea22c701-70bf-48e9-a015-369542047ae8), select the **Local Development** environment, and use the requests in order:

1. **Health Check** confirms the API is reachable.
2. **Upload File** sends a multipart file and saves the returned `file_id` to the active environment.
3. **Process File** sends a JSON body using that saved ID and returns the chunk count after saving chunks to MongoDB.

The collection includes request and response examples for successful uploads, validation failures, processing success, and empty processing results.
