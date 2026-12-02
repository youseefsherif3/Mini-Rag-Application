# Mini RAG Application

A FastAPI service for uploading project documents and preparing them as text chunks for a retrieval-augmented generation (RAG) workflow.

## Current functionality

- Health check that returns the configured application name and version.
- Project-scoped upload for plain-text and PDF files.
- File type and size validation, unique stored filenames, and a returned `file_id`.
- Text and PDF loading with LangChain community loaders.
- Text chunking with LangChain's `RecursiveCharacterTextSplitter`, including source metadata on returned chunks.

**Current scope:** The application uploads, loads, and splits documents. It does not yet create embeddings, store vectors, or retrieve relevant chunks.

## Requirements

- Conda
- **Python 3.14**. The project uses PyMuPDF 2.2, whose layout features depend on ONNX Runtime. Python 3.14 is supported by the currently available ONNX Runtime wheels; Python 3.15 may fail to install this dependency.
- Install the pinned packages from `src/requirements.txt`:

| Package | Version | Purpose |
| --- | --- | --- |
| `fastapi` | `0.165.0` | API framework |
| `uvicorn[standard]` | `0.55.0` | Development server |
| `python-multipart` | `0.0.34` | Multipart file uploads |
| `python-dotenv` | `1.2.4` | Load `.env` settings |
| `pydantic-settings` | `2.16.3` | Typed application settings |
| `aiofiles` | `25.1.0` | Asynchronous file saving |
| `langchain` | `1.5.2` | LangChain document and RAG foundations |
| `langchain-community` | `0.4.2` | Text and PDF document loaders |
| `langchain-text-splitters` | `1.2.0` | Recursive text chunking |
| `pymupdf` | `2.2` | PDF loading and text extraction |
| `motor` | `3.7.1` | Asynchronous MongoDB driver |

> **MongoDB driver note:** Motor 3.7.1 is its latest release, but MongoDB deprecated Motor on May 14, 2026. For new async MongoDB code, MongoDB recommends PyMongo's `AsyncMongoClient`. Motor is included here as requested; this project does not yet connect to MongoDB.

## Set up the environment

From the project folder, create and activate a Python 3.14 Conda environment:

```bash
conda create -n mini-rag-application python=3.14
conda activate mini-rag-application
```

## Install dependencies

The application and `requirements.txt` are in the `src` directory:

```bash
cd src
python -m pip install -r requirements.txt
```

## Configure environment variables

From inside `src`, copy the example environment file to `.env`.

**Linux / WSL / macOS**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

The example settings allow `text/plain` and `application/pdf`, set the maximum upload size to 10 MB, and set the asynchronous upload read size to 512,000 bytes. Edit `.env` to change these values or the application name and version.

## Run the application

From inside `src`:

```bash
uvicorn main:app --reload --port 5000
```

- API base URL: `http://127.0.0.1:5000`
- Interactive API docs: `http://127.0.0.1:5000/docs`

## API endpoints

### Health check

```http
GET /api/v1/health
```

Example response:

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

Use a form field named `file`. The sample configuration accepts `.txt` and `.pdf` uploads up to 10 MB. For example, upload `example.pdf` to project `1`:

```bash
curl -X POST "http://127.0.0.1:5000/api/v1/data/upload/1" \
  -F "file=@./example.pdf"
```

Example success response:

```json
{
  "message": "File Uploaded Success",
  "file_id": "a1b2c3_example.pdf"
}
```

Files are saved under `src/assets/files/{project_id}/` using the returned `file_id` as the stored filename. A disallowed MIME type or a file over the configured size returns `415 Unsupported Media Type`; a save failure returns `500 Internal Server Error`.

### Process an uploaded file

Call this endpoint after uploading a file. Pass the upload response's `file_id` and the same `project_id` used for the upload.

```http
POST /api/v1/data/process/{project_id}
Content-Type: application/json
```

Request body:

```json
{
  "file_id": "a1b2c3_example.pdf",
  "chunk_size": 100,
  "overlap_size": 20,
  "do_reset": 0
}
```

`chunk_size` defaults to 100 characters and `overlap_size` defaults to 20 characters. The endpoint loads `.txt` files with LangChain `TextLoader` and PDFs with `PyMuPDFLoader`, then splits the loaded text with `RecursiveCharacterTextSplitter`. Each returned chunk includes its text and loader metadata.

Example success response:

```json
[
  {
    "id": null,
    "metadata": {
      "source": "example.pdf",
      "page": 0
    },
    "page_content": "An example text chunk extracted from the uploaded document.",
    "type": "Document"
  }
]
```

If processing returns no chunks, the endpoint responds with `400 Bad Request`:

```json
{
  "message": "File processing failed"
}
```

`do_reset` is accepted by the request model but is not currently used by the endpoint.

## Postman collection

Use the [Mini RAG Application Postman collection](https://go.postman.co/collection/50804200-ea22c701-70bf-48e9-a015-369542047ae8) with the **Local Development** environment. The upload request saves `file_id` in the environment so the Process File request can use it. Postman examples include successful and error responses for upload and processing.
