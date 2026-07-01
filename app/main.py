from fastapi import FastAPI

from app.routes import chat, patients

app = FastAPI(
    title="Amara -- Agentic Health Memory",
    description="AI field assistant for community health workers, backed by CockroachDB.",
    version="0.1.0",
)

app.include_router(patients.router, tags=["patients"])
app.include_router(chat.router, tags=["chat"])


@app.get("/health")
def health():
    return {"status": "ok"}
