"""Tool adapters: one per evaluated tool."""

from tracebench.adapters.baseline import BaselineAdapter
from tracebench.adapters.claude import ClaudeAdapter
from tracebench.adapters.rulefix import RulefixAdapter
from tracebench.adapters.traceback import TracebackAdapter

ADAPTERS = {
    "baseline": BaselineAdapter,
    "claude": ClaudeAdapter,
    "rulefix": RulefixAdapter,
    "traceback": TracebackAdapter,
}


def available_adapter_names():
    """Return the sorted names of all registered adapters."""
    return sorted(ADAPTERS)