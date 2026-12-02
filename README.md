# Mini RAG Application

A Python application built with FastAPI. It currently provides a health check and lets you upload files to a project.

## Features

- Health check with the configured application name and version.
- File uploads grouped by project ID.
- File type and size validation before saving.
- Unique filenames for uploaded files.

> **Current scope:** Files are saved to disk. Document parsing, chunking, embeddings, and retrieval are not implemented yet.

## Requirements

- Conda
- Python compatible with the packages in `src/requirements.txt`

## 1. Create the Conda environment

From the project folder, run:

```bash
conda create -n mini-rag-application python
conda activate mini-rag-application
```

## 2. Install dependencies

The application and its `requirements.txt` file are inside `src`:

```bash
cd src
python -m pip install -r requirements.txt
```

## 3. Configure environment variables

From inside `src`, copy the example file to `.env`.

**Linux / WSL / macOS**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Edit `.env` to change the application name or version, accepted MIME types, maximum file size, or upload chunk size.

## 4. Run the application

Run this command from inside `src`:

```bash
uvicorn main:app --reload --port 5000
```

## API

### Health check

```http
GET http://127.0.0.1:5000/api/v1/health
```

Example response:

```json
{
  "message": "Welcome to Mini-Rag-Application version 1.0.0!"
}
```

### Upload a file

```http
POST http://127.0.0.1:5000/api/v1/data/upload/{project_id}
Content-Type: multipart/form-data
```

The upload form field must be named `file`. For example, upload `example.pdf` to project `1`:

```bash
curl -X POST "http://127.0.0.1:5000/api/v1/data/upload/1" \
  -F "file=@./example.pdf"
```

The example settings allow `text/plain` and `application/pdf` files up to 10 MB. Uploaded files are saved under `src/assets/files/{project_id}/` with a generated filename.

On success, the API returns a JSON message:

```json
{
  "message": "File Uploaded Success"
}
```

Interactive API documentation is available at [http://127.0.0.1:5000/docs](http://127.0.0.1:5000/docs) while the application is running.
