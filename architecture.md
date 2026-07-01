# Architecture

## Overview

Amara is an agentic assistant for community health workers (CHWs). A CHW
describes a patient visit in natural language; the agent decides, on its
own, whether to search memory, pull history, or log a new record --
CockroachDB is the persistent memory that makes any of that useful across
sessions, devices, and failures.

```mermaid
flowchart TD
    CHW["Community Health Worker\n(mobile/web client)"] -->|"chat message"| API["FastAPI app\n(app/main.py)"]
    API --> Agent["Agent loop\n(app/agent.py)\nBedrock Converse API"]

    Agent -->|"tool call: find_similar_visits"| Memory["Memory layer\n(app/memory.py)"]
    Agent -->|"tool call: get_patient_history"| Memory
    Agent -->|"tool call: log_visit"| Memory
    Agent -->|"ad hoc read-only query"| MCP["CockroachDB MCP Client\n(app/mcp_client.py)"]

    Memory -->|"embed_text()"| Bedrock["AWS Bedrock\nTitan Embeddings V2\n+ Claude 3.5 Sonnet"]
    Memory -->|"SQL: insert / vector search"| CRDB[("CockroachDB Serverless\nvisits, patients,\nagent_audit_log\n+ Distributed Vector Index")]
    MCP -->|"CockroachDB Cloud\nManaged MCP Server\n(read-only mode)"| CRDB

    Memory -->|"every read/write"| Audit[("agent_audit_log")]

    API -.->|"deployed as"| Lambda["AWS Lambda\n(lambda/handler.py, via Mangum)"]
    Memory -.->|"attachments"| S3[("Amazon S3\nphotos / audio, optional")]
```

## Why CockroachDB is more than a data store here

- **Distributed Vector Indexing** turns every logged visit into a
  semantically searchable case. When a CHW describes new symptoms, the
  agent can recall similar past cases *from the same database that holds
  the operational record* -- no separate vector store, no consistency gap
  between "what we remember" and "what's true."
- **Managed MCP Server** gives the LLM agent a safe, read-only, audited
  path into the cluster, matching the security model you'd actually want
  before letting an autonomous agent near patient data.
- **Resilience**: CHWs often work in areas with unreliable power and
  connectivity. A database that has no maintenance windows and survives
  regional failures is a real operational requirement here, not a nice-to-have.

## Why AWS

- **Bedrock** hosts both the reasoning model (Claude 3.5 Sonnet, via the
  Converse API with tool use) and the embedding model (Titan Text
  Embeddings V2), so the whole AI stack lives in one place with one IAM
  boundary.
- **Lambda** runs the agent as a serverless function -- no server to
  manage in a low-resource deployment context, and it's free at hackathon
  demo scale.
- **S3** (optional path, stubbed for future work) would hold any photo or
  audio attachments from a visit.

## Data flow for the core demo

1. CHW sends a message describing symptoms.
2. Agent (Claude via Bedrock) decides to call `find_similar_visits`.
3. Memory layer embeds the text (Titan) and runs a `<->` distance query
   against CockroachDB's vector index.
4. Agent sees similar past cases, reasons about triage level, and
   responds.
5. CHW confirms; agent calls `log_visit`, which embeds and stores the new
   record -- available for the *next* similarity search immediately.
6. Every step above writes to `agent_audit_log`.
