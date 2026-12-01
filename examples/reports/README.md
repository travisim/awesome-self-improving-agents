# Example reports

`baseline.json` and `baseline-badge.svg` are a **real run** of the built-in
keyword-retrieval baseline, committed so you can inspect the report schema and
badge without running anything.

```bash
memoryaudit run --agent baseline --json examples/reports/baseline.json \
  --badge examples/reports/baseline-badge.svg
```

It scored **36/100** on 25 cases. That is a retrieval baseline, not a model
score: a low baseline means the keyword backend failed to surface the right
memory, not that a language model failed. The report records the dataset
SHA-256 hashes and the run timestamp.

To audit a real agent, use:

```bash
memoryaudit run --agent "command:your-agent" --json report.json --badge badge.svg
```
