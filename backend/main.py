"""
FixIT AI — main.py
FastAPI application with all API routes for the incident resolution system.
"""

import os
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.ingest import load_and_ingest, ingest_single_incident, is_collection_empty
from backend.search import search_similar
from backend.llm import generate_suggestion
from backend.database import (
    get_all_incidents,
    update_resolution,
    store_feedback,
    get_analytics,
    create_tables,
)


# --- Pydantic Models ---

class SearchRequest(BaseModel):
    application_name: str
    failed_step: str
    description: str


class IncidentCreate(BaseModel):
    incident_id: str
    application_name: str
    failed_step: str
    issue_description: str
    environment: str
    incident_date: str
    resolution_notes: str = ""
    resolution_status: str = "Unresolved"


class ResolutionUpdate(BaseModel):
    resolution_notes: str
    resolution_status: str = "Resolved"


class FeedbackRequest(BaseModel):
    incident_id: str
    query: str
    was_helpful: bool
    application_name: str = ""
    failed_step: str = ""
    description: str = ""
    ai_suggestion: str = ""
    environment: str = "prod"


# --- Lifespan ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run ingestion on startup if ChromaDB is empty."""
    print("[FixIT AI] Starting up...")
    create_tables()
    if is_collection_empty():
        print("[FixIT AI] ChromaDB is empty. Running initial ingestion...")
        count = load_and_ingest()
        print(f"[FixIT AI] Ingested {count} incidents on startup.")
    else:
        print("[FixIT AI] ChromaDB already populated. Skipping ingestion.")
    yield
    print("[FixIT AI] Shutting down.")


# --- App ---

app = FastAPI(
    title="FixIT AI",
    description="AI-powered IT Incident Resolution Suggestion Engine",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Routes ---

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "FixIT AI"}


@app.post("/search")
def search_incidents(request: SearchRequest):
    """
    Search for similar incidents and generate AI suggestion.
    Returns top 3 similar incidents + AI-generated fix suggestion.
    """
    # Search similar incidents
    search_result = search_similar(
        application_name=request.application_name,
        failed_step=request.failed_step,
        description=request.description
    )

    results = search_result["results"]
    alerts = search_result["alerts"]
    note = search_result["note"]

    # Generate AI suggestion using LLM
    suggestion = ""
    if results:
        suggestion = generate_suggestion(
            query_description=request.description,
            similar_incidents=results,
            application_name=request.application_name,
            failed_step=request.failed_step
        )

    return {
        "similar_incidents": results,
        "ai_suggestion": suggestion,
        "alerts": alerts,
        "note": note
    }


@app.post("/incidents")
def add_incident(incident: IncidentCreate):
    """Add a new incident and trigger re-ingestion into ChromaDB + SQLite."""
    try:
        data = incident.model_dump()
        embedding_id = ingest_single_incident(data)
        return {
            "message": f"Incident {incident.incident_id} added successfully.",
            "embedding_id": embedding_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/incidents")
def list_incidents():
    """Return all incidents from the database."""
    incidents = get_all_incidents()
    return {"incidents": incidents, "total": len(incidents)}


@app.put("/incidents/{incident_id}/resolution")
def update_incident_resolution(incident_id: str, update: ResolutionUpdate):
    """Update resolution notes and status for an existing incident."""
    success = update_resolution(incident_id, update.resolution_notes, update.resolution_status)
    if not success:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")
    return {"message": f"Resolution updated for incident {incident_id}."}


@app.get("/analytics")
def get_analytics_data():
    """Return analytics: top apps, top failed steps, resolution ratio."""
    data = get_analytics()
    return data


@app.post("/feedback")
def submit_feedback(feedback: FeedbackRequest):
    """Store feedback. If helpful, auto-ingest the user query as a new resolved incident."""
    try:
        store_feedback(
            incident_id=feedback.incident_id,
            query=feedback.query,
            was_helpful=feedback.was_helpful
        )
        if feedback.was_helpful and feedback.description:
            import uuid
            new_id = f"USR-{uuid.uuid4().hex[:6].upper()}"
            ingest_single_incident({
                "incident_id": new_id,
                "application_name": feedback.application_name,
                "failed_step": feedback.failed_step,
                "issue_description": feedback.description,
                "environment": feedback.environment or "prod",
                "incident_date": datetime.now().strftime("%Y-%m-%d"),
                "resolution_notes": feedback.ai_suggestion,
                "resolution_status": "Resolved",
                "usage_count": 1
            })
            print(f"[FixIT AI] New incident {new_id} auto-ingested from user feedback.")
            return {"message": f"👍 Helpful! Your incident has been saved as {new_id} and will improve future suggestions."}
        return {"message": "Feedback recorded. Thank you!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("resolveiq.backend.main:app", host="0.0.0.0", port=8000, reload=True)
