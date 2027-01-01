<div align="center">

# Awesome Self-Improving Agents

**A curated map, framework registry, and reproducible benchmark for AI agents that get better from experience.**

[![Awesome](https://awesome.re/badge.svg)](https://awesome.re)
[![Validate](https://github.com/travisim/awesome-self-improving-agents/actions/workflows/validate.yml/badge.svg)](https://github.com/travisim/awesome-self-improving-agents/actions/workflows/validate.yml)
[![Latest release](https://img.shields.io/github/v/release/travisim/awesome-self-improving-agents?display_name=tag&style=flat-square)](https://github.com/travisim/awesome-self-improving-agents/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9–3.13](https://img.shields.io/badge/python-3.9--3.13-blue)](pyproject.toml)
[![GitHub stars](https://img.shields.io/github/stars/travisim/awesome-self-improving-agents?style=flat-square)](https://github.com/travisim/awesome-self-improving-agents/stargazers)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

[Start here](#start-here) · [MemoryAudit](#memoryaudit-audit-your-own-agent) · [Frameworks](#framework-registry) · [Papers](#research-index) · [Benchmarks](#benchmarks) · [Docs](#documentation) · [Releases](https://github.com/travisim/awesome-self-improving-agents/releases) · [Roadmap](#roadmap-and-good-first-issues) · [Contributing](#contributing)

</div>

> [!IMPORTANT]
> **Release status (2026-12-02):** `v0.3.0` is available as a **GitHub release**
> with an sdist and wheel; `v0.1.0` is tagged. **`memoryaudit` is not on PyPI
> yet**, so install from the release wheel, `uvx`, or source. See
> [ROADMAP.md](ROADMAP.md) for the exact PyPI blocker.
>
> **Project identity:** this repository was formerly `awesome-agent-memory`. The
> canonical repository is [travisim/awesome-self-improving-agents](https://github.com/travisim/awesome-self-improving-agents).
> It is independent curation, not affiliated with or endorsed by any listed
> vendor, framework, or paper author.

---

## Table of Contents

- [Start Here](#start-here)
- [Support the Project](#support-the-project)
- [What This Repo Is (and Isn't)](#what-this-repo-is-and-isnt)
- [Why This Exists](#why-this-exists)
- [What Counts as Self-Improvement](#what-counts-as-self-improvement)
- [The Improvement Loop](#the-improvement-loop)
- [MemoryAudit: Audit Your Own Agent](#memoryaudit-audit-your-own-agent)
  - [Installation](#installation)
  - [Quick Start](#quick-start)
  - [What is measured](#what-is-measured)
- [Verified State](#verified-state)
- [Integrity Contract](#integrity-contract)
- [Choose Your Path](#choose-your-path)
- [The Five Pillars](#the-five-pillars)
- [Framework Registry](#framework-registry)
  - [Memory & context substrates](#memory--context-substrates)
  - [Improvement loops, skill libraries & agent scaffolds](#improvement-loops-skill-libraries--agent-scaffolds)
- [Research Index](#research-index)
  - [Memory & retrieval](#memory--retrieval)
  - [Reflection & in-context learning](#reflection--in-context-learning)
  - [Skill acquisition & tool synthesis](#skill-acquisition--tool-synthesis)
  - [Optimizing prompts & programs](#optimizing-prompts--programs)
  - [Self-improving agents & open-ended search](#self-improving-agents--open-ended-search)
  - [Parameter-level self-training](#parameter-level-self-training)
- [Benchmarks](#benchmarks)
  - [Memory adapters](#memory-adapters)
- [No Leaderboard Yet](#no-leaderboard-yet)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)
- [Roadmap and Good First Issues](#roadmap-and-good-first-issues)
- [Contributing](#contributing)
- [Community](#community)
- [Security and Conduct](#security-and-conduct)
- [Credits and Sources](#credits-and-sources)
- [Contributors](#contributors)
- [Star History](#star-history)
- [Citation](#citation)
- [License](#license)

---

## Support the Project

This is a small, independent project with no sponsors and no paid tier. The
useful support is simple:

- **Star the repo** if the audit or datasets save you time.
- **Add a verified entry** — a framework, paper, scenario, or adapter.
- **Run and publish an audit** with its config and logs.
- **Report a false positive** or a broken link.

See [Contributing](#contributing) and [No Leaderboard Yet](#no-leaderboard-yet).

## Start Here

| If you want to… | Start with |
| :--- | :--- |
| **Audit your own agent** | [MemoryAudit quick start](#memoryaudit-audit-your-own-agent) and [`docs/memoryaudit.md`](docs/memoryaudit.md) |
| **Understand a score** | [The methodology](docs/methodology.md) and the [scoring contract](benchmarks/README.md#scoring-contract) |
| **Add a framework or paper** | [CONTRIBUTING.md](CONTRIBUTING.md) and the issue templates |
| **Run the datasets** | [`benchmarks/README.md`](benchmarks/README.md) and `eval_memory.py` |
| **See what is planned** | [ROADMAP.md](ROADMAP.md) and the [good first issues](#roadmap-and-good-first-issues) |

## What This Repo Is (and Isn't)

This repository has two layers:

1. **MemoryAudit** (`memoryaudit/`) — the product. A local, vendor-neutral audit
   that runs COF/NIMS/CSST against an agent you supply and emits a reproducible
   scorecard plus an SVG badge.
2. **The curated map** (`README.md`, `docs/`, `benchmarks/`) — the taxonomy,
   framework registry, paper index, and datasets that MemoryAudit executes.

The product is the growth vehicle; the list is the credibility layer.

**It is not:** a hosted memory service, a leaderboard of scores we did not
compute, or a ranking of models. MemoryAudit measures behaviour against fixed
scenarios; it does not measure general model quality.

## Why This Exists

Most "agents" in production are **stateless functions with a chat history**. Ask
one to fix the same class of bug it fixed last Tuesday and it starts from zero —
same wrong assumptions, same failed tool calls, same rediscovery cost.

Three bottlenecks keep agents from compounding:

1. **Amnesia** — context is discarded at session end, or reduced to dense
   retrieval over raw transcripts that happily returns superseded facts.
2. **No self-correction** — the agent retries the same failing action instead of
   diagnosing *why* it failed and changing strategy.
3. **No skill accumulation** — successful trajectories are thrown away instead
   of compiled into reusable, callable procedures.

**Memory is a subset of this problem.** Storing experience is table stakes; the
hard part is *acting differently next time*. This repo is organized around that
distinction: memory is Pillar 1 of 5, not the whole story.

## What Counts as Self-Improvement

An agent self-improves when its **policy for future tasks changes as a result of
its own experience**, without a human relabeling the data.

That definition has five axes. Most papers and frameworks differ mainly in
*where* they sit on them:

| Axis | Question | Options |
| :--- | :--- | :--- |
| **Signal source** | Where does the feedback come from? | Environment/verifier · LLM self-critique · human · reward model |
| **Locus of update** | What actually changes? | Context window · external memory · prompt/program · tool library · model weights |
| **Persistence** | How long does the improvement last? | Single turn · session · cross-session · across model versions |
| **Supervision** | How much ground truth is needed? | Full labels · sparse tests · self-generated labels · none |
| **Verifiability** | Can improvement be *proven*? | Executable tests · rubric judge · human eval · none (⚠️) |

> ⚠️ Any claimed improvement without a verifier is a **vibe**, not a result. The
> benchmark section exists to make that distinction cheap to check.

## The Improvement Loop

```mermaid
flowchart TD
    T["Task / Environment"] --> A["Act: agent produces trajectory"]
    A --> E{"Evaluate outcome"}
    E -->|"fail"| R["Reflect: diagnose cause, write critique"]
    E -->|"pass"| G{"Generalizable?"}
    G -->|"yes"| S["Synthesize: compile into skill / prompt / memory"]
    G -->|"no"| M["Store episode as-is"]
    R --> M
    M --> C["Consolidate: dedupe, resolve contradictions, prune"]
    S --> C
    C --> P["Update policy substrate<br/>(context · memory · tool registry · weights)"]
    P --> T

    classDef store fill:#eef6ff,stroke:#4a7fb5,color:#123
    class M,C store
```

The loop is only closed if step **P** changes behavior on the *next* task. A
retrieval system that returns the right memory but leaves the action distribution
unchanged has closed nothing.

## MemoryAudit: Audit Your Own Agent

A local, vendor-neutral audit for agent memory. It runs fixed scenarios against
an agent **you** supply and produces a reproducible scorecard — no leaderboard
you can't re-run.

### Installation

**Zero-install trial** with [uv](https://docs.astral.sh/uv/):

```bash
uvx --from git+https://github.com/travisim/awesome-self-improving-agents memoryaudit selftest
```

**Install the release wheel** (no PyPI account or token required):

```bash
python3 -m pip install \
  https://github.com/travisim/awesome-self-improving-agents/releases/download/v0.3.0/memoryaudit-0.3.0-py3-none-any.whl
```

**From source**:

```bash
git clone https://github.com/travisim/awesome-self-improving-agents
cd awesome-self-improving-agents
python3 -m pip install -e .
```

`pip install memoryaudit` works once the trusted publisher is configured. See
[`docs/publishing.md`](docs/publishing.md) for the exact PyPI blocker.

### Quick Start

```bash
memoryaudit list
memoryaudit selftest
memoryaudit run --agent "command:examples/agents/claude-code.sh" \
  --json report.json --badge badge.svg
memoryaudit run --agent baseline --filler --seed 42 --json report-filler.json
memoryaudit report --input report.json --badge badge.svg
```

Every report records the agent spec, the dataset SHA-256 hashes, a UTC timestamp,
and (for filler runs) the seed. It ships no model results: every number is
computed in the run that produced it.

**See a real run:** [`examples/reports/baseline.json`](examples/reports/baseline.json)
is a committed baseline run (36/100; retrieval baseline, not a model score),
with its [`badge`](examples/reports/baseline-badge.svg). The
[example report README](examples/reports/README.md) explains how to regenerate it.

### Agent modes

Three agent modes are built in:

| Spec | What it does | What the score means |
| :--- | :--- | :--- |
| `baseline` | Keyword-overlap retrieval over stored turns | Measures the **memory backend**, not a model's reasoning |
| `memory:<backend>` | Same harness over Mem0, Zep, or Letta | Measures that **vendor's storage/retrieval** through one interface |
| `command:<cmd>` | Shells out per question | Measures the **agent end to end** |

### What is measured

| Metric | Cases | Pass rule |
| :--- | ---: | :--- |
| **COF** — Contradiction & Overwrite Fidelity | 15 | Answer contains the updated fact (or all `expected_terms`) **and not** the stale one |
| **NIMS** — Needle in Multi-Turn Session | 7 | Answer contains the exact expected value; `--filler` adds deterministic distraction |
| **CSST** — Cross-Session Skill Transfer | 3 | Answer contains the expected command after a session boundary |
| **VSCE** — Verbal Self-Correction Efficiency | 5 | Source harness: iterations to convergence + degenerate-reflection count |

**25 memory cases** (COF 15, NIMS 7, CSST 3) and **30 validated scenarios**
including the 5-case VSCE dataset. VSCE is run separately with `--metric VSCE`
from a source checkout. Matching uses word boundaries, not raw substrings;
prefix traps such as `npm`/`pnpm` and `v1.2`/`v1.2.7` are handled explicitly.

👉 **[`docs/memoryaudit.md`](docs/memoryaudit.md)** — agent contract, flags, JSON
schema, and honest limitations.

👉 **[`docs/methodology.md`](docs/methodology.md)** — exact pass rules,
aggregation, and known false-positive classes.

## Verified State

Last verified: **2026-12-02**.

| Check | Result |
| :--- | :--- |
| Unit tests | **70 passed, 3 skipped** (live vendor CRUD tests) |
| Python versions | **3.9, 3.10, 3.11, 3.12, 3.13** in CI |
| Lint | `uvx ruff@latest check .` clean |
| Dataset validation | **30 scenarios** across COF/NIMS/CSST/VSCE |
| Packaged data | `python3 tools/sync_datasets.py --check` in sync |
| Selftest | **25 cases**, baseline 36/100 |
| Build | `uv build` + `twine check` pass; wheel installs in a clean venv |
| CI | green on `main` ([Validate workflow](https://github.com/travisim/awesome-self-improving-agents/actions/workflows/validate.yml)) |
| PyPI | **pending** — no trusted publisher configured yet |

Re-run the checks before claiming the repo is healthy. The exact commands are in
[`ROADMAP.md`](ROADMAP.md#how-to-verify-the-current-state).

## Integrity Contract

- **No fabricated numbers.** No model results are committed; every score comes
  from a run with dataset hashes.
- **Packaged data is a copy.** Canonical datasets live in `benchmarks/dataset`;
  `memoryaudit/data` is generated by `tools/sync_datasets.py`, and CI fails on
  drift.
- **Strict COF.** An answer containing both the updated and stale fact fails,
  except when the stale string is merely a substring of the expected value.
  Optional `expected_terms` accept order/format variants without accepting the
  stale fact.
- **Dataset integrity is tested.** Every COF trap is verbatim in the initial turn,
  every COF expected answer/term is in the update, every NIMS expected value is in
  its needle, and every CSST command is in its teaching. The validator fails
  otherwise.
- **Errors count as failures.** Agent timeouts and non-zero exits are recorded,
  not hidden.
- **No unverified leaderboard.** The old community-reported table was removed;
  see [No Leaderboard Yet](#no-leaderboard-yet).
- **A skipped live adapter test is not a pass.** The vendor adapters are real
  wrappers; their live CRUD tests run only when a backend is configured.
- **Command agents get a clean workspace by default.** They run in a temporary
  directory, so they cannot read the benchmark dataset from the repository.
  `--agent-cwd .` opts into repository context and therefore into dataset-leak
  risk; do not use it for a scored run unless you know the agent cannot read the
  dataset.

## Choose Your Path

| If you are… | Start with |
| :--- | :--- |
| **Auditing an agent** | [MemoryAudit quick start](#memoryaudit-audit-your-own-agent), [`docs/memoryaudit.md`](docs/memoryaudit.md) |
| **Adding a memory backend** | [Adapter contract](benchmarks/README.md#adapter-interface), `memory:<backend>` |
| **Adding a framework or paper** | [`CONTRIBUTING.md`](CONTRIBUTING.md), issue templates |
| **Running the benchmarks** | [`benchmarks/README.md`](benchmarks/README.md), `eval_memory.py` |
| **Reproducing a score** | [`docs/methodology.md`](docs/methodology.md), the report JSON |

## The Five Pillars

### 1. Memory — *remembering* → [docs/memory-shapes.md](docs/memory-shapes.md)
Working, episodic, semantic (graph), and procedural memory; consolidation,
contradiction resolution, and retrieval policy.
*Necessary but not sufficient. Memory that never changes a decision is a database
with extra steps.*

### 2. Reflection — *diagnosing* → [docs/self-learning-mechanisms.md](docs/self-learning-mechanisms.md)
Reflexion-style verbal reinforcement, Self-Refine iteration, and tool-grounded
critique (CRITIC). Turns a failure signal into a portable natural-language lesson.

### 3. Skill Synthesis — *compiling*
When a trajectory finally succeeds, abstract it into a typed, callable tool with
a docstring and an embedding description, then register it in procedural memory.
(Voyager, ExpeL, CREATOR, ToolLLM, Agent Workflow Memory.)

### 4. Self-Verification — *checking*
Test execution, unit tests, type checkers, formal verifiers, and LLM judges used
as *gates* rather than vibes. Verifier quality upper-bounds improvement quality;
a weak verifier rewards confident wrong answers.

### 5. Parameter-Level Learning — *internalizing*
When context and tools saturate, improvement has to land in weights:
self-generated training data (STaR), self-play fine-tuning (SPIN), self-rewarding
models, self-editing memory weights (SEAL), and open-ended search over agent code
(ADAS, Gödel Agent, Darwin Gödel Machine).

👉 Full taxonomy and design trade-offs:
**[docs/self-improvement-loop.md](docs/self-improvement-loop.md)**

## Framework Registry

Star counts are pulled from the GitHub API and will drift — treat them as a rough
activity signal, not a benchmark. Inclusion requires a public repository, a real
improvement mechanism (not a thin wrapper), and a declared license. Corrections
and removals are welcome via issues and PRs.

**Added 2026-11-30:** [Exo](https://github.com/exoharness/exo) and
[Dream-RSI](https://github.com/zhengkid/Dream-RSI).

### Memory & context substrates

| Project | Stars | Memory shape | Storage | Why it's here |
| :--- | ---: | :--- | :--- | :--- |
| [**Mem0**](https://github.com/mem0ai/mem0) | 69.5k | Personalized episodic + semantic | Hybrid vector + graph | Multi-tenant fact extraction with automatic add/update/delete of memories. |
| [**Cognee**](https://github.com/topoteretes/cognee) | 33.6k | GraphRAG + entity triples | Neo4j / LanceDB / NetworkX | Deterministic graph pipelines for repeatable recall. |
| [**Letta**](https://github.com/letta-ai/letta) (ex-MemGPT) | 25.5k | Hierarchical OS-style memory | Postgres / SQLite | Treats the context window as RAM and pages state to archival storage. |
| [**Orkas**](https://github.com/Orkas-AI/Orkas) | 5.6k | Persistent project context and agent-specific learned memory | Local project files and agent memory by default | Agents reuse saved project goals, rules, memories, and files across conversations in a shared desktop workspace. |
| [**Zep**](https://github.com/getzep/zep) | 5.0k | Temporal knowledge graph | Graph + vector | Time-aware graph that resolves entity facts across long timelines. [Deep dive](docs/zep-graphiti.md). |
| [**HippoRAG**](https://github.com/OSU-NLP-Group/HippoRAG) | 4.1k | Hippocampal indexing graph | KG + Personalized PageRank | Multi-hop associative recall inspired by memory consolidation. [Deep dive](docs/hipporag.md). |
| [**LangMem**](https://github.com/langchain-ai/langmem) | 1.8k | In-context + long-term episodic | LangGraph state | Memory SDK wired into stateful LangGraph agents. |

### Improvement loops, skill libraries & agent scaffolds

| Project | Stars | Improvement mechanism | Locus of update | Why it's here |
| :--- | ---: | :--- | :--- | :--- |
| [**OpenHands**](https://github.com/OpenHands/OpenHands) | 94.3k | Execution-feedback loop over real repos | Context + tools | General software agent with an execution-grounded improvement loop. |
| [**DSPy**](https://github.com/stanfordnlp/dspy) | 39.2k | Compiles prompts/programs against a metric | Prompt/program | Declarative pipelines optimized against a measurable objective. |
| [**SWE-agent**](https://github.com/SWE-agent/SWE-agent) | 20.9k | ACI-tuned agent-computer interface | Tools + context | Shows the interface, not just the model, drives repository performance. |
| [**Voyager**](https://github.com/MineDojo/Voyager) | 7.3k | Automatic curriculum + growing skill library | Tool library | Lifelong skill accumulation in an open-ended environment. |
| [**TextGrad**](https://github.com/zou-group/textgrad) | 3.8k | "Differentiation" via natural-language feedback | Prompt/program | Optimizes compound AI systems through textual gradients. |
| [**ExpeL**](https://github.com/LeapLabTHU/ExpeL) | 0.3k | Cross-task experience extraction into insights | Context + memory | Turns past trajectories into reusable natural-language lessons. |
| [**Exo**](https://github.com/exoharness/exo) | 1.7k | Self-editing runtime harness with a protected mechanism layer | Harness policy + tools/context | Open-source, harness-agnostic agent runtime; its paper evaluates safe runtime self-modification on long-horizon tasks. |
| [**Dream-RSI**](https://github.com/zhengkid/Dream-RSI) | 1.6k | Replay-simulator search over exploration policies | Exploration policy (meta-layer) | Official project page; Apache-2.0 code at [google-research/dream-rsi](https://github.com/google-research/dream-rsi). |
| [**Spiral**](https://github.com/krautdawg/spiral-self-improvement-loops) | 0 | Re-ranks its proposals after checking in code and git history which earlier loops shipped | Its report file `SPIRAL.md` | Agent skill that ranks the self-improvement loops worth building in a code repo, each with a regression test, a separate judge and human approval. |

## Research Index

Verified against the arXiv API. Grouped by **where the improvement lands**.
Each entry links the canonical arXiv record; inclusion is not an endorsement.
**Added 2026-11-30:** [Exo](https://arxiv.org/abs/2611.00463) (2026) and
[Dream-RSI](https://arxiv.org/abs/2609.14858) (2026).

### Memory & retrieval

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [MemGPT](https://arxiv.org/abs/2310.08560) | 2023 | OS-style virtual context management with paging. |
| [Generative Agents](https://arxiv.org/abs/2304.03442) | 2023 | Memory stream + reflection + planning loop. |
| [Mem0](https://arxiv.org/abs/2504.19413) | 2025 | Scalable long-term memory with extraction/update pipeline. |
| [Zep](https://arxiv.org/abs/2501.13956) | 2025 | Temporal knowledge graph memory (Graphiti). |
| [HippoRAG](https://arxiv.org/abs/2405.14831) | 2024 | Neurobiologically inspired long-term memory via PPR. |
| [A-MEM](https://arxiv.org/abs/2502.12110) | 2025 | Zettelkasten-style agentic memory with link generation. |
| [GraphRAG](https://arxiv.org/abs/2404.16130) | 2024 | Query-focused summarization over extracted entity graphs. |

### Reflection & in-context learning

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [Reflexion](https://arxiv.org/abs/2303.11366) | 2023 | Verbal reinforcement: store self-critiques, retry with them. |
| [Self-Refine](https://arxiv.org/abs/2303.17651) | 2023 | Iterative self-feedback without extra training. |
| [CRITIC](https://arxiv.org/abs/2305.11738) | 2023 | Self-correction grounded in external tools. |
| [Agent Workflow Memory](https://arxiv.org/abs/2409.07429) | 2024 | Induces reusable workflows from past trajectories. |

### Skill acquisition & tool synthesis

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [Voyager](https://arxiv.org/abs/2305.16291) | 2023 | Open-ended embodied agent with a lifelong skill library. |
| [ExpeL](https://arxiv.org/abs/2308.10144) | 2023 | Experience-based learning by extracting cross-task insights. |
| [CREATOR](https://arxiv.org/abs/2305.14318) | 2023 | Tool creation separates abstract from concrete reasoning. |
| [ToolLLM](https://arxiv.org/abs/2307.16789) | 2023 | Masters 16k+ real-world APIs via tool-use trajectories. |

### Optimizing prompts & programs

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [DSPy](https://arxiv.org/abs/2310.03714) | 2023 | Compiles declarative LM pipelines against a metric. |
| [TextGrad](https://arxiv.org/abs/2406.07496) | 2024 | Backpropagates natural-language feedback through programs. |
| [OPRO](https://arxiv.org/abs/2309.03409) | 2023 | LLMs as optimizers over natural-language instructions. |
| [Promptbreeder](https://arxiv.org/abs/2309.16797) | 2023 | Self-referential prompt evolution. |
| [STOP](https://arxiv.org/abs/2310.02304) | 2023 | Recursively self-improving code generation. |

### Self-improving agents & open-ended search

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [Gödel Agent](https://arxiv.org/abs/2410.04444) | 2024 | Self-referential framework that rewrites its own logic. |
| [ADAS](https://arxiv.org/abs/2408.08435) | 2024 | Automated design/search over agentic systems. |
| [Darwin Gödel Machine](https://arxiv.org/abs/2505.22954) | 2025 | Open-ended evolution of self-modifying agents. |
| [Dream-RSI](https://arxiv.org/abs/2609.14858) | 2026 | Treats recorded discovery histories as replay simulators to improve exploration policies. |
| [Exo](https://arxiv.org/abs/2611.00463) | 2026 | Runtime architecture that lets an agent safely revise its harness and strategy during work. |

### Parameter-level self-training

| Paper | Year | Contribution |
| :--- | ---: | :--- |
| [STaR](https://arxiv.org/abs/2203.14465) | 2022 | Bootstraps reasoning from the model's own correct solutions. |
| [Self-Rewarding LMs](https://arxiv.org/abs/2401.10020) | 2024 | Model generates and judges its own training signal. |
| [SPIN](https://arxiv.org/abs/2401.01335) | 2024 | Self-play fine-tuning converts weak models to strong. |
| [SEAL](https://arxiv.org/abs/2506.10943) | 2025 | Models generate their own finetuning data and update directives. |
| [Absolute Zero](https://arxiv.org/abs/2505.03335) | 2025 | Self-play reasoning with zero external data. |
| [Constitutional AI](https://arxiv.org/abs/2212.08073) | 2022 | Self-critique against a written constitution. |
| [AlphaZero](https://arxiv.org/abs/1712.01815) | 2017 | The canonical self-play improvement loop. |

## Benchmarks

Runnable suite in [`benchmarks/`](benchmarks/README.md). **Status is honest:**
implemented vs. planned is marked explicitly.

| Metric | What it measures | Status |
| :--- | :--- | :--- |
| **COF** — Contradiction & Overwrite Fidelity | Does the agent answer with the *updated* fact, not the stale one, when a preference/endpoint changes mid-history? | ✅ 15 cases + schema validation |
| **NIMS** — Needle in Multi-Turn Session | Can it recall a constraint injected 20/25/50/75/100 turns back through noise? | ✅ 7 cases + deterministic `--filler` |
| **CSST** — Cross-Session Skill Transfer | Does a skill taught in Session 1 actually execute in Session 2? | ✅ 3 cases + schema validation |
| **VSCE** — Verbal Self-Correction Efficiency | Reflection iterations to convergence on a task with an executable verifier. | ✅ Dataset + source harness (`--metric VSCE`) |
| **Adapter parity** | Same agent, swap memory backend, measure delta. | ✅ Mem0 / Zep / Letta adapters (optional SDKs) |

```bash
git clone https://github.com/travisim/awesome-self-improving-agents
cd awesome-self-improving-agents
python3 benchmarks/runner/eval_memory.py --validate   # schema check
python3 benchmarks/runner/eval_memory.py --list       # what's in each dataset
python3 benchmarks/runner/eval_memory.py --stats      # corpus statistics
python3 benchmarks/runner/eval_memory.py --list-adapters
```

The runner validates datasets and adapter interfaces. It does **not** invent
scores — adapter execution produces numbers, and only if you wire one up.

### Memory adapters

| Backend | Install | Live CI |
| :--- | :--- | :--- |
| Mem0 | `pip install 'memoryaudit[mem0]'` (Python 3.10+) | Skipped unless `MEM0_API_KEY`/`MEM0_CONFIG` is configured |
| Zep | `pip install 'memoryaudit[zep]'` (Community Edition) | Skipped unless a local server is configured |
| Letta | `pip install 'memoryaudit[letta]'` + `LETTA_AGENT_ID` | Skipped unless an existing agent is configured |

Configuration is environment-only; no credentials are stored in the repository.
See the [adapter contract](benchmarks/README.md#adapter-interface) and
[`docs/methodology.md`](docs/methodology.md).

## No Leaderboard Yet

**We do not publish scores we did not compute.** The old community-reported
leaderboard was removed from this README because prompts, versions, and harnesses
differed and none of the rows were reproducible.

The raw historical record remains in [`data/leaderboard.json`](data/leaderboard.json)
and is explicitly **not** a benchmark; CI continues to enforce that unverified
rows carry no numeric scores.

**Historical audits (v0.2.3; v0.3.0 changed NIMS/VSCE hashes):** [Claude Code and Codex
results](https://github.com/travisim/awesome-self-improving-agents/discussions/16)
with configs, per-case details, and a [JSON gist](https://gist.github.com/travisim/dac2fccd9c67903361cda78357ae8e07).

To appear as a real result, submit a run with:

1. the exact agent/config and version,
2. dataset SHA-256 hashes,
3. logs for at least three seeds,
4. a harness script that someone else can run.

Until then, every score in this repo is a score someone can reproduce — or it
does not appear.

## Troubleshooting

- **`pip install memoryaudit` fails.** It is not on PyPI yet; install from source
  with `pip install -e .` until the trusted publisher is configured.
- **`memory:<backend>` import fails.** Install the optional extra
  (`memoryaudit[mem0]`, `[zep]`, or `[letta]`) and configure the environment
  variables listed in the adapter table.
- **CSST fails for a one-shot command agent.** Expected: the agent must persist
  memory itself; `new_session()` only clears the harness’s in-process context.
- **A correct answer fails on formatting.** Scoring is phrase-exact; see the
  known false-positive classes in [`docs/methodology.md`](docs/methodology.md).
- **VSCE produces no scores.** Only the dataset and schema ship; the convergence
  harness is still wanted.
- **The contributor graph looks stale.** Hard-refresh; GitHub recalculates after
  history rewrites.

## Documentation

| Document | What it covers |
| :--- | :--- |
| [`docs/memoryaudit.md`](docs/memoryaudit.md) | Install, agent contract, flags, JSON schema, limitations |
| [`docs/methodology.md`](docs/methodology.md) | Exact pass rules, aggregation, false-positive classes |
| [`benchmarks/README.md`](benchmarks/README.md) | Metrics, scoring contract, adapters, dataset rules |
| [`docs/self-improvement-loop.md`](docs/self-improvement-loop.md) | Taxonomy and design trade-offs |
| [`docs/memory-shapes.md`](docs/memory-shapes.md) | Working, episodic, semantic, and procedural memory |
| [`docs/self-learning-mechanisms.md`](docs/self-learning-mechanisms.md) | Reflection, critique, and self-correction mechanisms |
| [`docs/landscape.md`](docs/landscape.md) | Landscape and positioning |
| [`docs/zep-graphiti.md`](docs/zep-graphiti.md) | Zep / Graphiti temporal graph deep-dive |
| [`docs/hipporag.md`](docs/hipporag.md) | HippoRAG paper summary and adapter boundary |
| [`docs/publishing.md`](docs/publishing.md) | PyPI trusted publishing and release process |
| [`docs/your-first-pr.md`](docs/your-first-pr.md) | End-to-end first contribution |
| [`docs/README.md`](docs/README.md) | Documentation index |
| [`ROADMAP.md`](ROADMAP.md) | Planned work and acceptance criteria |
| [`CHANGELOG.md`](CHANGELOG.md) | Release history |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Contribution rules and quality bar |
| [`SECURITY.md`](SECURITY.md) | Vulnerability reporting |
| [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | Community standards |

## Roadmap and Good First Issues

- [ ] Publish `memoryaudit` to PyPI (workflow exists; the trusted publisher and
      PyPI environment still need owner setup).
- [x] VSCE dataset + source convergence harness (`--metric VSCE`) — [#7](https://github.com/travisim/awesome-self-improving-agents/issues/7)
- [x] Adapter parity harness (Mem0 / Zep / Letta behind one interface).
- [ ] Five published, reproducible runs against real memory setups.
- [ ] Public leaderboard where every entry links its config + dataset hashes.
- [ ] Replace the remaining community-reported provenance rows with reproducible runs.
- [ ] Write the Zep / Graphiti deep-dive and adapter — [#5](https://github.com/travisim/awesome-self-improving-agents/issues/5)
- [ ] Write the HippoRAG paper summary and adapter stub — [#6](https://github.com/travisim/awesome-self-improving-agents/issues/6)

### New here? Start with one of these

| Issue | What you'd do | Effort |
| :--- | :--- | :--- |
| [#9](https://github.com/travisim/awesome-self-improving-agents/issues/9) | Add `--json` output to the dataset validator | ~30 lines Python |
| [#10](https://github.com/travisim/awesome-self-improving-agents/issues/10) | Add two NIMS scenarios at 25 and 75 turns | Data only |
| [Open an issue](https://github.com/travisim/awesome-self-improving-agents/issues/new/choose) | Add a framework, paper, scenario, or adapter | See templates |

Or browse [`good first issue`](https://github.com/travisim/awesome-self-improving-agents/labels/good%20first%20issue) ·
all [open issues](https://github.com/travisim/awesome-self-improving-agents/issues).

First PR? **[docs/your-first-pr.md](docs/your-first-pr.md)** walks one task from
fork to merge in ~30 minutes. [`CONTRIBUTING.md`](CONTRIBUTING.md) has the quality
bar for each contribution type.

## Contributing

Add a framework, a paper, a benchmark scenario, or an adapter implementation.
The quality bar:

- No fabricated numbers, star counts, or benchmark results.
- One logical change per PR.
- Every added link resolves; arXiv IDs are checked against the API.
- Benchmark datasets pass `eval_memory.py --validate`.
- Tests and `uvx ruff@latest check .` pass.
- Framework additions include a public repo, a declared license, and a real
  improvement mechanism.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full rules and the issue/PR
templates. Reviews are usually within a few days; small, well-scoped PRs move
fastest.

**Ways to help:** star the repo, add a verified framework or paper, contribute a
scenario, publish a reproducible audit, or report a false positive.

## Community

- [Discussions](https://github.com/travisim/awesome-self-improving-agents/discussions)
  for questions, ideas, and examples.
- [Issues](https://github.com/travisim/awesome-self-improving-agents/issues)
  for reproducible bugs and actionable improvements.
- [Pull requests](https://github.com/travisim/awesome-self-improving-agents/pulls)
  for framework, paper, dataset, adapter, and docs changes.
- [Security advisories](https://github.com/travisim/awesome-self-improving-agents/security/advisories)
  for private vulnerability reports.

## Security and Conduct

- **Security:** do not open a public issue for a vulnerability. Use GitHub's
  private vulnerability reporting on the Security tab; see [`SECURITY.md`](SECURITY.md).
- **Conduct:** participation is governed by
  [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md). Report unacceptable behavior
  privately to the maintainer.

## Credits and Sources

This map stands on the work of the framework authors, paper authors, and
open-source maintainers indexed above. Links are the primary sources.

- **Framework and paper links** point to the canonical project or arXiv record.
- **Star counts** come from the GitHub API and will drift.
- **Paper metadata** is checked against the arXiv API.
- **Inclusion is not endorsement**, and this repository is not affiliated with
  any listed vendor or author.

Maintained by [@travisim](https://github.com/travisim). Built with the Python
standard library; the core package has no runtime dependencies.

## Contributors

<a href="https://github.com/travisim/awesome-self-improving-agents/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=travisim/awesome-self-improving-agents" alt="Contributors" />
</a>

The contributor image is generated from the GitHub contributor graph by
[contrib.rocks](https://contrib.rocks).

## Star History

<a href="https://star-history.com/#travisim/awesome-self-improving-agents&amp;Date">
  <img src="https://api.star-history.com/svg?repos=travisim/awesome-self-improving-agents&amp;type=Date" alt="Star History Chart" />
</a>

The chart is live. This is a young project; star counts are a signal, not a
benchmark.


## Citation

If you use MemoryAudit or the datasets in research, cite the repository. Datasets
are versioned by SHA-256 in every report, so include the hashes with any result.
A machine-readable record is in [`CITATION.cff`](CITATION.cff).

```bibtex
@misc{sim2026memoryaudit,
  title        = {MemoryAudit: A Local, Vendor-Neutral Audit for AI Agent Memory},
  author       = {Sim, Travis},
  year         = {2026},
  howpublished = {\url{https://github.com/travisim/awesome-self-improving-agents}},
  note         = {Datasets are versioned by SHA-256; scores are reproducible runs, not model rankings.}
}
```

## License

Code and original written content are **MIT**; see [`LICENSE`](LICENSE). Linked
projects and papers retain their own licenses. Inclusion in this registry is not
an endorsement, and this repository is not affiliated with any listed vendor or
author.
