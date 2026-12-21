# Reporting a security or privacy problem

Keep vulnerability details and personal information out of issues, pull
requests, public forks and screenshots. This includes exposed credentials,
private learner data, unauthorized credits and ways to bypass review controls.

1. If available, choose **Report a vulnerability** in the repository's
   security area. See [GitHub's private reporting guide](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/report-privately).
2. If the option is unavailable, open an issue asking only for a private
   security contact. Wait for that channel before sending any details.
3. In private, include the affected commit, observed impact, environment and
   the smallest safe reproduction with synthetic data. For an exposure,
   identify the location without copying the sensitive material.

If a credential you control was exposed, revoke or rotate it promptly.
Test only with data and systems you are authorized to use. Stop as soon as a
test exposes someone else's information.

The project targets the current development branch. There is no published
support window for older revisions. Maintainers should reproduce reports in
isolation, coordinate remediation and agree on disclosure timing with the
reporter. The [threat model](docs/SECURITY.md) describes the limits of the
local research environment.

For a scientific disagreement or a correction that contains no sensitive
information, use the [contribution process](CONTRIBUTING.md).
