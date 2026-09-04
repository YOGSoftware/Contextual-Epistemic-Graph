"""Create, revise, inspect, persist, and reopen one contextual claim."""

from pathlib import Path
from tempfile import TemporaryDirectory

from ceg import CEG


def main() -> None:
    with TemporaryDirectory(prefix="ceg-quickstart-") as directory:
        database = Path(directory) / "research.sqlite3"
        with CEG(database, provenance_label="quickstart") as graph:
            entity = graph.create_entity(
                "Newtonian mechanics", entity_id="newtonian-mechanics"
            )
            claim = graph.submit_claim(
                subject=entity,
                predicate="predicts motion accurately for",
                object="macroscopic low-velocity systems",
                provenance_note="researcher entered a scoped claim",
            )
            claim = graph.add_context(
                claim,
                {
                    "scale": "macroscopic",
                    "velocity regime": "low relative to light",
                },
                definitions={
                    "scale": "Characteristic physical size under study.",
                    "velocity regime": "Velocity range relative to light speed.",
                },
            )
            graph.add_evidence(
                claim,
                source="synthetic:pendulum-log",
                observation="Measured periods agreed within stated resolution.",
                direction="support",
            )
            print(graph.analyze(claim).explain())
            print("\n" + graph.query("Newtonian mechanics").explain())

        with CEG(database, provenance_label="quickstart") as reopened:
            history = reopened.claim_history(claim.id)
            print(f"\nReopened {claim.id} with {len(history)} immutable revisions.")


if __name__ == "__main__":
    main()
