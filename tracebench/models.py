"""Plain dataclasses for TraceBench's core objects. No ORM, no magic."""

from dataclasses import dataclass, field


@dataclass
class Task:
    task_id: str            # e.g. "py-0001"
    language: str           # "python" or "javascript"
    error_class: str        # e.g. "nonetype", "off-by-one", "import"
    prompt: str             # What we tell the AI tool
    broken_code: str        # The starting file content
    hidden_test_path: str   # Relative path to the private test file
    max_seconds: int        # Timeout for running the fix
    notes: str = ""         # Optional curator notes (public, no answers)


@dataclass
class Dataset:
    version: str            # e.g. "py-errors-v1"
    tasks: list[Task] = field(default_factory=list)


@dataclass
class Result:
    task_id: str
    tool: str
    passed: bool
    score: float            # 0.0-1.0
    scorer_name: str        # Which scorer produced this
    seconds: float
    output_excerpt: str     # First 500 chars of the tool's answer (truncated)
    error: str = ""         # Set if the run itself failed
    truncated: bool = False # True when full output exceeded the 1 MB cap


@dataclass
class Report:
    # Required fields come first: dataclasses forbid defaults before them.
    dataset_version: str
    tool: str
    created_at: str         # ISO timestamp
    harness_version: str    # TraceBench version that produced this report
    isolation_level: str    # "level-0", "level-1", or "level-2"
    results: list[Result] = field(default_factory=list)
    pass_rate_by_class: dict = field(default_factory=dict)
    runs_per_task: int = 1  # 1 for deterministic runs, higher for nondeterministic tools
