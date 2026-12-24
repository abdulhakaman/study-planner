"""Command line interface for the Student Task and Study Planner.

Usage:
    python -m src.cli add "Lab report" "Physics" 2026-11-20 --difficulty 4
    python -m src.cli list
    python -m src.cli soon --days 7
    python -m src.cli done 1
    python -m src.cli delete 1
    python -m src.cli edit 1 --due 2026-12-01
"""

import argparse
import json
import re
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import List

from src.planner import Task, due_soon, priority_score, sort_tasks

DATA_FILE = Path("tasks.json")


def parse_date(text: str) -> date:
    """Turn 'YYYY-MM-DD' into a date, or exit with a clear message."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
    raise SystemExit("Invalid date. Use YYYY-MM-DD, for example 2026-12-01.")


def difficulty_type(text: str) -> int:
    """argparse type: a whole number from 1 to 5."""
    try:
        value = int(text)
    except ValueError:
        value = 0
    if not 1 <= value <= 5:
        raise argparse.ArgumentTypeError("Difficulty must be a number from 1 to 5.")
    return value


def clean_text(text: str, field: str) -> str:
    """Remove extra spaces and refuse empty text."""
    text = text.strip()
    if not text:
        raise SystemExit(f"The {field} cannot be empty.")
    return text


def load_tasks(path: Path = DATA_FILE) -> List[Task]:
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [Task(**{**item, "due": date.fromisoformat(item["due"])}) for item in raw]
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        raise SystemExit(
            f"Could not read {path}. The file is damaged. "
            "Fix it or delete it to start again."
        )


def save_tasks(tasks: List[Task], path: Path = DATA_FILE) -> None:
    raw = [{**asdict(t), "due": t.due.isoformat()} for t in tasks]
    path.write_text(json.dumps(raw, indent=2), encoding="utf-8")


def print_tasks(tasks: List[Task], all_tasks: List[Task]) -> None:
    if not tasks:
        print("No tasks to show.")
        return
    for t in tasks:
        number = next(i for i, x in enumerate(all_tasks, 1) if x is t)
        print(f"[{number}] {t.title} ({t.course}) due {t.due} "
              f"| priority {priority_score(t)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Student Task and Study Planner")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Add a task")
    add.add_argument("title")
    add.add_argument("course")
    add.add_argument("due", help="Due date as YYYY-MM-DD")
    add.add_argument("--difficulty", type=difficulty_type, default=3)

    sub.add_parser("list", help="List unfinished tasks by priority")

    soon = sub.add_parser("soon", help="List tasks due soon")
    soon.add_argument("--days", type=int, default=7)

    done = sub.add_parser("done", help="Mark a task as done")
    done.add_argument("number", type=int, help="Task number from the list")

    delete = sub.add_parser("delete", help="Delete a task")
    delete.add_argument("number", type=int, help="Task number from the list")

    edit = sub.add_parser("edit", help="Edit a task")
    edit.add_argument("number", type=int, help="Task number from the list")
    edit.add_argument("--title")
    edit.add_argument("--course")
    edit.add_argument("--due", help="New due date as YYYY-MM-DD")
    edit.add_argument("--difficulty", type=difficulty_type)

    return parser


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    tasks = load_tasks()

    if args.command == "add":
        title = clean_text(args.title, "title")
        course = clean_text(args.course, "course")
        due = parse_date(args.due)
        tasks.append(Task(title, course, due, args.difficulty))
        save_tasks(tasks)
        print("Task added.")
    elif args.command == "list":
        print_tasks(sort_tasks(tasks), tasks)
    elif args.command == "soon":
        print_tasks(due_soon(tasks, args.days), tasks)
    elif args.command == "done":
        if not 1 <= args.number <= len(tasks):
            raise SystemExit("No task with that number.")
        tasks[args.number - 1].done = True
        save_tasks(tasks)
        print("Task marked as done.")
    elif args.command == "delete":
        if not 1 <= args.number <= len(tasks):
            raise SystemExit("No task with that number.")
        removed = tasks.pop(args.number - 1)
        save_tasks(tasks)
        print(f"Deleted: {removed.title}")
    elif args.command == "edit":
        if not 1 <= args.number <= len(tasks):
            raise SystemExit("No task with that number.")
        task = tasks[args.number - 1]
        if args.title is not None:
            task.title = clean_text(args.title, "title")
        if args.course is not None:
            task.course = clean_text(args.course, "course")
        if args.due is not None:
            task.due = parse_date(args.due)
        if args.difficulty is not None:
            task.difficulty = args.difficulty
        save_tasks(tasks)
        print("Task updated.")


if __name__ == "__main__":
    main()
