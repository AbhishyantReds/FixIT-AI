"""
FixIT AI — search.py
Embed user query, search ChromaDB for similar incidents, apply scoring and filtering.
"""

import os
from openai import OpenAI
from dotenv import load_dotenv

from backend.ingest import get_collection, combine_text
from backend.database import get_incidents_by_ids, get_max_usage_count

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def embed_query(text: str) -> list:
    """Embed a single query string using OpenAI text-embedding-3-small."""
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=[text]
    )
    return response.data[0].embedding


def get_confidence_label(score: float) -> str:
    """Return a confidence label based on similarity percentage."""
    if score > 85:
        return "High Confidence"
    elif score >= 60:
        return "Medium Confidence"
    else:
        return "Low Confidence"


def detect_recurring_pattern(results: list) -> str | None:
    """Check if same application + failed_step appears 3+ times. Returns alert string or None."""
    from collections import Counter
    combos = [(r["application_name"], r["failed_step"]) for r in results]
    counts = Counter(combos)
    for (app, step), count in counts.items():
        if count >= 3:
            return f"⚠️ Recurring pattern detected for {app} - {step}. Consider permanent fix."
    return None


def search_similar(application_name: str, failed_step: str, description: str, top_k: int = 5) -> dict:
    """
    Search for similar incidents using semantic search.
    
    Returns dict with keys:
        - results: list of matched incidents with scores and metadata
        - alerts: list of alert strings (recurring pattern, missing resolution, etc.)
        - note: optional note if fewer than 3 results returned
    """
    collection = get_collection()

    # Build query text and embed
    query_text = f"{application_name} {failed_step} {description}"
    query_embedding = embed_query(query_text)

    # Query ChromaDB for top_k results
    chroma_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()) if collection.count() > 0 else 1,
        include=["metadatas", "distances", "documents"]
    )

    if not chroma_results["ids"][0]:
        return {"results": [], "alerts": ["No incidents found in the database."], "note": "Database is empty."}

    # Extract results — ChromaDB cosine distance → similarity score
    raw_results = []
    for i, emb_id in enumerate(chroma_results["ids"][0]):
        metadata = chroma_results["metadatas"][0][i]
        distance = chroma_results["distances"][0][i]
        # Cosine distance to similarity: similarity = 1 - distance (for cosine space)
        similarity = max(0, (1 - distance)) * 100  # percentage

        raw_results.append({
            "incident_id": metadata["incident_id"],
            "application_name": metadata["application_name"],
            "failed_step": metadata["failed_step"],
            "resolution_status": metadata["resolution_status"],
            "environment": metadata.get("environment", ""),
            "similarity_score": round(similarity, 1),
            "embedding_id": emb_id
        })

    # Filter out Unresolved — but keep them if we'd have zero results
    resolved = [r for r in raw_results if r["resolution_status"] == "Resolved"]
    if not resolved:
        resolved = raw_results  # fall back to all if none resolved

    # Fetch full details from SQLite
    incident_ids = [r["incident_id"] for r in resolved]
    full_incidents = get_incidents_by_ids(incident_ids)
    incident_map = {str(inc["incident_id"]): inc for inc in full_incidents}

    # Apply combined scoring: (similarity * 0.7) + (normalized_usage * 0.3)
    max_usage = get_max_usage_count()
    scored_results = []
    for r in resolved:
        inc = incident_map.get(str(r["incident_id"]))
        if not inc:
            continue
        usage_count = inc.get("usage_count", 0)
        normalized_usage = (usage_count / max_usage) * 100 if max_usage > 0 else 0
        combined_score = (r["similarity_score"] * 0.7) + (normalized_usage * 0.3)

        scored_results.append({
            "incident_id": r["incident_id"],
            "application_name": r["application_name"],
            "failed_step": r["failed_step"],
            "issue_description": inc.get("issue_description", ""),
            "resolution_notes": inc.get("resolution_notes", ""),
            "resolution_status": r["resolution_status"],
            "environment": inc.get("environment", r.get("environment", "")),
            "incident_date": inc.get("incident_date", ""),
            "similarity_score": r["similarity_score"],
            "combined_score": round(combined_score, 1),
            "confidence": get_confidence_label(r["similarity_score"]),
            "usage_count": usage_count
        })

    # Sort by similarity_score descending (highest confidence first)
    scored_results.sort(key=lambda x: x["similarity_score"], reverse=True)

    # Take top 3
    top_results = scored_results[:3]

    # Build alerts
    alerts = []

    # Recurring pattern detection (check across all resolved, not just top 3)
    recurring = detect_recurring_pattern(scored_results)
    if recurring:
        alerts.append(recurring)

    # Missing resolution detection
    for r in top_results:
        if not r["resolution_notes"] or r["resolution_notes"].strip() == "":
            alerts.append(
                f"⚠️ No resolution found for incident {r['incident_id']}. Escalate to senior engineer."
            )

    # Production environment risk
    for r in top_results:
        if r.get("environment", "").lower() == "prod":
            r["env_badge"] = "🔴 PRODUCTION INCIDENT"
        else:
            r["env_badge"] = ""

    # Note if fewer than 3 results
    note = None
    if len(top_results) < 3:
        note = f"Only {len(top_results)} similar incident(s) found. Consider broadening search criteria."

    return {
        "results": top_results,
        "alerts": alerts,
        "note": note
    }
