from __future__ import annotations

import argparse
from pathlib import Path
import sys

from tasks import TaskManager


def format_task_line(task) -> str:
    checkbox = "✅" if task.done else "⬜"
    due = f" due:{task.due}" if task.due else ""
    return f"{checkbox} [{task.id}] ({task.priority}) {task.title}{due}"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tasks",
        description="CLI task manager (stores tasks in tasks.json).",
    )
    sub = p.add_subparsers(dest="command", required=True)

    # add
    p_add = sub.add_parser("add", help="Add a new task")
    p_add.add_argument("title", nargs="+", help="Task title (use quotes for multi-word)")
    p_add.add_argument("--priority", choices=["low", "medium", "high"], default="medium")
    p_add.add_argument("--due", help="Due date YYYY-MM-DD (optional)")

    # list
    p_list = sub.add_parser("list", help="List tasks")
    p_list.add_argument("--open", action="store_true", help="Show only not-done tasks")
    p_list.add_argument("--today", action="store_true", help="Show tasks due today (not done)")
    p_list.add_argument("--overdue", action="store_true", help="Show overdue tasks (not done)")

    # done / undo
    p_done = sub.add_parser("done", help="Mark a task as done")
    p_done.add_argument("id", type=int, help="Task id")

    p_undo = sub.add_parser("undo", help="Mark a task as not done")
    p_undo.add_argument("id", type=int, help="Task id")

    # delete
    p_del = sub.add_parser("delete", help="Delete a task")
    p_del.add_argument("id", type=int, help="Task id")

    # search
    p_search = sub.add_parser("search", help="Search tasks by title")
    p_search.add_argument("query", nargs="+", help="Search query")

    # edit
    p_edit = sub.add_parser("edit", help="Edit an existing task")
    p_edit.add_argument("id", type=int, help="Task id")
    p_edit.add_argument("--title", help="New title")
    p_edit.add_argument("--priority", choices=["low", "medium", "high"])
    p_edit.add_argument("--due", help="New due date YYYY-MM-DD (or empty to clear)")
    p_edit.add_argument("--clear-due", action="store_true", help="Clear due date")

    return p


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    project_root = Path(__file__).resolve().parent
    db_path = project_root / "tasks.json"
    tm = TaskManager(db_path)

    try:
        if args.command == "add":
            title = " ".join(args.title)
            task = tm.add_task(title, priority=args.priority, due=args.due)
            print(f"Added: {format_task_line(task)}")

        elif args.command == "list":
            if args.today:
                tasks = tm.filter_today()
            elif args.overdue:
                tasks = tm.filter_overdue()
            else:
                tasks = tm.list_tasks()
                if args.open:
                    tasks = [t for t in tasks if not t.done]

            if not tasks:
                print("No matching tasks.")
                return 0

            for t in tasks:
                print(format_task_line(t))

        elif args.command == "done":
            task = tm.mark_done(args.id, done=True)
            print(f"Done: {format_task_line(task)}")

        elif args.command == "undo":
            task = tm.mark_done(args.id, done=False)
            print(f"Undone: {format_task_line(task)}")

        elif args.command == "delete":
            task = tm.delete_task(args.id)
            print(f"Deleted: [{task.id}] {task.title}")

        elif args.command == "search":
            query = " ".join(args.query)
            tasks = tm.search(query)
            if not tasks:
                print("No matching tasks.")
                return 0
            for t in tasks:
                print(format_task_line(t))

        elif args.command == "edit":
            due_arg = None
            if args.clear_due:
                due_arg = ""  # clear
            elif args.due is not None:
                due_arg = args.due

            task = tm.edit_task(
                args.id,
                title=args.title,
                priority=args.priority,
                due=due_arg,
            )
            print(f"Updated: {format_task_line(task)}")

        else:
            parser.print_help()
            return 2

        return 0

    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2
    except KeyError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

def cli() -> None:
    """Console script entrypoint: `tasks ...`"""
    raise SystemExit(main(sys.argv[1:]))

if __name__ == "__main__":
    cli()
