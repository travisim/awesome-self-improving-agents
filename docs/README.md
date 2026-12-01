# Documentation

Start with the README for the one-paragraph orientation. These documents go
deeper.

| Document | Read it for |
| :--- | :--- |
| [`memoryaudit.md`](memoryaudit.md) | Install, agent contract, CLI flags, JSON schema, limitations |
| [`methodology.md`](methodology.md) | Exact pass rules, aggregation, known false-positive classes |
| [`../benchmarks/README.md`](../benchmarks/README.md) | Metrics, scoring contract, adapter interface, dataset rules |
| [`self-improvement-loop.md`](self-improvement-loop.md) | The five-axis taxonomy and design trade-offs |
| [`memory-shapes.md`](memory-shapes.md) | Working, episodic, semantic, and procedural memory |
| [`self-learning-mechanisms.md`](self-learning-mechanisms.md) | Reflection, critique, and self-correction mechanisms |
| [`landscape.md`](landscape.md) | Landscape and positioning |
| [`zep-graphiti.md`](zep-graphiti.md) | Zep / Graphiti temporal graph deep-dive |
| [`hipporag.md`](hipporag.md) | HippoRAG paper summary and adapter boundary |
| [`publishing.md`](publishing.md) | PyPI trusted publishing and release process |
| [`your-first-pr.md`](your-first-pr.md) | End-to-end first contribution walkthrough |
| [`../ROADMAP.md`](../ROADMAP.md) | Planned work and acceptance criteria |
| [`../CHANGELOG.md`](../CHANGELOG.md) | Release history |
| [`../CONTRIBUTING.md`](../CONTRIBUTING.md) | Contribution rules and quality bar |
| [`../SECURITY.md`](../SECURITY.md) | Vulnerability reporting |
| [`../CODE_OF_CONDUCT.md`](../CODE_OF_CONDUCT.md) | Community standards |

## Reproducibility checklist

1. Use the dataset SHA-256 hashes from the report.
2. Use the same agent spec and version.
3. For filler runs, use the same seed.
4. Publish config and logs if you want the result to be citable.
5. Treat a skipped live adapter test as a skip, not a pass.
