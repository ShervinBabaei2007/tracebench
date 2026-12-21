"""Load and validate datasets, and verify hidden-test ground truth via subprocesses."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from tracebench.models import Dataset, Task

ERROR_CLASSES = frozenset({
    "nonetype",
    "off-by-one",
    "import",
    "type-error",
    "async-misuse",
    "index",
    "syntax",
    "logic",
})
VALID_LANGUAGES = frozenset({"python", "javascript"})
REQUIRED_FIELDS = (
    "task_id",
    "language",
    "error_class",
    "prompt",
    "broken_code",
    "hidden_test_path",
    "max_seconds",
)
STRING_FIELDS = ("prompt", "broken_code", "hidden_test_path")


class DatasetError(Exception):
    """Raised when a dataset fails validation."""


def _task_label(raw_task, index):
    """Return a label naming the task and its position in the file."""
    task_id = raw_task.get("task_id")
    if isinstance(task_id, str) and task_id:
        return f"'{task_id}' (index {index})"
    return f"index {index}"


def _validate_task_identity(raw_task, label):
    """Validate task_id, language, and error_class of one raw task."""
    task_id = raw_task["task_id"]
    if not isinstance(task_id, str) or not task_id:
        raise DatasetError(f"task {label}: field 'task_id' must be a non-empty string")

    language = raw_task["language"]
    if language not in VALID_LANGUAGES:
        raise DatasetError(
            f"task '{task_id}': field 'language' must be one of "
            f"{sorted(VALID_LANGUAGES)}, got {language!r}"
        )

    error_class = raw_task["error_class"]
    if error_class not in ERROR_CLASSES:
        raise DatasetError(
            f"task '{task_id}': field 'error_class' must be one of "
            f"{sorted(ERROR_CLASSES)}, got {error_class!r}"
        )


def _validate_task_content(raw_task, task_id, dataset_dir):
    """Validate prompt, code, timeout, notes, and hidden test path of one raw task."""
    for field_name in STRING_FIELDS:
        value = raw_task[field_name]
        if not isinstance(value, str) or not value:
            raise DatasetError(
                f"task '{task_id}': field '{field_name}' must be a non-empty string"
            )

    max_seconds = raw_task["max_seconds"]
    invalid_timeout = (
        isinstance(max_seconds, bool)
        or not isinstance(max_seconds, int)
        or max_seconds <= 0
    )
    if invalid_timeout:
        raise DatasetError(
            f"task '{task_id}': field 'max_seconds' must be a positive integer"
        )

    notes = raw_task.get("notes", "")
    if not isinstance(notes, str):
        raise DatasetError(f"task '{task_id}': field 'notes' must be a string")

    hidden_test_path = raw_task["hidden_test_path"]
    path = Path(hidden_test_path)
    if path.is_absolute() or ".." in path.parts:
        raise DatasetError(
            f"task '{task_id}': field 'hidden_test_path' must be a relative path "
            f"inside the dataset directory, got '{hidden_test_path}'"
        )
    if not (dataset_dir / path).is_file():
        raise DatasetError(
            f"task '{task_id}': field 'hidden_test_path' points to missing file "
            f"'{hidden_test_path}'"
        )


def _validate_task(raw_task, index, dataset_dir):
    """Validate one raw task dict and return it as a Task."""
    label = _task_label(raw_task, index)
    for field_name in REQUIRED_FIELDS:
        if field_name not in raw_task:
            raise DatasetError(f"task {label}: missing required field '{field_name}'")

    _validate_task_identity(raw_task, label)
    _validate_task_content(raw_task, raw_task["task_id"], dataset_dir)

    return Task(
        task_id=raw_task["task_id"],
        language=raw_task["language"],
        error_class=raw_task["error_class"],
        prompt=raw_task["prompt"],
        broken_code=raw_task["broken_code"],
        hidden_test_path=raw_task["hidden_test_path"],
        max_seconds=raw_task["max_seconds"],
        notes=raw_task.get("notes", ""),
    )


def load_dataset(dataset_dir):
    """Load dataset.json from dataset_dir and validate every task."""
    dataset_dir = Path(dataset_dir)
    if not dataset_dir.is_dir():
        raise DatasetError(f"Dataset directory not found: {dataset_dir}")
    dataset_path = dataset_dir / "dataset.json"
    if not dataset_path.is_file():
        raise DatasetError(f"Dataset file not found: {dataset_path}")
    try:
        raw = json.loads(dataset_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DatasetError(f"{dataset_path} is not valid JSON: {exc}") from exc

    if not isinstance(raw, dict):
        raise DatasetError(f"{dataset_path}: top level must be a JSON object")
    version = raw.get("version")
    if not isinstance(version, str) or not version:
        raise DatasetError(
            f"{dataset_path}: field 'version' must be a non-empty string"
        )
    raw_tasks = raw.get("tasks")
    if not isinstance(raw_tasks, list) or not raw_tasks:
        raise DatasetError(
            f"{dataset_path}: field 'tasks' must be a non-empty list"
        )

    tasks = []
    first_index_of = {}
    for index, raw_task in enumerate(raw_tasks):
        if not isinstance(raw_task, dict):
            raise DatasetError(f"task at index {index}: each task must be a JSON object")
        task = _validate_task(raw_task, index, dataset_dir)
        if task.task_id in first_index_of:
            raise DatasetError(
                f"duplicate task_id '{task.task_id}': first at index "
                f"{first_index_of[task.task_id]}, duplicated at index {index}"
            )
        first_index_of[task.task_id] = index
        tasks.append(task)

    return Dataset(version=version, tasks=tasks)


def _reference_fix_path(dataset_dir, task):
    """Return the reference fix path derived from the task's hidden test path."""
    parts = Path(task.hidden_test_path).parts
    if len(parts) != 3 or parts[0] != "hidden-tests":
        raise DatasetError(
            f"task '{task.task_id}': hidden_test_path must look like "
            f"'hidden-tests/<task-dir>/test_fix.py', got '{task.hidden_test_path}'"
        )
    return dataset_dir / "reference-fixes" / parts[1] / "fixed.py"


