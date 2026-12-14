"""Print evaluation metrics for the synthetic-data risk scoring model."""

from ledgerguard.risk_model import evaluate_model


def main() -> None:
    metrics = evaluate_model()
    print("Synthetic transaction risk model (25% holdout set)")
    for name, value in metrics.items():
        print(f"{name.upper():<10} {value:.3f}")


if __name__ == "__main__":
    main()
