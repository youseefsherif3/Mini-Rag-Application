# Mini RAG Application

A small RAG application built with Python.

## Requirements

- Python (latest version)
- Conda

## Set up the environment

1. Download and install [Miniconda](https://docs.conda.io/projects/miniconda/en/latest/).
2. Create a Conda environment:

   ```bash
   conda create -n mini-rag-application python
   ```

3. Activate the environment:

   ```bash
   conda activate mini-rag-application
   ```

## Install the required packages

From the project directory, install the packages listed in `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Set up environment variables

Copy `.env.example` and rename the copy to `.env` in the project directory. The application reads its environment variables from `.env` when it runs.

## Run the project

Start the FastAPI application with Uvicorn in reload mode on port 5000:

```bash
uvicorn main:app --reload --port 5000
```
