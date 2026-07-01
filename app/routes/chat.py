import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.agent import run_agent_turn

router = APIRouter()

# In-memory session store for demo purposes. A real deployment would persist
# this in CockroachDB's agent_memory table too -- left as a documented next
# step in the README to keep the MVP tight for judging.
_sessions: dict[str, list[dict]] = {}


class ChatRequest(BaseModel):
    session_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    session_id = req.session_id or str(uuid.uuid4())
    messages = _sessions.setdefault(session_id, [])
    messages.append({"role": "user", "content": [{"text": req.message}]})

    reply, updated_messages = run_agent_turn(session_id, messages)
    _sessions[session_id] = updated_messages

    return ChatResponse(session_id=session_id, reply=reply)
