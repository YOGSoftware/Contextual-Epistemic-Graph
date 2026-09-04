"""Trace evidence provenance through a distinct activity to the root."""

from pathlib import Path

from ceg import CEG

DATASET = Path(__file__).parent / "data" / "contextual_mechanics.json"


def main() -> None:
    with CEG(provenance_label="provenance-example") as ceg:
        dataset = ceg.load_dataset(DATASET)
        claim = dataset.claim("newtonian-macro")
        evidence = claim.evidence[0]
        print(f"Evidence: {evidence}")
        print(ceg.provenance_of(evidence.evidence).explain())
        copied = claim.evidence[1].evidence.link
        print(
            f"Copied-source link pins {copied.copies}@{copied.copies_version}; "
            "it is not counted as independent corroboration by this example."
        )


if __name__ == "__main__":
    main()
