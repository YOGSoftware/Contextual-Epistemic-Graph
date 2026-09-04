"""Build a claim-dependency graph without collapsing claim revisions."""

from ceg import CEG


def main() -> None:
    with CEG(provenance_label="graph-example") as ceg:
        premise = ceg.submit_claim(
            subject="A calibrated instrument",
            predicate="recorded",
            object="a bounded measurement",
        )
        conclusion = ceg.submit_claim(
            subject="The experiment",
            predicate="supports",
            object="the scoped hypothesis",
        )
        conclusion = ceg.link_claims(conclusion, premise)
        graph = ceg.graph()
        print(
            f"Graph {graph.id}@{graph.version}: "
            f"{len(graph.nodes)} nodes, {len(graph.edges)} edge"
        )
        print(
            f"Dependency pins {conclusion.dependencies[0]} while the claim "
            f"is now {conclusion.ref}."
        )


if __name__ == "__main__":
    main()
