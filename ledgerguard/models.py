"""Request and response models used by the API."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class Transaction(BaseModel):
    """A transaction submitted for validation."""

    transaction_id: str = Field(min_length=1, max_length=100)
    account_id: str = Field(min_length=1, max_length=100)
    amount: float = Field(gt=0, le=1_000_000)
    currency: str = Field(default="USD", pattern=r"^[A-Z]{3}$")
    merchant_category: str = Field(default="general", min_length=1, max_length=50)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    account_avg_amount: float | None = Field(default=None, gt=0)
    account_age_days: int = Field(default=365, ge=0)
    is_international: bool = False


class ValidationResult(BaseModel):
    """The rule and model assessment for one transaction."""

    transaction_id: str
    valid: bool
    risk_score: float
    flags: list[str]
    message: str


class HealthResponse(BaseModel):
    """Simple health-check response."""

    status: str
    service: str
