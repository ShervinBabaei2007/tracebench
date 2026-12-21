# Security Policy

## Supported versions

| Version | Supported |
|---------|-----------|
| 0.1.x   | Yes       |

## Reporting a vulnerability

Please report security vulnerabilities through GitHub's private vulnerability
reporting (security advisory) on the TraceBench repository. If you cannot use
GitHub, email shervinb22@gmail.com directly. Do not open a public issue for
security problems.

What to expect:

- Acknowledgment within 72 hours of the report.
- A fix timeline based on severity: critical within 7 days, high within 14
  days, medium within 30 days, low in the next release.
- Credit in the CHANGELOG unless you prefer to stay anonymous.

## Scope notes

TraceBench runs untrusted, AI-generated code by design. Two things are
documented limitations, not vulnerabilities:

- Level 1 process isolation is a convenience boundary, not a security
  boundary (see `docs/methodology.md`). Containment claims only apply at
  Level 2 (containers), where limits are enforced.
- Hidden tests and reference fixes live in the repository for verification;
  evaluated tools never receive them.

We do want reports of: actual sandbox escapes, secret or personal-data leaks
into reports/logs/fixtures, redaction bypasses, destructive filesystem
behavior from the harness itself, or anything that invalidates published
numbers.