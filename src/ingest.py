# src/ingest.py
import os
import uuid
import argparse
from typing import List

import fitz                                  # PyMuPDF
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct

# Config
OLLAMA_URL = "http://localhost:11434/api/v1/chat/completions"
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "pdf_documents")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# helpers
def extract_text_from_pdf(pdf_path: str) -> str:
    text = ""
    with fitz.open(pdf_path) as pdf:
        for page in pdf:
            text += page.get_text()
    return text.strip()

def split_text_into_chunks(text: str, chunk_size: int = 200, overlap: int = 50) -> List[str]:
    words = text.split()
    if not words:
        return []
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i+chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks

def ensure_collection(client: QdrantClient, dim: int = 384):
    existing = [c.name for c in client.get_collections().collections]
    if COLLECTION_NAME in existing:
        print(f"[INFO] Collection {COLLECTION_NAME} already exists.")
    else:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
        )
        print(f"[INFO] Created collection {COLLECTION_NAME} with dim={dim}")

def ingest_pdf(pdf_path: str, batch_size: int = 64, chunk_size: int = 200, overlap: int = 50):
    client = QdrantClient(url=QDRANT_URL)
    model = SentenceTransformer(EMBEDDING_MODEL)

    text = extract_text_from_pdf(pdf_path)
    if not text:
        print("[WARN] No text found in PDF")
        return

    chunks = split_text_into_chunks(text, chunk_size=chunk_size, overlap=overlap)
    print(f"[INFO] Created {len(chunks)} chunks from PDF")

    # make sure collection matches model embedding size
    dim = model.get_sentence_embedding_dimension()
    ensure_collection(client, dim=dim)

    # batch encode and upsert
    for i in range(0, len(chunks), batch_size):
        batch_chunks = chunks[i:i+batch_size]
        embeddings = model.encode(batch_chunks, convert_to_numpy=True, show_progress_bar=False)
        points = []
        for j, emb in enumerate(embeddings):
            # chunk_index = i + j
            # Use a UUID as point ID to satisfy Qdrant requirements
            pt_id = str(uuid.uuid4())  # generates a valid UUID object
            payload = {
                "text": batch_chunks[j],
                "source": os.path.basename(pdf_path),
                "chunk_index": i + j,
            }
            points.append(PointStruct(id=pt_id, vector=emb.tolist(), payload=payload))

        client.upsert(collection_name=COLLECTION_NAME, points=points)
        print(f"[INFO] Upserted batch {i//batch_size + 1} ({len(points)} points)")

    print("[DONE] Ingestion finished.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest PDF into Qdrant")
    parser.add_argument("--pdf", required=True, help="Path to PDF to ingest")
    parser.add_argument("--batch", type=int, default=64, help="Upsert batch size")
    parser.add_argument("--chunk", type=int, default=200, help="Chunk size in words")
    parser.add_argument("--overlap", type=int, default=50, help="Chunk overlap in words")
    args = parser.parse_args()

    ingest_pdf(args.pdf, batch_size=args.batch, chunk_size=args.chunk, overlap=args.overlap)