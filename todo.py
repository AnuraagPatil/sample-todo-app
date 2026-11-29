#!/usr/bin/env python3
"""A tiny command-line task manager.

Tasks are stored as JSON in a local file (tasks.json by default) so they
persist between runs. Pure standard library - no third-party dependencies.

Examples:
    python todo.py add "Buy milk" --priority high
    python todo.py add "Read one chapter of a book"
    python todo.py list
    python todo.py list --all
    python todo.py done 2
    python todo.py remove 1
    python todo.py clear
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

DEFAULT_FILE = "tasks.json"
PRIORITIES = ("low", "medium", "high")

PRIORITY_LABELS = {
    "high": "[!!]",
    "medium": "[! ]",
    "low": "[  ]",
}


class TaskFileError(Exception):
    """Raised when the task file contains invalid or unsupported data."""


def load_tasks(path: Path) -> list[dict]:
    """Load and validate tasks without silently discarding damaged data."""
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError as exc:
        raise TaskFileError(
            f"{path} is not valid JSON (line {exc.lineno}, column {exc.colno}); "
            "the file was left unchanged"
        ) from exc
    except OSError:
        raise

    if not isinstance(data, list):
        raise TaskFileError(f"{path} must contain a JSON list; the file was left unchanged")

    tasks = []
    seen_ids = set()
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise TaskFileError(f"task at position {index + 1} must be a JSON object")
        task_id = item.get("id")
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id < 1:
            raise TaskFileError(f"task at position {index + 1} has an invalid id")
        if task_id in seen_ids:
            raise TaskFileError(f"duplicate task id {task_id} in {path}")
        text = item.get("text")
        if not isinstance(text, str) or not text.strip():
            raise TaskFileError(f"task {task_id} must have a non-empty text value")
        priority = item.get("priority", "medium")
        if priority not in PRIORITIES:
            raise TaskFileError(
                f"task {task_id} has invalid priority {priority!r}; "
                f"expected one of: {', '.join(PRIORITIES)}"
            )
        done = item.get("done", False)
        if not isinstance(done, bool):
            raise TaskFileError(f"task {task_id} has an invalid done value")

        # Normalize optional fields so all commands can safely use one shape.
        tasks.append({
            "id": task_id,
            "text": text,
            "priority": priority,
            "done": done,
        })
        seen_ids.add(task_id)

    return tasks


def save_tasks(path: Path, tasks: list[dict]) -> None:
    """Write tasks atomically so an interrupted write cannot truncate the file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as fh:
            temporary_path = Path(fh.name)
            json.dump(tasks, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        temporary_path.replace(path)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def next_id(tasks: list[dict]) -> int:
    return max((task["id"] for task in tasks), default=0) + 1


def add_task(args: argparse.Namespace, path: Path) -> None:
    text = args.text.strip()
    if not text:
        raise TaskFileError("task description cannot be empty")
    tasks = load_tasks(path)
    task = {
        "id": next_id(tasks),
        "text": text,
        "priority": args.priority,
        "done": False,
    }
    tasks.append(task)
    save_tasks(path, tasks)
    print(f"Added task {task['id']}: {task['text']} (priority: {task['priority']})")


def list_tasks(args: argparse.Namespace, path: Path) -> None:
    all_tasks = load_tasks(path)
    tasks = all_tasks if args.all else [task for task in all_tasks if not task["done"]]
    if not tasks:
        print("No tasks to show. Add one with: python todo.py add \"...\"")
        return
    for task in sorted(tasks, key=lambda item: item["id"]):
        mark = "x" if task["done"] else " "
        flag = PRIORITY_LABELS[task["priority"]]
        print(f" {mark} {task['id']:>3}. {flag} {task['text']}")
    pending = sum(1 for task in all_tasks if not task["done"])
    print(
        f"\n{pending} pending task(s). "
        "Use 'python todo.py list --all' to see completed ones."
    )


def done_task(args: argparse.Namespace, path: Path) -> None:
    tasks = load_tasks(path)
    for task in tasks:
        if task["id"] == args.id:
            if task["done"]:
                print(f"Task {args.id} is already done.")
            else:
                task["done"] = True
                save_tasks(path, tasks)
                print(f"Completed task {args.id}: {task['text']}")
            return
    print(f"No task with id {args.id}. Run 'python todo.py list' to see ids.")


def remove_task(args: argparse.Namespace, path: Path) -> None:
    tasks = load_tasks(path)
    remaining = [task for task in tasks if task["id"] != args.id]
    if len(remaining) == len(tasks):
        print(f"No task with id {args.id}. Run 'python todo.py list' to see ids.")
        return
    save_tasks(path, remaining)
    print(f"Removed task {args.id}.")


def clear_tasks(args: argparse.Namespace, path: Path) -> None:
    tasks = load_tasks(path)
    pending = [task for task in tasks if not task["done"]]
    removed = len(tasks) - len(pending)
    save_tasks(path, pending)
    print(f"Cleared {removed} completed task(s); {len(pending)} pending task(s) kept.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="todo.py",
        description="A tiny command-line task manager (sample-todo-app).",
    )
    parser.add_argument(
        "--file",
        default=DEFAULT_FILE,
        help=f"path to the JSON storage file (default: {DEFAULT_FILE})",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    commands = (
        ("add", "add a new task"),
        ("list", "list pending tasks"),
        ("done", "mark a task as completed"),
        ("remove", "delete a task"),
        ("clear", "delete all completed tasks"),
    )
    for name, help_text in commands:
        command_parser = sub.add_parser(name, help=help_text)
        # Accept --file both before and after the subcommand.
        command_parser.add_argument(
            "--file",
            default=argparse.SUPPRESS,
            help=f"path to the JSON storage file (default: {DEFAULT_FILE})",
        )

    p_add = sub.choices["add"]
    p_add.add_argument("text", help="task description, quoted if it has spaces")
    p_add.add_argument(
        "--priority",
        choices=PRIORITIES,
        default="medium",
        help="task priority (default: medium)",
    )
    p_add.set_defaults(func=add_task)

    p_list = sub.choices["list"]
    p_list.add_argument("--all", action="store_true", help="also show completed tasks")
    p_list.set_defaults(func=list_tasks)

    p_done = sub.choices["done"]
    p_done.add_argument("id", type=int, metavar="ID")
    p_done.set_defaults(func=done_task)

    p_remove = sub.choices["remove"]
    p_remove.add_argument("id", type=int, metavar="ID")
    p_remove.set_defaults(func=remove_task)

    sub.choices["clear"].set_defaults(func=clear_tasks)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args, Path(args.file))
    except (TaskFileError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
