# Demo Video Script (target: under 3 minutes)

Goal: judges should walk away certain that CockroachDB is doing real
agentic memory work, not decoration. Lead with the "wow moment" --
semantic recall of a similar past case -- as early as possible.

## Structure

**0:00-0:20 -- Hook + problem**
"Community health workers in under-resourced clinics often have no record
of a patient's last visit. Amara fixes that -- an AI field assistant with
memory that never goes down, powered by CockroachDB and AWS."
(Show a CHW-style mobile mockup or terminal, keep it simple.)

**0:20-0:45 -- Show the architecture, fast**
Screen-share `architecture.md`'s diagram for ~10 seconds while narrating:
"Every visit gets embedded and stored in CockroachDB with distributed
vector indexing. The agent runs on Claude via AWS Bedrock, deployed on
Lambda, and reads the database safely through CockroachDB's Managed MCP
Server."

**0:45-1:45 -- Live demo: the core loop**
1. Type into `/chat`: "New patient, high fever and chills for two days,
   what should I do?"
2. Show the agent calling `find_similar_visits` (visible in logs/terminal)
   and returning a similar seeded case ("Patient A4F2 -- high fever,
   chills, severe headache -- suspected malaria, marked high triage").
3. Agent responds with a triage suggestion referencing that similar case.
4. Confirm the visit; show `log_visit` firing and a new row appearing in
   the CockroachDB Cloud Console (SQL tab: `SELECT * FROM visits ORDER BY
   created_at DESC LIMIT 1`).
5. Immediately run a second, slightly different query in `/chat` and show
   it now also surfaces the visit you *just* logged -- proving memory
   persists and updates live.

**1:45-2:15 -- Show the audit trail**
Query `agent_audit_log` live in the CockroachDB console: "Every read and
write the agent makes is logged -- this is what makes it safe to trust an
autonomous agent with sensitive data in production."

**2:15-2:40 -- MCP + resilience story**
Briefly show `app/mcp_client.py` and mention: "The agent also reads
through CockroachDB's Managed MCP server in read-only mode -- and because
CockroachDB is distributed with no maintenance windows, this keeps
working even if a region goes down, which matters for clinics with
unreliable infrastructure."

**2:40-3:00 -- Close**
"Amara -- agentic memory that's actually built for the field. Built with
CockroachDB and AWS Bedrock, Lambda, and S3. Code's open source, link
below."

## Recording tips
- Use OBS Studio (free) or QuickTime screen recording.
- Keep terminal font large (18pt+) for readability.
- Cut dead air in editing -- aim to actually land at ~2:45, not right at
  the 3:00 limit, in case of upload/processing quirks.
