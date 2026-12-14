from fastapi.testclient import TestClient

from ledgerguard.api import app


def test_health_validation_and_audit(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "LEDGERGUARD_DB_PATH", str(tmp_path / "test-ledgerguard.db")
    )
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        payload = {
            "transaction_id": "api-txn-1",
            "account_id": "api-acct-1",
            "amount": 25.0,
            "account_avg_amount": 50.0,
        }
        first = client.post("/transactions/validate", json=payload)
        second = client.post("/transactions/validate", json=payload)
        assert first.status_code == 200
        assert second.status_code == 200
        assert "duplicate_transaction_id" in second.json()["flags"]

        audit = client.get("/audit")
        assert audit.status_code == 200
        assert audit.json()["count"] == 2
        assert audit.json()["records"][0]["transaction_id"] == "api-txn-1"


def test_transaction_schema_rejects_non_positive_amount(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "LEDGERGUARD_DB_PATH", str(tmp_path / "invalid-ledgerguard.db")
    )
    with TestClient(app) as client:
        response = client.post(
            "/transactions/validate",
            json={
                "transaction_id": "bad-txn",
                "account_id": "acct",
                "amount": 0,
            },
        )
    assert response.status_code == 422
