# Document Indexing Script

## Overview
This project contains a Python CLI script (`index_documents.py`) that indexes PDF and DOCX files by:
- extracting and cleaning text
- splitting the text into chunks
- generating embeddings using Gemini
- storing the results in a PostgreSQL database

The script is intended as a simple, end-to-end indexing pipeline.

---

## Requirements
- Python 3.11
- Gemini API key
- PostgreSQL database URL

---

## Installation

Create and activate a virtual environment:

python -m venv .venv
.venv\Scripts\activate


Install dependencies:

```
pip install --upgrade pip
pip install pdfplumber python-docx python-dotenv google-genai psycopg2-binary
```

---

## Configuration

Create a `.env` file in the project root with the following variables:

```
GEMINI_API_KEY=your_api_key
POSTGRES_URL=postgresql://user:password@host:port/dbname?sslmode=require
```

The script loads these values at runtime.
The `.env` file should not be committed to version control.

---

## Usage

Run the script using:

```
python index_documents.py --file <path_to_file> --strategy <strategy>
```


Supported strategies:

* `fixed` – fixed-size chunks with overlap
* `sentence` – sentence-based splitting
* `paragraph` – paragraph-based splitting

Examples:


python index_documents.py --file sample.docx --strategy fixed

python index_documents.py --file report.pdf --strategy sentence

python index_documents.py --file notes.docx --strategy paragraph


---

## Output

For each chunk, the script generates an embedding and stores the following fields in PostgreSQL:

* chunk text
* embedding (JSONB)
* source filename
* chunking strategy
* creation timestamp

On successful completion, the script prints a confirmation message.

---

## Notes

* Only `.pdf` and `.docx` files are supported.
* Database tables are created automatically if they do not exist.
* Errors are raised if required environment variables or files are missing.
