-- Synthetic demo data only -- no real patients. Run after schema.sql.
-- These visits give the vector index something to find similarity against
-- when you demo a new, similar symptom description live.

INSERT INTO patients (id, display_name, region) VALUES
    ('11111111-1111-1111-1111-111111111111', 'Patient A4F2', 'Edo State'),
    ('22222222-2222-2222-2222-222222222222', 'Patient B7C9', 'Edo State'),
    ('33333333-3333-3333-3333-333333333333', 'Patient D2E1', 'Delta State')
ON CONFLICT DO NOTHING;

-- Note: embeddings for these rows should be generated via the app's
-- embed_text() function (scripts/seed_visits.py) rather than hardcoded
-- here, since they depend on the live Bedrock embedding model. This file
-- only seeds the patient records; run:
--
--   python scripts/seed_visits.py
--
-- to populate visits with real embeddings for a working vector-search demo.
