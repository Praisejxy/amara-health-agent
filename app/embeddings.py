"""
Text embeddings via AWS Bedrock (Amazon Titan Text Embeddings V2).

This is the bridge between AWS (Bedrock) and CockroachDB (vector storage):
we turn clinical notes into a 1024-dim vector here, then store/query that
vector directly in CockroachDB using its Distributed Vector Indexing.
"""
import json

import boto3

from app.config import settings

_client = None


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


def embed_text(text: str) -> list[float]:
    """Return a 1024-dim embedding vector for the given text."""
    client = _get_client()
    body = json.dumps({"inputText": text, "dimensions": 1024, "normalize": True})
    response = client.invoke_model(
        modelId=settings.bedrock_embedding_model_id,
        body=body,
        contentType="application/json",
        accept="application/json",
    )
    payload = json.loads(response["body"].read())
    return payload["embedding"]


def vector_to_pgvector(vec: list[float]) -> str:
    """Format a Python float list as a pgvector/CockroachDB VECTOR literal."""
    return "[" + ",".join(str(v) for v in vec) + "]"
