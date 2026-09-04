"""Inspect evidence and a bounded conditional reasoning result."""

from pathlib import Path

from ceg import CEG

DATASET = Path(__file__).parent / "data" / "contextual_mechanics.json"


def main() -> None:
    with CEG(provenance_label="analysis-example") as ceg:
        dataset = ceg.load_dataset(DATASET)
        claim = dataset.claim("newtonian-macro")
        result = ceg.reason(
            claim,
            target="classical_applicable",
            facts=("macroscopic", "low_velocity"),
            rules=(
                (
                    "classical-regime",
                    ("macroscopic", "low_velocity"),
                    "classical_applicable",
                ),
            ),
        )
        print(f"Reasoning returned {result.status.value}; it is conditional.")
        print(ceg.analyze(claim).explain())


if __name__ == "__main__":
    main()
