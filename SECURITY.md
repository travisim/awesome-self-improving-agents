# Security Policy

## Supported versions

| Version | Supported |
| :--- | :--- |
| `0.2.x` (in tree) | Yes |
| `0.1.x` | Best effort |

## Reporting a vulnerability

**Do not open a public issue for a security vulnerability.**

Use GitHub's private vulnerability reporting:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability**.
3. Include the affected version/commit, a minimal reproduction, and the impact
   you believe it has.

If private reporting is unavailable, open a public issue that asks for a private
channel and contains **no vulnerability details**, reproduction steps, or
secrets.

## Scope

In scope:

- the `memoryaudit` CLI and package,
- the bundled adapters and their credential handling,
- dataset validation and the benchmark harness,
- reports/badges that could execute or expose unintended content,
- VSCE verifier commands, which are executed from the dataset. Only run trusted
  VSCE datasets; a custom `MEMORYAUDIT_DATASETS` directory can contain arbitrary
  commands.

Out of scope:

- vulnerabilities in third-party memory services (Mem0, Zep, Letta),
- vulnerabilities in the model or command agent you choose to audit,
- issues that require credentials or data you are not authorized to test.

## What to expect

- We aim to acknowledge a report within 7 days.
- We will confirm impact, prepare a fix, and coordinate disclosure where needed.
- Please give us a reasonable window before publishing details.
- Do not include real secrets in a report; redact them.

## Safe testing

The audit is local and vendor-neutral. Run it against systems you own or are
authorized to test. Command agents execute arbitrary local commands by design;
review any wrapper before running it.
