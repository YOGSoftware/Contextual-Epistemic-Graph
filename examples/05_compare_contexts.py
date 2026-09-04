"""Show why a context mismatch must not be relabeled as contradiction."""

from pathlib import Path

from ceg import CEG

DATASET = Path(__file__).parent / "data" / "contextual_mechanics.json"


def main() -> None:
    with CEG(provenance_label="context-example") as ceg:
        dataset = ceg.load_dataset(DATASET)
        heliocentric = dataset.claim("heliocentric")
        geocentric = dataset.claim("geocentric-frame")
        result = ceg.compare_claim_contexts(heliocentric, geocentric)
        print(f"Relation: {result.relation.value}")
        print(f"Differing ontology properties: {result.mismatched}")
        print("Interpretation: context mismatch is not a contradiction verdict.")


if __name__ == "__main__":
    main()
