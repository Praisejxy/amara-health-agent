# Amara -- Agentic Health Memory for Community Health Workers

Built for the [CockroachDB × AWS Hackathon: Build with Agentic Memory](https://cockroachdb-ai.devpost.com/).

Amara is an AI field assistant for community health workers (CHWs) in
under-resourced clinics. A CHW describes a patient visit in plain
language; Amara semantically recalls similar past cases, pulls patient
history, suggests a triage level, and logs the new visit -- all backed by
CockroachDB as its persistent, distributed memory layer.

> ⚠️ **Demo data only.** This project uses synthetic patient records for
> demonstration purposes. It is not HIPAA/NDPR-compliant and is not
> intended for use with real patient data as-is.

## Why this matters

CHWs in rural and under-resourced clinics often have no continuity of
records between visits, and work with unreliable power/connectivity. A
memory system for an AI agent in this context needs to survive failures
and never go down -- which is exactly the problem CockroachDB is built to
solve, not just a convenient buzzword fit.

## CockroachDB tools used

| Tool | How it's used |
|---|---|
| **Distributed Vector Indexing** | Every visit's symptom text is embedded (Titan Embeddings V2) and stored in a `VECTOR(1024)` column with a `VECTOR INDEX`. The agent runs cosine-distance (`<->`) queries to find similar past cases in real time -- see `app/memory.py::find_similar_visits`. |
| **Cloud Managed MCP Server** | `app/mcp_client.py` connects Amara's own agent to CockroachDB's MCP server (read-only mode) for ad hoc history lookups, in addition to using it at development time via Claude Code/Cursor for schema inspection and debugging. |

## AWS services used

| Service | How it's used |
|---|---|
| **Amazon Bedrock** | Claude 3.5 Sonnet (via the Converse API with tool use) drives the agent's reasoning and decides which memory tools to call. Titan Text Embeddings V2 generates the vectors stored in CockroachDB. |
| **AWS Lambda** | The FastAPI app is wrapped with Mangum and deployable as a Lambda function (`lambda/handler.py`), exposed via a free Lambda Function URL. |
| **Amazon S3** *(optional path)* | Reserved for storing visit photo/audio attachments; not required for the core demo. |

## Architecture

See [`architecture.md`](./architecture.md) for the full diagram and data flow.

## Project structure

```
amara-health-agent/
├── app/
│   ├── main.py            # FastAPI app
│   ├── agent.py            # Bedrock Converse API agent loop with tool use
│   ├── memory.py            # Core memory ops: log_visit, find_similar_visits, get_patient_history
│   ├── mcp_client.py         # CockroachDB Managed MCP Server client
│   ├── embeddings.py         # Bedrock Titan embeddings
│   ├── db.py               # CockroachDB connection pool
│   ├── config.py            # Settings from .env
│   └── routes/              # /chat, /patients endpoints
├── db/
│   ├── schema.sql           # CockroachDB schema incl. vector index
│   └── seed.sql             # Synthetic demo patients
├── scripts/
│   └── seed_visits.py         # Seeds demo visits with real embeddings
├── lambda/
│   ├── handler.py            # Lambda entry point (Mangum wrapper)
│   └── DEPLOY.md            # Free-tier deployment instructions
├── demo/
│   └── demo_script.md         # Script for the <3 min demo video
└── architecture.md
```

## Setup (free tier)

### 1. CockroachDB Serverless (free)

1. Create a free cluster at [cockroachlabs.cloud](https://cockroachlabs.cloud) (50M request units + 10GiB free, no card required).
2. Copy the connection string into `.env` as `COCKROACH_DATABASE_URL`.
3. Create an MCP service account key in the Cloud Console and set `COCKROACH_MCP_API_KEY`.
4. Run the schema:
   ```bash
   cockroach sql --url "$COCKROACH_DATABASE_URL" -f db/schema.sql
   cockroach sql --url "$COCKROACH_DATABASE_URL" -f db/seed.sql
   ```

### 2. AWS Bedrock

1. In the AWS Console: Bedrock → Model access → enable Claude 3.5 Sonnet and Titan Text Embeddings V2 (free to enable, pay-per-token on use only).
2. Create an IAM user/role scoped to `bedrock:InvokeModel`, and set `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` in `.env`.

### 3. Install and run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in your values
python scripts/seed_visits.py
uvicorn app.main:app --reload
```

Visit `http://localhost:8000/docs` for the interactive API, or POST to
`/chat` with a message like:

```json
{"message": "New patient, high fever and chills for two days, what should I do?"}
```

### 4. Deploy to AWS Lambda (free tier)

See [`lambda/DEPLOY.md`](./lambda/DEPLOY.md).

## Judging criteria mapping

- **Agentic Memory Design**: memory spans structured visit records,
  vector embeddings for semantic recall, and a full audit trail --
  used for real triage decisions, not toy queries.
- **Technical Implementation**: agent decides which memory tools to call
  via Bedrock's native tool-use API; CockroachDB accessed both directly
  (writes, vector search) and via MCP (safe reads).
- **Real-World Impact**: addresses a genuine continuity-of-care gap for
  CHWs in low-resource settings.
- **Production Readiness**: every memory operation is audited
  (`agent_audit_log`); MCP server runs read-only by default; connection
  pooling for Lambda's warm-start reuse.
- **Creativity & Originality**: applies agentic memory to healthcare
  field work rather than a developer-tooling use case.

## License

MIT -- see [`LICENSE`](./LICENSE).
