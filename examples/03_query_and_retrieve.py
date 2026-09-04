"""Load a fixture and explain candidate retrieval without claiming truth."""

from pathlib import Path

from ceg import CEG

DATASET = Path(__file__).parent / "data" / "contextual_mechanics.json"


def main() -> None:
    with CEG(provenance_label="retrieval-example") as ceg:
        print(ceg.load_dataset(DATASET))
        result = ceg.query("Newtonian mechanics low velocity", max_results=5)
        print(result.explain())


if __name__ == "__main__":
    main()
