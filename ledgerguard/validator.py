"""Rule-based transaction checks."""

from statistics import median

from ledgerguard.models import Transaction

MAX_TRANSACTION_AMOUNT = 10_000.0
SPIKE_MULTIPLIER = 3.0
MAX_TRANSACTIONS_PER_HOUR = 5


def validate_rules(
    transaction: Transaction,
    *,
    duplicate_id: bool,
    recent_transaction_count: int,
    previous_amounts: list[float],
) -> list[str]:
    """Return rule flags; an empty list means no rule was triggered."""
    flags: list[str] = []

    if duplicate_id:
        flags.append("duplicate_transaction_id")

    if transaction.amount > MAX_TRANSACTION_AMOUNT:
        flags.append("amount_above_limit")

    reference_amount = transaction.account_avg_amount
    if reference_amount is None and previous_amounts:
        reference_amount = median(previous_amounts)
    if (
        reference_amount is not None
        and transaction.amount > reference_amount * SPIKE_MULTIPLIER
    ):
        flags.append("unusual_amount_spike")

    if recent_transaction_count >= MAX_TRANSACTIONS_PER_HOUR:
        flags.append("unusual_transaction_velocity")

    return flags
