"""Generate a synthetic dataset with trivially checkable hidden tests."""

import argparse
import json
from pathlib import Path

TEST_SOURCE = "import solution\n\n\ndef test_f():\n    assert solution.f() == 42\n"
FIXED_SOURCE = "def f():\n    return 42\n"


def build_dataset(count):
    """Return the dataset dict for count synthetic tasks."""
    tasks = []
    for index in range(1, count + 1):
        task_id = f"syn-{index:04d}"
        dir_name = f"task-{index:04d}"
        tasks.append({
            "task_id": task_id,
            "language": "python",
            "error_class": "logic",
            "prompt": f"Make function f return 42. ({task_id})",
            "broken_code": "def f():\n    return 0\n",
            "hidden_test_path": f"hidden-tests/{dir_name}/test_fix.py",
            "max_seconds": 10,
            "notes": "Synthetic load-test task; trivially checkable.",
        })
    return {"version": "synthetic-v1", "tasks": tasks}


def write_dataset(root, count):
    """Write the synthetic dataset files under root."""
    dataset = build_dataset(count)
    root.mkdir(parents=True, exist_ok=True)
    (root / "dataset.json").write_text(json.dumps(dataset, indent=2) + "\n")
    for task in dataset["tasks"]:
        test_path = root / task["hidden_test_path"]
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text(TEST_SOURCE)
        fix_dir = root / "reference-fixes" / test_path.parent.name
        fix_dir.mkdir(parents=True, exist_ok=True)
        (fix_dir / "fixed.py").write_text(FIXED_SOURCE)


def main():
    """Parse arguments and write the synthetic dataset."""
    parser = argparse.ArgumentParser(description="Generate a synthetic dataset.")
    parser.add_argument("--count", type=int, required=True, help="Number of tasks.")
    parser.add_argument("--out", required=True, help="Output directory.")
    args = parser.parse_args()
    write_dataset(Path(args.out), args.count)
    print(f"Wrote {args.count} synthetic tasks to {args.out}")


if __name__ == "__main__":
    main()