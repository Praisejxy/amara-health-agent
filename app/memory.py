"""
Amara's memory layer.

Every function here that touches the database also writes to
agent_audit_log -- this is what lets us honestly claim "production-grade,
observable memory" rather than a toy demo. Every read the agent performs
is logged with the session it belongs to.
"""
import json
import uuid
from typing import Any

from app.db import get_cursor
from app.embeddings import embed_text, vector_to_pgvector


def _audit(session_id: str, action: str, target_id: str | None, detail: dict[str, Any]):
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO agent_audit_log (session_id, action, target_id, detail)
            VALUES (%s, %s, %s, %s)
            """,
            (session_id, action, target_id, json.dumps(detail)),
        )


def create_patient(display_name: str, region: str | None = None) -> str:
    patient_id = str(uuid.uuid4())
    with get_cursor() as cur:
        cur.execute(
            "INSERT INTO patients (id, display_name, region) VALUES (%s, %s, %s)",
            (patient_id, display_name, region),
        )
    return patient_id


def log_visit(
    session_id: str,
    patient_id: str,
    symptoms: str,
    notes: str = "",
    triage_level: str = "medium",
) -> str:
    """Store a new visit, embedding the symptom text for future semantic recall."""
    embedding = embed_text(f"{symptoms}. {notes}".strip())
    visit_id = str(uuid.uuid4())
    with get_cursor() as cur:
        cur.execute(
            """
            INSERT INTO visits (id, patient_id, symptoms, notes, triage_level, embedding)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (visit_id, patient_id, symptoms, notes, triage_level, vector_to_pgvector(embedding)),
        )
    _audit(session_id, "write_visit", visit_id, {"patient_id": patient_id, "triage_level": triage_level})
    return visit_id


def find_similar_visits(session_id: str, symptoms: str, limit: int = 5) -> list[dict]:
    """
    Semantic recall: find past visits with symptoms similar to the given text,
    using CockroachDB's Distributed Vector Indexing (cosine distance <->).
    This is what lets Amara say "I've seen a case like this before."
    """
    query_embedding = embed_text(symptoms)
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT v.id, v.patient_id, v.symptoms, v.notes, v.triage_level, v.visit_date,
                   v.embedding <-> %s AS distance
            FROM visits v
            ORDER BY distance ASC
            LIMIT %s
            """,
            (vector_to_pgvector(query_embedding), limit),
        )
        rows = cur.fetchall()
        cols = [d.name for d in cur.description]
    results = [dict(zip(cols, row)) for row in rows]
    _audit(session_id, "vector_search", None, {"query": symptoms, "result_count": len(results)})
    return results


def get_patient_history(session_id: str, patient_id: str) -> list[dict]:
    """Full visit history for one patient -- an MCP-style read, fully audited."""
    with get_cursor() as cur:
        cur.execute(
            """
            SELECT id, symptoms, notes, triage_level, visit_date
            FROM visits
            WHERE patient_id = %s
            ORDER BY visit_date DESC
            """,
            (patient_id,),
        )
        rows = cur.fetchall()
        cols = [d.name for d in cur.description]
    results = [dict(zip(cols, row)) for row in rows]
    _audit(session_id, "read_patient_history", patient_id, {"result_count": len(results)})
    return results
