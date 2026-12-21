# KnowledgeFi

KnowledgeFi is an optional experiment in rewarding work that helps others
learn, reproduce findings and repair errors. [Run the classroom pilot](COMMUNITY.md)
or [read the decision record](adr/0028-community-pilot.md). CEG can operate
without it. No transfer, vote, reputation score or balance changes the graph's
assessment of a claim.

## What runs today

The application in [ceg/community](../ceg/community/) adds an offline review
and reward workflow. It uses CEG's versioned claims, source observations,
provenance, human validation and transactional SQLite storage. Every pilot has
one trusted local steward. The existing [economics control](adr/0026-simulation-first-no-transfer-economics-baseline.md)
still abstains from paying for procedural agreement. The experimental units
below are nonfinancial classroom records.

| Event | Eligible action in pilot v1 |
|---|---|
| Submission, assignment, one vote, a view, reaction or GitHub merge | None |
| Two supporting reviewers and an educator's independent usefulness check | One mark for the author of a discovery, replication, explanation or correction |
| Two rejecting reviewers on a previously supported case plus a useful independent challenge | One mark for the challenger |
| Decisive panel with individual reviews explicitly credited by the checker | One mark per named reviewer, including for useful rejections |
| Contested or abstaining panel | No marks. Preserve uncertainty and dissent. |
| Challenge admitted | Immediately retire that round's marks. Reassess the new revision separately. |
| Old claim modified outside the review process | Old marks become ineligible. Inspect the change before further action. |

**The units have different jobs.** Each mark becomes active after a seven-day
hold. It identifies the actor, subject, exact revision, procedural outcome,
source, checker, model if applicable and journal receipt. A human gets one
subject-specific study credit per active mark. An AI gets zero. Credits cannot
be transferred, purchased, converted to a grade or used to choose reviewers.
There is no reward for the assigning steward or the value checker in that role.

A subject credential uses the most recent qualifying pair of active
non-review marks from the last 180 days after maturation. Their sources and
educator groups must differ and the model labels must match. Verify the
current pair against the issuing journal, including after a correction.
A single counterexample can invalidate a required mark. A person with other
qualifying work can still show that work. No numerical expertise, truth
probability or predictive accuracy is inferred [ADR 0022](adr/0022-conservative-procedural-reputation-history.md).

Each distinct mock lesson costs one study credit. Repeated requests for the
same actor, subject and resource return the first receipt. The balance is
active human marks minus distinct purchases, floored at zero. If challenged
work already funded a lesson, the system retains the receipt and offsets the
deficit against future credits. An already learned lesson cannot be taken
back. The local database contains no monetary transfers or bearer tokens.

## What cheating costs

The design aims to make a false claim expensive to sustain and inexpensive
to question. The following controls depend on a trustworthy steward.
They are testable policy choices. There is no measured break-even cost for
cheating.

| Attempt | Enforced constraint | Remaining weakness |
|---|---|---|
| Invent aliases or act through a sponsored AI | Group-first random selection, no author group on the panel, one shared cap of three submissions and a separate cap of three marks per group per UTC ISO week | Hidden common control and biased enrollment can defeat this [DOUCEUR-2002]. |
| Hand-pick friendly reviewers or trade reviews | Two human groups and an educator group, qualified in the subject. Draw once, exclude direct reciprocal author assignments. | Longer rings, bribery and biased pools remain possible. The draw cannot be publicly audited for randomness. |
| Farm volume or copy evidence | Reject normalized duplicate source/observation pairs, common DOI aliases, copied panel rationales and reused check sources. Require a separate sourced check. | Paraphrases and hidden source dependence require inspection [DONG-ETAL-2009]. |
| Buy authority or spend twice | No transfers or stake. Live subject checks, transactional appends and idempotent resource access. | A compromised issuer or a client trusting stale screenshots can lie. |
| Exploit an early error | Delayed eligibility, open challenges, fresh groups, old awards retired, prior spending retained | Review delays and malicious challenges can block legitimate work. Screen new evidence and arrange an independent appeal. |
| Get an AI account to reward its sponsor | Require sponsor group, version disclosure and human reviews. No machine spending, automatic promotion or sponsor payout. | Operators can conceal automation or seek prestige. Model identity is self-reported. |
| Control every check | Independent assignments, traceable decisions and a public route for counterevidence | A captured roster, compromised database, clock or steward defeats the experiment. |

### Synthetic stress test

Run `python3 simulations/knowledgefi/panel_risk.py`. The calculation assumes one
eligible human per group, fixed eligible groups after exclusions, uniform
selection of an educator group and two other groups without replacement.
A compromised group always cooperates with the attacker. It computes only the
chance all three selected groups are compromised, conditional on that roster.

| Eligible groups | Compromised | Educator groups | Compromised educators | Complete capture per draw |
|---:|---:|---:|---:|---:|
| 20 | 2 | 5 | 1 | 0% |
| 20 | 4 | 5 | 1 | 0.351% |
| 20 | 4 | 5 | 2 | 0.702% |
| 20 | 4 | 1 | 1 | 1.754% |
| 6 | 3 | 2 | 1 | 5% |
| 3 | 3 | 1 | 1 | 100% |

A small educator pool is a concentration risk in these scenarios. Honest
reviewers can also be mistaken, as [the worked example](../examples/08_knowledgefi.py)
demonstrates. These exact synthetic probabilities do not estimate actual
fraud, attack profitability or educational benefit. The no-credit control
issues zero credits in every case. Test coverage includes concurrent spending,
stale credentials, conflict screening, dissent, replay, challenges and clock
rollback in [the integration suite](../tests/integration/test_knowledgefi.py).

## Before connecting a YOG education app

1. Compare private, consented pilots against no rewards and grants. Measure
   independent reproduction, error correction time, later learning gains,
   false reversals, unresolved cases, group concentration and barriers to
   participation. Do not optimize for submission volume [GOODHART-1984].
2. Establish independent identity and sponsor verification, private conflict
   checks, safe reporting, source rights, privacy and retention. Provide
   alternatives for learners without credentials or access to a large panel.
3. Design a trusted issuer and authenticated app integration. Bind each check
   to the requesting subject and person. Recheck active evidence, authorize
   catalogue prices on the server, handle retries and revocation, and audit
   backups and incident recovery. Keep core study material broadly available.
4. Obtain independent security, educational and policy review. Pause issuance
   on evidence of collusion, credential misuse or learning harm. Publish
   failure cases and revise the policy version before expanding.

## Open research

**Research hypothesis:** rewards tied to measured improvements in collective epistemic state may outperform rewards for content volume. Possible signals are resolved information gain, useful uncertainty reduction, independent replication, high-value contradiction resolution, context refinement, downstream reuse, and retroactive impact. Shannon information is not automatically social value [SHANNON-1948].

Candidate mechanisms include scoped research pools, bounties, hypothesis markets, proper-score validation rewards, and retroactive grants. Attribution must account for teams, prior work, source dependence, and maintenance. Usage royalties risk incumbency and citation feedback loops.

All mechanisms require counterfactual baselines, caps, delayed resolution, appeals, audit logs, and simulations of gaming. Open questions: who defines value; how long attribution persists; how to reward public goods without enclosure; how to handle unresolvable claims; and how to prevent wealth from becoming epistemic authority.

See [Economics](ECONOMICS.md), [Tokenomics](TOKENOMICS.md), and [Security](SECURITY.md).
