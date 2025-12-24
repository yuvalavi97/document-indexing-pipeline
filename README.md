# Jeen AI- Home Assignment (Part 2)

## What this script does
- Loads secrets from `.env` (GEMINI_API_KEY, POSTGRES_URL)
- Extracts text from PDF/DOCX
- Splits text into chunks (fixed/sentence/paragraph)
- Creates embeddings for each chunk using Gemini API
- Stores chunks + embeddings in PostgreSQL

## Requirements
- Python 3.10+
- PostgreSQL database

## Environment Variables (.env)
Create a `.env` file in the project root:
- GEMINI_API_KEY="..."
- POSTGRES_URL="postgresql://..."

## How to run
Examples will be added as we implement each step.


#python index_documents.py --file "Yuval_Lavi_cv_pe .pdf" --strategy fixed