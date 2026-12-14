"""FastAPI application for transaction validation and audit access."""

from fastapi import FastAPI, Query

from ledgerguard.models import HealthResponse, Transaction, ValidationResult
from ledgerguard.risk_model import score_transaction
from ledgerguard.storage import (
    get_transaction_context,
    initialize_database,
    list_audit_records,
    write_audit_record,
)
from ledgerguard.validator import validate_rules

app = FastAPI(
    title="LedgerGuard API",
    description="A beginner-friendly transaction validation and risk scoring demo.",
    version="1.0.0",
)

RISK_SCORE_THRESHOLD = 0.75


@app.on_event("startup")
def startup() -> None:
    initialize_database()


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="ledgerguard")


@app.post("/transactions/validate", response_model=ValidationResult)
def validate_transaction(transaction: Transaction) -> ValidationResult:
    duplicate, recent_count, previous_amounts = get_transaction_context(transaction)
    transaction_data = transaction.model_dump()
    transaction_data["transactions_last_hour"] = recent_count
    risk_score = score_transaction(transaction_data)
    flags = validate_rules(
        transaction,
        duplicate_id=duplicate,
        recent_transaction_count=recent_count,
        previous_amounts=previous_amounts,
    )
    if risk_score >= RISK_SCORE_THRESHOLD:
        flags.append("high_ml_risk")

    result = ValidationResult(
        transaction_id=transaction.transaction_id,
        valid=not flags,
        risk_score=round(risk_score, 4),
        flags=flags,
        message="Transaction passed all checks."
        if not flags
        else "Transaction was flagged for review.",
    )
    write_audit_record(transaction, result)
    return result


@app.get("/audit")
def get_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    account_id: str | None = Query(default=None, min_length=1, max_length=100),
) -> dict:
    records = list_audit_records(
        limit=limit, offset=offset, account_id=account_id
    )
    return {"count": len(records), "records": records}
