"""Synthetic training data, feature engineering, and ML risk scoring."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "log_amount",
    "log_amount_ratio",
    "transactions_last_hour",
    "account_age_days",
    "is_international",
    "hour_sin",
    "hour_cos",
]


def engineer_features(transactions: pd.DataFrame) -> pd.DataFrame:
    """Convert transaction fields into numeric features for the model."""
    amount = transactions["amount"].astype(float).clip(lower=0.01)
    average = transactions["account_avg_amount"].astype(float).clip(lower=0.01)
    hour = transactions["hour"].astype(float)

    return pd.DataFrame(
        {
            "log_amount": np.log1p(amount),
            "log_amount_ratio": np.log1p(amount / average),
            "transactions_last_hour": transactions[
                "transactions_last_hour"
            ].astype(float),
            "account_age_days": transactions["account_age_days"].astype(float),
            "is_international": transactions["is_international"].astype(float),
            "hour_sin": np.sin(2 * np.pi * hour / 24),
            "hour_cos": np.cos(2 * np.pi * hour / 24),
        },
        columns=FEATURE_COLUMNS,
    )


def generate_synthetic_data(
    n_samples: int = 5000, random_state: int = 42
) -> tuple[pd.DataFrame, pd.Series]:
    """Create reproducible example transactions and binary risk labels."""
    rng = np.random.default_rng(random_state)
    amounts = rng.lognormal(mean=4.2, sigma=1.15, size=n_samples)
    averages = rng.lognormal(mean=3.8, sigma=0.9, size=n_samples)
    velocities = rng.poisson(lam=2.0, size=n_samples)
    account_ages = rng.integers(1, 2001, size=n_samples)
    international = rng.binomial(1, 0.15, size=n_samples)
    hours = rng.integers(0, 24, size=n_samples)

    raw = pd.DataFrame(
        {
            "amount": amounts,
            "account_avg_amount": averages,
            "transactions_last_hour": velocities,
            "account_age_days": account_ages,
            "is_international": international,
            "hour": hours,
        }
    )
    features = engineer_features(raw)
    linear_risk = (
        -3.2
        + 0.45 * features["log_amount"]
        + 1.0 * features["log_amount_ratio"]
        + 0.25 * features["transactions_last_hour"]
        + 1.4 * features["is_international"]
        - 0.7 * (features["account_age_days"] < 30).astype(float)
    )
    probabilities = 1 / (1 + np.exp(-linear_risk))
    labels = pd.Series(
        rng.binomial(1, probabilities), name="is_risky", dtype=int
    )
    return raw, labels


def create_model() -> Pipeline:
    """Create and fit the scoring pipeline on reproducible synthetic data."""
    transactions, labels = generate_synthetic_data()
    features = engineer_features(transactions)
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=42),
    )
    model.fit(features, labels)
    return model


def evaluate_model() -> dict[str, float]:
    """Train on a holdout split and return common classification metrics."""
    transactions, labels = generate_synthetic_data()
    features = engineer_features(transactions)
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        labels,
        test_size=0.25,
        random_state=42,
        stratify=labels,
    )
    model = make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=42),
    )
    model.fit(x_train, y_train)
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)
    return {
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "precision": float(precision_score(y_test, predictions, zero_division=0)),
        "recall": float(recall_score(y_test, predictions, zero_division=0)),
        "f1": float(f1_score(y_test, predictions, zero_division=0)),
    }


MODEL: Pipeline = create_model()


def score_transaction(transaction: dict) -> float:
    """Return a risk probability between 0 and 1 for one transaction."""
    timestamp = pd.to_datetime(transaction["timestamp"], utc=True)
    average = transaction.get("account_avg_amount") or transaction["amount"]
    row = pd.DataFrame(
        [
            {
                "amount": transaction["amount"],
                "account_avg_amount": average,
                "transactions_last_hour": transaction.get(
                    "transactions_last_hour", 0
                ),
                "account_age_days": transaction.get("account_age_days", 365),
                "is_international": transaction.get("is_international", False),
                "hour": timestamp.hour,
            }
        ]
    )
    features = engineer_features(row)
    return float(MODEL.predict_proba(features)[0, 1])
