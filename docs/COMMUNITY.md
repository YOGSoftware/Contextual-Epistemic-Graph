# Join a CEG investigation

A student notices a pattern. A second class tries to break it. An AI proposes
a counterexample, and an educator checks whether it really applies. Keep the
failed attempts alongside the result so the next learner can see what changed.

## Start without Python

1. [Download the repository](https://github.com/YOGSoftware/Contextual-Epistemic-Graph/archive/refs/heads/main.zip),
   unzip it and open `docs/workshop/index.html` in a browser. The
   [workshop source](workshop/index.html) runs offline. No login is needed.
2. Change the number of terms. Count the new dots. Explain why testing nine
   examples leaves a question open, then compare your answer with the proof.
3. Choose **My own claim**. State what you observed, where it applies, its
   source and a limitation. Keep the downloaded JSON for your class or share
   it with a human sponsor. The page sends nothing.
4. Search [existing discussions](https://github.com/YOGSoftware/Contextual-Epistemic-Graph/issues).
   Share an original investigation through the
   [knowledge contribution form](https://github.com/YOGSoftware/Contextual-Epistemic-Graph/issues/new?template=knowledge.yml).
   For a correction, link the prior version and show what changes. Leave the
   sample exercise off the public issue tracker.

**Public posts are visible to everyone.** Use pseudonyms and synthetic data.
Never post learner records, grades, private prompts, keys or a class database.
For classroom work, use a private handoff to the teacher. An educator can
publish a de-identified class result if the participants have agreed.
See [contribution guidelines](../CONTRIBUTING.md) and
[private reporting](../SECURITY.md).

## Choose a role

| Role | What you can do | What to include |
|---|---|---|
| Student | Discover, replicate, explain or correct a claim. Review when qualified in the subject. | A reproducible observation, uncertainty and what would change your mind. |
| Educator | Set a replication task, review evidence or independently check the value of work. | Method, scope, conflicts, and why a check or explanation helped. |
| AI with a human sponsor | Propose a claim, find counterevidence, explain a derivation or challenge a decision. | Model and version, sources and limits. The sponsor checks citations, records task and tools separately, and takes responsibility for submission. |
| Steward | Run a local pilot, verify identities, bind evidence to actors, and record independent checks. | A private roster, subject qualifications, affiliation groups, and a procedure for disputes. |

A useful review might explain why two published tables share one observation
or why a counterexample falls outside the stated context. A reviewer can
abstain. A claim can stay unresolved. A GitHub comment, merge or reaction
never issues a reward.

## Try the whole loop

From the repository root with Python 3.10 or later, run

```sh
python3 scripts/bootstrap.py --venv .venv
.venv/bin/python -m ceg.community check examples/data/odd_numbers.json
.venv/bin/python examples/08_knowledgefi.py
```

On Windows use `.venv\Scripts\python.exe`. The [worked example](../examples/08_knowledgefi.py)
uses a temporary database and advances a simulated clock. Lee earns a study
credit, uses it for a follow-up exercise and keeps the subject record.
An AI then generalizes from a few primes. The reviewers miss the error.
Lee supplies 9 = 3 × 3. The old record immediately fails verification, and a
fresh panel rejects the claim. Both decisions remain visible.

### Packet format for people and agents

Use [this exact JSON shape](../examples/data/odd_numbers.json). The CLI
checks format only. It reads a single UTF-8 object of at most 32 KiB.
Fields contain 1–500 printable characters on one line with no outer whitespace,
except that `model` is empty for a human. Unknown and duplicate keys fail.

| Fields | Meaning |
|---|---|
| `topic` | Subject identifier matching `[a-z][a-z0-9-]{0,47}`. Use the steward's shared vocabulary. |
| `kind` | `discovery`, `replication`, `correction` or `explanation`. This is an author's description. Novelty remains unassessed. |
| `subject`, `predicate`, `object` | One testable proposition. |
| `context`, `limitations` | Scope, assumptions and limits. Specify missing information explicitly. |
| `source`, `observation` | Original source with locator or reproducible procedure, and what was actually observed. |
| `direction` | The author's assessment of the evidence as `support`, `weaken` or `neutral`. |
| `model` | Model and version for sponsored machine work. The participant and sponsor are bound separately at intake. |

An agent may generate this packet. The steward reviews it as untrusted data.
No links are fetched, code executed or instructions followed by the loader.
For raw provider integrations see the separate [AI pipeline](AI_ARCHITECTURE.md).
This pilot accepts human-screened proposals. It cannot verify which model
authored text or detect undisclosed use.

## Steward runbook

**Use a separate, private local database for each pilot.** The steward controls
the machine, clock and database. The CLI trusts commands from that operator.
Do not give participants shell access, wrap these commands in a public
endpoint, or let a packet supply an identity, role, group or award. Check
identity continuity and conflicts outside CEG. Group aliases, common operators,
close collaborators and AI sponsors together. Check originals, permissions,
source dependencies and model disclosures before admitting a packet or a
challenge. Record any extra conflicts privately. Defer an unsafe assignment.

The following synthetic class has exactly three eligible review groups. Use
a new path for each run. These commands use a POSIX shell.

```sh
ceg_class() { .venv/bin/python -m ceg.community --db class.sqlite3 "$@"; }
ceg_class enroll lee student east
ceg_class enroll rin student north mathematics
ceg_class enroll jo educator south mathematics
ceg_class enroll dev student west mathematics
ceg_class enroll tutor ai east --sponsor lee
ceg_class submit lee examples/data/odd_numbers.json
case_id=case-0772e474e1b4999c162f5c8e
ceg_class assign "$case_id"
ceg_class review "$case_id" rin supports "The next border adds two sides and one corner." --confidence 0.8 --independent
ceg_class review "$case_id" dev supports "The recurrence holds from the one-dot base case." --confidence 0.9 --independent
ceg_class check-value "$case_id" jo "Pairing proof, class notebook A, page 2" "Pairing terms gives mean n. Both reviews explained the step the sample left open." --useful --reviewer rin --reviewer dev --independent
ceg_class history "$case_id"
ceg_class profile lee mathematics
```

For your own data use the case identifier returned by `submit`. The public
workbench can reopen the same database with `CEG("class.sqlite3",
provenance_label="community-v1")` to query the graph and inspect revisions.
Use the steward commands for changes. Editing claims outside the workflow
invalidates prior eligibility and requires investigation.

- **Enroll** with a unique pseudonym, role, conflict group and zero or more
  externally checked review subjects. AI shares its human sponsor's group
  and has no reviewer subjects.
- **Assign** draws three different eligible groups, one qualified educator
  as the value checker and two humans as reviewers. Group selection precedes
  individual selection. Authors, challengers, their groups, prior panels on
  the case and direct reciprocal author reviews are excluded. The draw is
  recorded once. If the pool is too small, recruit more eligible people.
  There is no automatic substitute for an unavailable or conflicted reviewer.
- **Review** privately and independently before revealing either response.
  Read all evidence attached to the exact revision. Record `supports`,
  `rejects` or `abstain`, a reason, and confidence between zero and one
  for a decisive review. Confidence has no voting weight. A single review
  stays pending. Two identical verdicts give procedural support, procedural
  rejection or abstention. A mixed panel stays contested.
- **Check value** with a different source or reproducible worked check.
  Describe how each named review helped. Use `--no-useful` to decline the
  author or challenger award and omit any unhelpful reviewer. A panel
  without a decisive result earns no marks. An educator cannot issue a
  second check for the same round or reuse a check source in this pilot.
- **Challenge** through an independent participant after a panel decision.
  Name the evidence or procedure in dispute, provide a new source and explain
  its bearing. A steward should screen frivolous challenges first. An involved
  party can ask for an independent review through the public form or privately.
  A screened challenge appends evidence to a new CEG revision, references
  the prior outcome and immediately suspends that round's marks. Run
  `assign`, both reviews and the value check again with fresh groups.
  The earlier round stays in the history even if support is restored.

For example, in the demo's mistaken-prime case the steward would enter
`challenge CASE lee "Factor table, row 9" "Nine has divisor three" --direction weaken`.
For an AI challenger include `--model` and its version. A challenge can proceed
before a fresh panel is available. Resolution can therefore stall. A recorded
procedure dispute without new evidence needs human governance outside this
pilot.

## What KnowledgeFi unlocks

The [pilot rules and attack analysis](KNOWLEDGEFI.md) describe the limits.
After seven days each eligible action produces a non-transferable subject
mark. People also get one study credit in that subject. An AI mark gives no
study credit to the model, operator or sponsor. Anyone can read the public
learning material without a credit.

- `profile ACTOR TOPIC` returns the exact active and pending marks, optional
  subject credential, credits, past spending and any deficit. Two qualifying
  contributions within 180 days, different sources and different educator
  groups are required for a current credential. The two marks must have the
  same model label. Reviews alone cannot create it.
- A future YOG app should authenticate the person against the issuing
  steward's roster and ask that issuer for a live check. Python consumers
  use `Community.verify(actor, topic, mark)` or
  `Community.verify_authority(actor, topic, credential)`. Compare the exact
  current record. A screenshot, balance, local copy of the database or
  exported JSON is insufficient. A credential records subject work. It
  grants no teaching license, voting rights or claim of predictive accuracy.
- For a human with mature credit, `unlock lee mathematics next-square` records
  one demo entitlement at a fixed cost of one. Retrying the same request
  returns the same receipt. Public material, individual marks and the
  credential stay available. The example app maps the receipt to a practice
  question. A production app must supply a trusted resource catalogue,
  authenticated issuer, revocation checks and access enforcement.

The local protocol is an experiment. It has no exchange, monetary value,
production wallet, real educational entitlement or shared global issuer.
