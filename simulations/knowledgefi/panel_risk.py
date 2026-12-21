"""Exact synthetic panel-capture scenarios, conditional on known group counts."""

from fractions import Fraction
from math import comb


def capture(
    groups: int, compromised: int, educator_groups: int, compromised_educators: int
) -> Fraction:
    """Each group has one eligible human. Exclusions have already run."""
    if not (
        groups >= 3
        and 0 < educator_groups <= groups
        and 0 <= compromised_educators <= educator_groups
        and 0 <= compromised - compromised_educators <= groups - educator_groups
    ):
        raise ValueError("Invalid eligible group counts")
    if compromised < 3 or not compromised_educators:
        return Fraction(0)
    checker = Fraction(compromised_educators, educator_groups)
    reviewers = Fraction(comb(compromised - 1, 2), comb(groups - 1, 2))
    return checker * reviewers


def main() -> None:
    print(
        "Synthetic groups | compromised | educators | compromised educators | all three captured"
    )
    for scenario in (
        (20, 2, 5, 1),
        (20, 4, 5, 1),
        (20, 4, 5, 2),
        (20, 4, 1, 1),
        (6, 3, 2, 1),
        (3, 3, 1, 1),
    ):
        risk = capture(*scenario)
        print(*scenario, f"{risk} ({float(risk):.3%})", sep=" | ")
    print("No-credit control issues zero study credits in every scenario.")
    print("Full panel capture is only one failure mode. These are not fraud rates.")


if __name__ == "__main__":
    main()
