from ledgerguard.models import Transaction
from ledgerguard.validator import validate_rules


def make_transaction(**overrides) -> Transaction:
    values = {
        "transaction_id": "txn-1",
        "account_id": "acct-1",
        "amount": 100.0,
    }
    values.update(overrides)
    return Transaction(**values)


def test_clean_transaction_has_no_flags():
    flags = validate_rules(
        make_transaction(),
        duplicate_id=False,
        recent_transaction_count=0,
        previous_amounts=[80.0, 100.0, 120.0],
    )
    assert flags == []


def test_duplicate_spike_and_velocity_are_flagged():
    flags = validate_rules(
        make_transaction(amount=400.0),
        duplicate_id=True,
        recent_transaction_count=5,
        previous_amounts=[100.0, 110.0, 120.0],
    )
    assert "duplicate_transaction_id" in flags
    assert "unusual_amount_spike" in flags
    assert "unusual_transaction_velocity" in flags


def test_amount_above_absolute_limit_is_flagged():
    flags = validate_rules(
        make_transaction(amount=10_001.0),
        duplicate_id=False,
        recent_transaction_count=0,
        previous_amounts=[],
    )
    assert "amount_above_limit" in flags
