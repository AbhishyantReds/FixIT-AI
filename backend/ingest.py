"""
FixIT AI — ingest.py
Load incident CSV data, generate embeddings via OpenAI, and store in ChromaDB + SQLite.
"""

import os
import pandas as pd
from openai import OpenAI
from dotenv import load_dotenv
import chromadb

from backend.database import get_connection, insert_incident, create_tables

# Load environment variables
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "incidents.csv")
CHROMA_PATH = os.path.join(BASE_DIR, "db", "chroma")

# OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ChromaDB client (persistent)
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
COLLECTION_NAME = "fixit_incidents"


def get_collection():
    """Get or create the ChromaDB collection."""
    return chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )


def combine_text(row: dict) -> str:
    """Combine application_name, failed_step, and issue_description into a single string for embedding."""
    return f"{row['application_name']} {row['failed_step']} {row['issue_description']}"


def batch_embed(texts: list, batch_size: int = 50) -> list:
    """Embed a list of texts using OpenAI text-embedding-3-small in batches."""
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=batch
        )
        batch_embeddings = [item.embedding for item in response.data]
        all_embeddings.extend(batch_embeddings)
        print(f"[FixIT AI] Embedded {min(i + batch_size, len(texts))}/{len(texts)} incidents...")
    return all_embeddings


def load_and_ingest() -> int:
    """Load CSV, embed all incidents, store in ChromaDB and SQLite. Returns count of ingested rows."""
    if not os.path.exists(CSV_PATH):
        print(f"[FixIT AI] CSV not found at {CSV_PATH}. Skipping ingestion.")
        return 0

    create_tables()
    collection = get_collection()

    # Check if already ingested
    if collection.count() > 0:
        print(f"[FixIT AI] ChromaDB already has {collection.count()} records. Skipping ingestion.")
        return collection.count()

    print("[FixIT AI] Starting ingestion from CSV...")
    df = pd.read_csv(CSV_PATH)
    df = df.fillna("")

    # Prepare texts for embedding
    texts = []
    records = []
    for _, row in df.iterrows():
        record = row.to_dict()
        texts.append(combine_text(record))
        records.append(record)

    # Batch embed all texts
    embeddings = batch_embed(texts)

    # Store in ChromaDB + SQLite
    ids = []
    documents = []
    metadatas = []
    chroma_embeddings = []

    for i, (record, embedding) in enumerate(zip(records, embeddings)):
        incident_id = str(record["incident_id"])
        embedding_id = f"emb_{incident_id}"

        ids.append(embedding_id)
        documents.append(texts[i])
        metadatas.append({
            "incident_id": incident_id,
            "application_name": str(record["application_name"]),
            "failed_step": str(record["failed_step"]),
            "resolution_status": str(record["resolution_status"]),
            "environment": str(record.get("environment", ""))
        })
        chroma_embeddings.append(embedding)

        # Store full record in SQLite
        record["embedding_id"] = embedding_id
        record["usage_count"] = 0
        insert_incident(record)

    # Batch upsert to ChromaDB
    batch_size = 100
    for i in range(0, len(ids), batch_size):
        collection.upsert(
            ids=ids[i:i + batch_size],
            embeddings=chroma_embeddings[i:i + batch_size],
            documents=documents[i:i + batch_size],
            metadatas=metadatas[i:i + batch_size]
        )

    print(f"[FixIT AI] Ingestion complete. {len(records)} incidents stored in ChromaDB + SQLite.")
    return len(records)


def ingest_single_incident(data: dict) -> str:
    """Ingest a single new incident (from Admin panel). Returns the embedding_id."""
    collection = get_collection()

    incident_id = str(data["incident_id"])
    embedding_id = f"emb_{incident_id}"

    text = combine_text(data)

    # Embed
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=[text]
    )
    embedding = response.data[0].embedding

    # Store in ChromaDB
    collection.upsert(
        ids=[embedding_id],
        embeddings=[embedding],
        documents=[text],
        metadatas=[{
            "incident_id": incident_id,
            "application_name": str(data["application_name"]),
            "failed_step": str(data["failed_step"]),
            "resolution_status": str(data.get("resolution_status", "Unresolved")),
            "environment": str(data.get("environment", ""))
        }]
    )

    # Store in SQLite
    data["embedding_id"] = embedding_id
    data["usage_count"] = data.get("usage_count", 0)
    insert_incident(data)

    print(f"[FixIT AI] Single incident {incident_id} ingested successfully.")
    return embedding_id


def is_collection_empty() -> bool:
    """Check if the ChromaDB collection is empty."""
    collection = get_collection()
    return collection.count() == 0
