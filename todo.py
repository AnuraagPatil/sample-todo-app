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
import sys
from pathlib import Path

DEFAULT_FILE = "tasks.json"
PRIORITIES = ("low", "medium", "high")

PRIORITY_LABELS = {
    "high": "[!!]",
    "medium": "[! ]",
    "low": "[  ]",
}


def load_tasks(path: Path) -> list[dict]:
    """Return the saved tasks, or an empty list for a missing/corrupt file."""
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError) as exc:
        print(f"warning: could not read {path} ({exc}); starting fresh",
              file=sys.stderr)
        return []


def save_tasks(path: Path, tasks: list[dict]) -> None:
    with path.open("w", encoding="utf-8") as fh:
        json.dump(tasks, fh, indent=2, ensure_ascii=False)


def next_id(tasks: list[dict]) -> int:
    return max((task["id"] for task in tasks), default=0) + 1


def add_task(args: argparse.Namespace, path: Path) -> None:
    tasks = load_tasks(path)
    task = {
        "id": next_id(tasks),
        "text": args.text,
        "priority": args.priority,
        "done": False,
    }
    tasks.append(task)
    save_tasks(path, tasks)
    print(f"Added task {task['id']}: {task['text']} (priority: {task['priority']})")


def list_tasks(args: argparse.Namespace, path: Path) -> None:
    tasks = load_tasks(path)
    if not args.all:
        tasks = [task for task in tasks if not task["done"]]
    if not tasks:
        print("No tasks to show. Add one with: python todo.py add \"...\"")
        return
    for task in sorted(tasks, key=lambda t: t["id"]):
        mark = "x" if task["done"] else " "
        flag = PRIORITY_LABELS.get(task.get("priority", "low"), "[  ]")
        print(f" {mark} {task['id']:>3}. {flag} {task['text']}")
    pending = sum(1 for t in load_tasks(path) if not t["done"])
    print(f"\n{pending} pending task(s). Use 'python todo.py list --all' to see completed ones.")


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

    p_add = sub.add_parser("add", help="add a new task")
    p_add.add_argument("text", help="task description, quoted if it has spaces")
    p_add.add_argument(
        "--priority",
        choices=PRIORITIES,
        default="medium",
        help="task priority (default: medium)",
    )
    p_add.set_defaults(func=add_task)

    p_list = sub.add_parser("list", help="list pending tasks")
    p_list.add_argument("--all", action="store_true",
                        help="also show completed tasks")
    p_list.set_defaults(func=list_tasks)

    p_done = sub.add_parser("done", help="mark a task as completed")
    p_done.add_argument("id", type=int, metavar="ID")
    p_done.set_defaults(func=done_task)

    p_remove = sub.add_parser("remove", help="delete a task")
    p_remove.add_argument("id", type=int, metavar="ID")
    p_remove.set_defaults(func=remove_task)

    p_clear = sub.add_parser("clear", help="delete all completed tasks")
    p_clear.set_defaults(func=clear_tasks)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args, Path(args.file))
    return 0


if __name__ == "__main__":
    sys.exit(main())
