# src/search.py
from json import encoder
import os
import qdrant_client
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "pdf_documents")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

client = QdrantClient(url=QDRANT_URL)
embed_model = SentenceTransformer(EMBEDDING_MODEL)


def search_collection(query, top_k=2):
    hits = qdrant_client.search(
        collection_name="alumni_qna",
        query_vector=encoder.encode(query).tolist(),
        limit=top_k
    )
    return hits

def search_collection(query: str, top_k:int = 4):
    qvec = embed_model.encode([query])[0].tolist()
    hits = client.search(
        collection_name=COLLECTION_NAME,
        query_vector=qvec,
        limit=top_k,
        with_payload=True
    )
    # Each hit: .id, .score, .payload
    return hits
