"""
Amara's agent loop.

Uses Bedrock's Converse API with tool use so the model can decide, on its
own, when to search past cases, pull a patient's history, or log a new
visit -- rather than us hardcoding the control flow. This is the
"agentic" part: the LLM chooses which memory operations to invoke.
"""
import json

import boto3

from app.config import settings
from app.memory import find_similar_visits, get_patient_history, log_visit

_client = None

SYSTEM_PROMPT = """You are Amara, an AI assistant for community health workers (CHWs) \
in under-resourced clinics. A CHW will describe a patient visit to you. Your job:

1. If it's useful, search past visits for similar cases using find_similar_visits.
2. If a patient_id is known, pull their history with get_patient_history.
3. Suggest a triage_level (low, medium, high, emergency) based on symptoms and any \
   similar past cases, and briefly explain why.
4. When the CHW confirms, log the visit using log_visit.

Be concise and practical -- CHWs are working in the field, often with limited time \
and connectivity. Never claim certainty about a diagnosis; you are a decision-support \
aid, not a replacement for clinical judgment."""

TOOLS = [
    {
        "toolSpec": {
            "name": "find_similar_visits",
            "description": "Semantic search over past clinic visits for cases with similar symptoms.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "symptoms": {"type": "string", "description": "Symptom description to search for"},
                    },
                    "required": ["symptoms"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "get_patient_history",
            "description": "Retrieve the full visit history for a specific patient.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "patient_id": {"type": "string"},
                    },
                    "required": ["patient_id"],
                }
            },
        }
    },
    {
        "toolSpec": {
            "name": "log_visit",
            "description": "Store a new visit record with symptoms, notes, and triage level.",
            "inputSchema": {
                "json": {
                    "type": "object",
                    "properties": {
                        "patient_id": {"type": "string"},
                        "symptoms": {"type": "string"},
                        "notes": {"type": "string"},
                        "triage_level": {"type": "string", "enum": ["low", "medium", "high", "emergency"]},
                    },
                    "required": ["patient_id", "symptoms", "triage_level"],
                }
            },
        }
    },
]


def _get_client():
    global _client
    if _client is None:
        _client = boto3.client(
            "bedrock-runtime",
            region_name=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id or None,
            aws_secret_access_key=settings.aws_secret_access_key or None,
        )
    return _client


def _dispatch_tool(session_id: str, name: str, tool_input: dict) -> dict:
    if name == "find_similar_visits":
        return {"results": find_similar_visits(session_id, tool_input["symptoms"])}
    if name == "get_patient_history":
        return {"results": get_patient_history(session_id, tool_input["patient_id"])}
    if name == "log_visit":
        visit_id = log_visit(
            session_id,
            patient_id=tool_input["patient_id"],
            symptoms=tool_input["symptoms"],
            notes=tool_input.get("notes", ""),
            triage_level=tool_input["triage_level"],
        )
        return {"visit_id": visit_id, "status": "logged"}
    return {"error": f"unknown tool {name}"}


def run_agent_turn(session_id: str, messages: list[dict]) -> tuple[str, list[dict]]:
    """
    Runs one full agent turn, including any tool-use round trips, and
    returns (final_text_response, updated_messages).
    """
    client = _get_client()

    while True:
        response = client.converse(
            modelId=settings.bedrock_chat_model_id,
            system=[{"text": SYSTEM_PROMPT}],
            messages=messages,
            toolConfig={"tools": TOOLS},
        )
        output_message = response["output"]["message"]
        messages.append(output_message)

        if response["stopReason"] != "tool_use":
            final_text = "".join(
                block["text"] for block in output_message["content"] if "text" in block
            )
            return final_text, messages

        tool_results = []
        for block in output_message["content"]:
            if "toolUse" in block:
                tool_use = block["toolUse"]
                result = _dispatch_tool(session_id, tool_use["name"], tool_use.get("input", {}))
                tool_results.append(
                    {
                        "toolResult": {
                            "toolUseId": tool_use["toolUseId"],
                            "content": [{"json": result}],
                        }
                    }
                )
        messages.append({"role": "user", "content": tool_results})
