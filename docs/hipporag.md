# HippoRAG — hippocampal indexing for multi-hop retrieval

## The paper

[HippoRAG](https://arxiv.org/abs/2405.14831) (2024) proposes a retrieval
framework inspired by the hippocampal indexing theory of memory. The pipeline
builds an offline knowledge graph from a corpus:

1. run OpenIE over passages to extract entities and relations;
2. add passage nodes and connect them to the entities they mention;
3. retrieve seed nodes for a query;
4. run Personalized PageRank (PPR) over the graph to propagate relevance;
5. return the highest-ranked passages.

The key claim is that a graph plus PPR supports multi-hop associative recall
without an LLM in the query loop. The index is built once; retrieval is a graph
computation over that index. The paper reports gains on multi-hop QA benchmarks
relative to dense-retrieval baselines.

- Paper: <https://arxiv.org/abs/2405.14831>
- Reference code: <https://github.com/OSU-NLP-Group/HippoRAG>

## Why there is no registered adapter

HippoRAG is an **offline corpus index and retrieval pipeline**, not a
store/retrieve/update/reset memory service. Two mismatches matter:

- **Indexing is corpus-wide.** Adding one observation means re-running OpenIE or
  incrementally updating a graph; the four-operation `MemoryAdapter` contract
  assumes cheap per-key writes.
- **Retrieval is a graph algorithm over passages.** It returns passages, not the
  latest value of a fact with temporal validity. COF needs update semantics that
  HippoRAG does not define.

A stub lives at
[`benchmarks/runner/adapters/hipporag.py`](../benchmarks/runner/adapters/hipporag.py)
and raises a clear error instead of pretending to be a working backend. It is
deliberately **not registered**, so `--list-adapters` never advertises a broken
integration.

If you want to measure HippoRAG, the honest approach is a separate retrieval
harness: build the index, convert each benchmark query into a retrieval call,
and score the returned passages with the same dataset hashes. That is a
different experiment from the memory-adapter parity harness.

## What to credit

HippoRAG is useful evidence that graph structure and PPR can improve multi-hop
recall over passage retrieval. It is not evidence that a conversational agent
will prefer the updated fact after a contradiction. Those are different tests.

## Sources

- Paper: <https://arxiv.org/abs/2405.14831>
- Code: <https://github.com/OSU-NLP-Group/HippoRAG>
- MemoryAudit adapter contract: [`benchmarks/README.md`](../benchmarks/README.md#adapter-interface)