def _run_hidden_test(test_path, solution_code, timeout):
    """Run the hidden test in a subprocess against the given solution code."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        (tmp_path / "solution.py").write_text(solution_code, encoding="utf-8")
        (tmp_path / "test_fix.py").write_text(
            test_path.read_text(encoding="utf-8"), encoding="utf-8"
        )
        completed = subprocess.run(
            [sys.executable, "-m", "pytest", "test_fix.py", "-q"],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return completed.returncode


def verify_task(task, dataset_dir):
    """Verify that the hidden test fails on broken code and passes on the fix."""
    fix_path = _reference_fix_path(dataset_dir, task)
    if not fix_path.is_file():
        return False, f"reference fix not found: {fix_path}"
    test_path = dataset_dir / task.hidden_test_path

    try:
        broken_rc = _run_hidden_test(test_path, task.broken_code, task.max_seconds)
        fixed_rc = _run_hidden_test(
            test_path, fix_path.read_text(encoding="utf-8"), task.max_seconds
        )
    except subprocess.TimeoutExpired:
        return False, f"hidden test run exceeded {task.max_seconds}s"

    if broken_rc == 0:
        return False, "hidden test passed on the broken code (it should fail)"
    if fixed_rc != 0:
        return False, "hidden test failed on the reference fix (it should pass)"
    return True, "fails on broken code, passes on reference fix"


def main(argv=None):
    """Validate a dataset's schema and verify ground truth for every task."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: python -m tracebench.dataset <dataset-dir>", file=sys.stderr)
        return 2
    dataset_dir = Path(args[0])
    try:
        dataset = load_dataset(dataset_dir)
    except DatasetError as exc:
        print(f"Dataset error: {exc}", file=sys.stderr)
        return 1

    print(f"Schema OK: {dataset.version}, {len(dataset.tasks)} tasks")
    failures = 0
    for task in dataset.tasks:
        ok, detail = verify_task(task, dataset_dir)
        mark = "OK  " if ok else "FAIL"
        print(f"[{mark}] {task.task_id} ({task.error_class}): {detail}")
        if not ok:
            failures += 1
    total = len(dataset.tasks)
    print(f"{total - failures}/{total} tasks verified")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())