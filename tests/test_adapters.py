import importlib.util
import os
import unittest

from memoryaudit.adapters import (
    KeywordMemoryAdapter,
    LettaAdapter,
    Mem0Adapter,
    ZepAdapter,
    available_backends,
    build_adapter,
)
from memoryaudit.agents import MemoryBackedAgent, build_agent


def _installed(module):
    return importlib.util.find_spec(module) is not None


class AdapterUnitTests(unittest.TestCase):
    def test_keyword_adapter_conformance(self):
        adapter = build_adapter("keyword")
        self.assertIsInstance(adapter, KeywordMemoryAdapter)
        adapter.reset()
        adapter.store("a", "the deployment region is eu-west-1", {"source": "test"})
        adapter.store("b", "the on-call rotation starts on Monday")
        self.assertTrue(any("eu-west-1" in value for value in adapter.retrieve("region")))
        adapter.update("a", "the deployment region is us-east-2")
        values = adapter.retrieve("region")
        self.assertTrue(any("us-east-2" in value for value in values))
        self.assertFalse(any("eu-west-1" in value for value in values))
        adapter.reset()
        self.assertEqual(adapter.retrieve("region"), [])

    def test_unknown_backend_rejected(self):
        with self.assertRaises(ValueError):
            build_adapter("telepathy")

    def test_available_backends(self):
        self.assertEqual(
            available_backends(), ["keyword", "mem0", "zep", "letta"]
        )

    def test_memory_agent_uses_keyword_backend(self):
        agent = build_agent("memory:keyword")
        self.assertIsInstance(agent, MemoryBackedAgent)
        self.assertEqual(agent.name, "memory:keyword")
        agent.clear()
        agent.observe("the staging cluster is green")
        self.assertIn("green", agent.answer("which cluster"))

    def test_unknown_memory_backend_is_actionable(self):
        with self.assertRaises(ValueError) as ctx:
            build_agent("memory:telepathy")
        self.assertIn("mem0, zep or letta", str(ctx.exception))

    def test_agent_timeout_is_validated_and_passed(self):
        agent = build_agent("command:cat", timeout=2.5)
        self.assertEqual(agent.timeout, 2.5)
        with self.assertRaises(ValueError):
            build_agent("baseline", timeout=0)

    @unittest.skipIf(_installed("mem0"), "mem0 is installed; see the integration test")
    def test_mem0_missing_sdk_is_actionable(self):
        with self.assertRaises(RuntimeError) as ctx:
            Mem0Adapter()
        self.assertIn("mem0", str(ctx.exception).lower())

    @unittest.skipIf(_installed("zep_python"), "zep-python is installed; see the integration test")
    def test_zep_missing_sdk_is_actionable(self):
        with self.assertRaises(RuntimeError) as ctx:
            ZepAdapter()
        self.assertIn("zep", str(ctx.exception).lower())

    def test_letta_requires_an_existing_agent(self):
        previous = os.environ.pop("LETTA_AGENT_ID", None)
        try:
            with self.assertRaises(RuntimeError) as ctx:
                LettaAdapter()
            self.assertIn("LETTA_AGENT_ID", str(ctx.exception))
        finally:
            if previous is not None:
                os.environ["LETTA_AGENT_ID"] = previous

    def test_hipporag_is_an_unregistered_stub(self):
        from benchmarks.runner.adapters import available_adapters
        from benchmarks.runner.adapters.hipporag import HippoRAGAdapter

        self.assertNotIn("hipporag-stub", available_adapters())
        with self.assertRaises(RuntimeError):
            HippoRAGAdapter()

    def test_vendor_adapters_expose_the_interface(self):
        for cls in (Mem0Adapter, ZepAdapter, LettaAdapter):
            for method in ("store", "retrieve", "update", "reset"):
                self.assertTrue(callable(getattr(cls, method, None)), cls.__name__)


class BenchmarkAdapterRegistryTests(unittest.TestCase):
    def test_vendor_adapters_are_registered(self):
        from benchmarks.runner.adapters import MemoryAdapter, available_adapters

        adapters = available_adapters()
        self.assertEqual(set(adapters), {"mem0", "zep", "letta"})
        for cls in adapters.values():
            self.assertTrue(issubclass(cls, MemoryAdapter))


@unittest.skipUnless(
    os.environ.get("MEMORYAUDIT_INTEGRATION") == "1",
    "set MEMORYAUDIT_INTEGRATION=1 and configure the backend to run live conformance",
)
class LiveAdapterConformanceTests(unittest.TestCase):
    """Real CRUD against a configured backend; skipped by default."""

    def _exercise(self, adapter):
        adapter.reset()
        adapter.store("capital", "the capital of France is Paris")
        adapter.store("port", "the internal dashboard port is 8443")
        values = adapter.retrieve("capital of France", limit=5)
        self.assertTrue(any("Paris" in value for value in values), values)
        adapter.update("capital", "the capital of France is Lyon")
        values = adapter.retrieve("capital of France", limit=5)
        self.assertTrue(any("Lyon" in value for value in values), values)
        self.assertFalse(any("Paris" in value for value in values), values)
        adapter.reset()
        self.assertEqual(adapter.retrieve("capital of France", limit=5), [])

    def test_mem0(self):
        self._exercise(build_adapter("mem0"))

    def test_zep(self):
        self._exercise(build_adapter("zep"))

    def test_letta(self):
        self._exercise(build_adapter("letta"))


if __name__ == "__main__":
    unittest.main()
