import os
from dotenv import load_dotenv
from fastapi import FastAPI

# Load environment variables from .env without exposing secrets in code
load_dotenv()

API_PORT = int(os.getenv("API_PORT", "8000"))

app = FastAPI(
    title="ChronoGraph API",
    description="Temporal GraphRAG ingestion, extraction, and query backend",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    """Returns server status and configured port for readiness checks."""
    return {
        "status": "ChronoGraph API is running",
        "port": API_PORT,
    }
