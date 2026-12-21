import os
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from rag.api import build_router, default_communities, default_store

# Load environment variables from .env without exposing secrets in code
load_dotenv()

API_PORT = int(os.getenv("API_PORT", "8000"))
# Comma-separated origins allowed to call the API from a browser (the Next.js app)
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

app = FastAPI(
    title="ChronoGraph API",
    description="Temporal GraphRAG ingestion, extraction, and query backend",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

# POST /ask, DELETE /conversations/{id} and GET /communities. The store (LLM + Neo4j) is built on the
# first request, so the app starts and /health works before they are set up.
app.include_router(build_router(default_store, default_communities))


@app.get("/health")
def health_check():
    """Returns server status and configured port for readiness checks."""
    return {
        "status": "ChronoGraph API is running",
        "port": API_PORT,
    }
