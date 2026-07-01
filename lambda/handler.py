"""
AWS Lambda entry point.

Wraps the FastAPI app with Mangum so the exact same code runs locally
(uvicorn) and in Lambda (behind API Gateway or a Function URL) --
no duplicated logic between dev and prod.

Deploy notes: see lambda/DEPLOY.md
"""
from mangum import Mangum

from app.main import app

handler = Mangum(app)
