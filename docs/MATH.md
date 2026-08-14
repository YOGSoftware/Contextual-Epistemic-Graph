# Mathematical Foundations

Let claims be `C`, contexts `X`, evidence sets `E`, and models `M`. Where probabilistic semantics are warranted, an assessment may include `P(C | E, X, M)`. This is a **CEG representation proposal**, not a sufficient form for every legal, mathematical, interpretive, or argument-based claim.

## Established tools

- Bayes’ rule updates probabilities under a specified probabilistic model; dependence must be represented rather than double-counted [KOLLER-FRIEDMAN-2009; DONG-ETAL-2009].
- Shannon entropy `H(Y)=-Σp(y)log p(y)`, mutual information `I(Y;Z)`, and KL divergence `D_KL(P||Q)` measure distributional quantities [SHANNON-1948]. They do not by themselves measure social or epistemic value.
- Strictly proper scoring rules incentivize an agent maximizing expected score to report its belief under assumptions including risk neutrality and correct payment semantics [GNEITING-RAFTERY-2007].
- AGM defines idealized expansion, contraction, and revision for belief sets [AGM-1985]; CEG additionally needs contexts, provenance, non-deductive evidence, and multiple models.
- Dung frameworks define arguments, attacks, and extension semantics [DUNG-1995]. PSL is one existing soft-logic approach, not a CEG commitment [BACH-ETAL-2017].

## Proposed contracts

An epistemic assessment is `(target, context, method, result, inputs, provenance, version)`. Dependency propagation must state its independence and causal assumptions. Calibration uses proper scores and reliability diagrams over resolvable cases; unresolved cases are not silently labeled.

**Research hypotheses:** information gain may help prioritize review, graph centrality may approximate downstream impact, and model ensembles may expose sensitivity. **Heuristics:** any combined novelty or reward score remains experimental and decomposable; never present it as a theorem.

See [Economics](ECONOMICS.md), [Validation](VALIDATION.md), and [Open Problems](OPEN_PROBLEMS.md).
