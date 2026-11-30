"""MemoryAudit - a local, vendor-neutral audit for AI agent memory.

The package runs the COF / NIMS / CSST scenarios in ``benchmarks/dataset`` against
an agent you supply, and produces a scorecard that records the exact agent
command and dataset hashes so the result can be reproduced by someone else.

It deliberately ships no model results. Every number it prints was computed in
the run that produced it.
"""

__version__ = "0.2.1"

__all__ = ["__version__"]
