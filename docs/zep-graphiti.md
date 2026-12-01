# Zep / Graphiti — temporal graph memory

## What it is

Zep is a memory/context layer for AI assistants. Graphiti is its temporal
knowledge-graph engine. Instead of treating memory as a bag of chunks, Zep
extracts entities and relationships from episodes (messages, JSON, text) and
stores them as a graph with **validity intervals**.

The important idea is that facts are *time-aware*:

- an edge can be valid from `valid_at` until `invalid_at`;
- a newer fact can invalidate an older one without deleting history;
- retrieval can combine semantic search, full-text/BM25, and graph traversal;
- summaries and facts are derived from the episode history.

That makes Zep a natural fit for the COF failure mode: a fact that changed should
not be returned as if it were still current.

- Repository: <https://github.com/getzep/zep>
- Graphiti: <https://github.com/getzep/graphiti>
- Paper: [Zep: A Temporal Knowledge Graph Architecture for Agent Memory](https://arxiv.org/abs/2501.13956)

## How MemoryAudit uses it

The shipped `ZepAdapter` targets the **Zep Community Edition / OSS-compatible
`zep-python` 2.x client** (`Zep`, `memory.add_session`, `memory.add`,
`memory.get`, `memory.delete`). It:

1. stores each observation as a user message in a session;
2. asks Zep for recent memory (`lastn`) and ranks the returned facts/messages
   locally because the OSS client exposes session memory, not an arbitrary
   semantic-search endpoint;
3. rebuilds the session on `update()` so a superseded fact is actually removed
   rather than appended next to the new one.

Configuration is environment-only: `ZEP_API_KEY`, `ZEP_API_URL`,
`ZEP_SESSION_ID`. Live conformance tests are skipped unless a Zep server is
configured.

## What this does and does not measure

**It measures** the adapter's storage/retrieval behaviour through the common
`MemoryAdapter` interface: can it surface the current fact? Does a session
boundary preserve a taught skill?

**It does not measure** Zep's own graph-extraction quality in isolation. The
adapter's local ranking and session rebuild are part of the measured path. Zep
Cloud v4 uses a different thread/graph API; this adapter is explicitly for the
community/OSS-compatible client.

## Limits to keep in mind

- Zep's extraction is asynchronous; a just-written fact may not be searchable
  immediately.
- The OSS client's `get()` is recent-memory oriented; semantic ranking quality
  is partly the adapter's local ranking, not Zep's full cloud retrieval.
- Rebuilding a session on update is correct for a contradiction test but is not
  how a production system would normally handle a single fact.
- A skipped live test is not a pass.

## Sources

- Zep repository: <https://github.com/getzep/zep>
- Graphiti repository: <https://github.com/getzep/graphiti>
- Zep paper: <https://arxiv.org/abs/2501.13956>
- MemoryAudit adapter: [`memoryaudit/adapters.py`](../memoryaudit/adapters.py)
