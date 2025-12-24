import os
from dotenv import load_dotenv
import argparse
import pdfplumber
from docx import Document
import re
from google import genai
import psycopg2
from psycopg2.extras import execute_values, Json





# supported file types
SUPPORTED_EXTENSIONS = [".pdf", ".docx"]
#function that check the validation of the input file
def validate_file(file_path: str) -> str:
    # check if the file exist, if not - error
    if not os.path.isfile(file_path):
        raise ValueError(f"File not found: {file_path}")

    #check what is the type of the file
    _, ext = os.path.splitext(file_path.lower())

    # check if the type is a supported type of file, if not - error
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}. Use PDF or DOCX.")

    return ext

#function that extracts text from a PDF file
def extract_text_from_pdf(path: str) -> str:
    text_parts = []
    #open the pdf file
    with pdfplumber.open(path) as pdf:
        #for each page
        for page in pdf.pages:
            #extract the text from the page if exist
            page_text = page.extract_text() or ""
            # add it to a list of all the text parts
            text_parts.append(page_text)
    # return all the text parts as one long string
    return "\n".join(text_parts)

#function that extracts text from a DOCX file
def extract_text_from_docx(file_path: str) -> str:
    #open the doc
    doc = Document(file_path)

    text_parts = []
    for paragraph in doc.paragraphs:
        # if paragraph is not empty add it to the list
        if paragraph.text.strip():
            text_parts.append(paragraph.text.strip())
    # return all the paragraph as one long string
    return "\n".join(text_parts)



#function that gets file path and file type and extract its text
def extract_text(file_path: str, ext: str) -> str:
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    else:
        raise ValueError("Unsupported file type")

#function that cleaning strings from doubloe tabs or from empty rows
def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)      # from double tab to single
    text = re.sub(r"\n{3,}", "\n\n", text)   # delete empty rows
    return text.strip()

#function that split text by fixed size chuncks with overlap
def split_fixed_size_with_overlap(text: str, chunk_size: int = 300, overlap: int = 50):
    chunks = []
    start = 0
    length = len(text)

    while start < length:
        # set the end point of the current chunk
        end = start + chunk_size
        chunk = text[start:end].strip()

        #if the chunk is not empty add it to the cunks list
        if chunk:
            chunks.append(chunk)

        # if we get to nthe end of the whole text - finish
        if end >= length:
            break

        # this is the overlap that set the start point of the next chunk
        start = end - overlap

    return chunks

#func that split text into chunks by sentences
def split_by_sentences(text: str):
    #replace line breaks with single space to avoid sentences breaks
    text = re.sub(r"\s+", " ", text).strip()

    # split into sentences by "." or "?" or "!"
    sentences = re.split(r"(?<=[.!?])\s+", text)

    # delete empty sentences and delete unrelevant spaces
    sentences = [s.strip() for s in sentences if s.strip()]

    return sentences

#func that split the txt into chunks by paragraphs
def split_by_paragraphs(text: str):
    # split the text by double empty rows - \n\n
    paragraphs = text.split("\n\n")

    # cleaning spaces and delete empty paragraphs
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    return paragraphs


#generic function that gets clean text and strategy for spliting and return list of chunks
def split_text(text: str, strategy: str):
    if strategy == "fixed":
        return split_fixed_size_with_overlap(text, chunk_size=300, overlap=50)
    elif strategy == "sentence":
        return split_by_sentences(text)
    elif strategy == "paragraph":
        return split_by_paragraphs(text)
    else:
        raise ValueError("Invalid strategy")


#func that create embedding for one chunk of text and return list of numbers (the vector of the chunk)
def create_embedding(client, text: str) -> list[float]:
    res = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
    )
    return res.embeddings[0].values

#func that create embeddings for list of chuncks
def build_chunk_records(client, chunks: list[str], file_path: str, strategy: str):
    records = []

    for i, chunk in enumerate(chunks):
        #create embedding for each chunk
        emb = create_embedding(client, chunk)

        #create json with all the reqiuered details of each chunk add it to a list
        records.append({
            "chunk_index": i,
            "file_path": file_path,
            "strategy": strategy,
            "text": chunk,
            "embedding": emb,
        })
    #return list of jsons with chunks data
    return records

#function that conttecting to the db
def get_db_connection():
    return psycopg2.connect(POSTGRES_URL)

#function that creating a table in the database if not exist
def ensure_table_exists(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS document_embeddings (
                id SERIAL PRIMARY KEY,
                chunk_text TEXT NOT NULL,
                embedding JSONB NOT NULL,
                filename TEXT NOT NULL,
                strategy_split TEXT NOT NULL,
                at_created TIMESTAMP DEFAULT NOW()
            );
        """)
    conn.commit()


#function that insert the records to the table
def insert_records(conn, records):
    #create a list of tuples while each tuple represent a chunk or row
    rows = [
        (r["text"], Json(r["embedding"]), os.path.basename(r["file_path"]), r["strategy"])
        for r in records
    ]
    #insert to the table the new records
    with conn.cursor() as cur:
        execute_values(
            cur,
            """
            INSERT INTO document_embeddings (chunk_text, embedding, filename, strategy_split)
            VALUES %s
            """,
            rows
        )
    conn.commit()





#Loading the secret variables from the .env file

load_dotenv()

GEMINI_API_KEY= os.getenv("GEMINI_API_KEY")
POSTGRES_URL=os.getenv("POSTGRES_URL")

client = genai.Client(api_key=GEMINI_API_KEY)

#Verifying that the secret variables actually exist and have been successfully loaded

if not GEMINI_API_KEY:
    raise ValueError("missing GEMMINI_API_KEY in .env")

if not POSTGRES_URL:
    raise ValueError("missing POSTGRES_URL in .env")



parser = argparse.ArgumentParser()
# The user must provide a file path, if not - error
parser.add_argument("--file", required=True)
# The user must provide a strategy (from the list) , if not - error
parser.add_argument("--strategy", required=True, choices=["fixed", "sentence", "paragraph"])
args = parser.parse_args()



#check the validation of the file
ext = validate_file(args.file)


#extracting the text from the file
raw_text = extract_text(args.file, ext)
#cleaning the text from double tabs or empty rows
text = clean_text(raw_text)

#create list of chunks from the text by the strategy that the user choose
chunks = split_text(text, args.strategy)

#create list with jsons that includes all the requeired data for each chunk
records = build_chunk_records(client, chunks, args.file, args.strategy)

#add new records to the table##
conn = get_db_connection()
ensure_table_exists(conn)
insert_records(conn, records)
conn.close()




