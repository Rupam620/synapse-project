from datetime import datetime
from typing import Any

from pydantic import BaseModel


class ErrorEnvelope(BaseModel):
    code: str
    message: str
    details: Any | None = None
    path: str | None = None
    timestamp: datetime


class ErrorResponse(BaseModel):
    error: ErrorEnvelope
