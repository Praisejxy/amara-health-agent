"""
Seed a handful of synthetic visits WITH real embeddings, so the vector
search demo has something meaningful to find. Run after db/schema.sql
and db/seed.sql:

    python scripts/seed_visits.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.memory import log_visit  # noqa: E402

DEMO_PATIENTS = {
    "A4F2": "11111111-1111-1111-1111-111111111111",
    "B7C9": "22222222-2222-2222-2222-222222222222",
    "D2E1": "33333333-3333-3333-3333-333333333333",
}

DEMO_VISITS = [
    ("A4F2", "High fever, chills, and severe headache for 3 days", "Suspected malaria, no rapid test on site", "high"),
    ("A4F2", "Mild cough and runny nose", "Likely common cold, advised rest and fluids", "low"),
    ("B7C9", "Persistent fever, joint pain, and fatigue for a week", "Possible typhoid, referred to clinic for blood test", "high"),
    ("B7C9", "Diarrhea and mild dehydration", "Given ORS, advised follow-up if symptoms persist", "medium"),
    ("D2E1", "Sudden high fever with chills and body aches, started yesterday", "New case, monitoring closely", "high"),
]

if __name__ == "__main__":
    for short_name, symptoms, notes, triage in DEMO_VISITS:
        patient_id = DEMO_PATIENTS[short_name]
        visit_id = log_visit("seed-script", patient_id, symptoms, notes, triage)
        print(f"Seeded visit {visit_id} for {short_name}: {symptoms[:40]}...")
    print("Done. Vector index will build asynchronously over these rows.")
