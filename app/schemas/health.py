from datetime import datetime
from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response schema for verifying backend & DB connectivity."""

    status: str
    app_name: str
    version: str
    environment: str
    database_connected: bool
    gemini_configured: bool
    timestamp: datetime
