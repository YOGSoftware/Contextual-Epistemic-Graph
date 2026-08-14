# Reputation

Identity (continuity), credential (issuer assertion), expertise (domain competence), reputation (historical assessment), reliability (observed predictive quality), authority (delegated power), and economic stake are distinct.

**CEG design proposal:** user `u` may have a versioned vector `R_u=(R_physics,R_biology,…)`, with uncertainty and evidence counts per dimension. It is not transferable, globally scalar, or purchasable. Inputs may include calibrated forecasts, resolved review outcomes, justified abstentions, correction behavior, and detected source dependence. Credentials influence assignment eligibility but never substitute for performance.

Updates must be reproducible from append-only events, robust to small samples, and explicit about decay. Decay is an open design choice: it can reflect domain drift but can also erase durable expertise. Every displayed score includes method version, confidence interval, observation window, and appeal status.

Threats include Sybils, collusion, reciprocal rating, easy-task farming, selective participation, identity transfer, and feedback loops. Token wealth cannot directly raise epistemic reputation. Benchmarks simulate sparse histories, domain transfer, coordinated groups, and high-credential/poor-calibration cases.

See [Validation](VALIDATION.md), [Economics](ECONOMICS.md), and [Security](SECURITY.md).
