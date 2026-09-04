"""Run a deterministic structural experiment over the teaching fixture."""

import argparse
import json
from pathlib import Path

from ceg import CEG

DEFAULT_DATASET = Path(__file__).parent / "data" / "contextual_mechanics.json"


def run(dataset_path: Path) -> dict[str, object]:
    with CEG(provenance_label="research-experiment") as ceg:
        dataset = ceg.load_dataset(dataset_path)
        claims = tuple(claim for _, claim in dataset.claims)
        statements: dict[str, int] = {}
        for claim in claims:
            statements[claim.statement] = statements.get(claim.statement, 0) + 1
        return {
            "dataset": dataset.dataset_id,
            "dataset_version": dataset.version,
            "license": dataset.license,
            "method": "ceg.examples.structural-audit-v1",
            "claim_count": len(claims),
            "duplicate_statement_groups": sum(
                count > 1 for count in statements.values()
            ),
            "claims_missing_context": sum(claim.context is None for claim in claims),
            "derived_claims": sum(bool(claim.dependencies) for claim in claims),
            "copied_evidence": sum(
                bundle.evidence.link.copies is not None
                for claim in claims
                for bundle in claim.evidence
            ),
            "multi_revision_claims": sum(
                len(ceg.claim_history(claim)) > 1 for claim in claims
            ),
            "limitations": [
                "Structural counts do not establish truth or scientific validity.",
                "The fixture is synthetic and intended for software behavior tests.",
                "Evidence directions are declarations; copied evidence is not independent.",
            ],
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run(args.dataset)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is not None:
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Wrote reproducible result to {args.output}")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
