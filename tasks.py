from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import date
from pathlib import Path
from typing import List, Optional

from storage import load_json, save_json


ALLOWED_PRIORITIES = {"low", "medium", "high"}


def parse_due(due_str: Optional[str]) -> Optional[str]:
    """Validate YYYY-MM-DD, return normalized string or None."""
    if due_str is None:
        return None
    due_str = due_str.strip()
    if not due_str:
        return None
    try:
        y, m, d = (int(x) for x in due_str.split("-"))
        _ = date(y, m, d)
    except Exception as e:
        raise ValueError("Due date must be in YYYY-MM-DD format.") from e
    return f"{y:04d}-{m:02d}-{d:02d}"


def today_str() -> str:
    t = date.today()
    return f"{t.year:04d}-{t.month:02d}-{t.day:02d}"


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    priority: str = "medium"     # low | medium | high
    due: Optional[str] = None    # YYYY-MM-DD or None

    @staticmethod
    def from_dict(d: dict) -> "Task":
        priority = str(d.get("priority", "medium")).lower().strip()
        if priority not in ALLOWED_PRIORITIES:
            priority = "medium"

        due = d.get("due", None)
        due = str(due).strip() if due is not None else None
        if due == "":
            due = None

        return Task(
            id=int(d.get("id")),
            title=str(d.get("title", "")).strip(),
            done=bool(d.get("done", False)),
            priority=priority,
            due=due,
        )


class TaskManager:
    def __init__(self, json_path: Path):
        self.json_path = json_path
        self._data = load_json(self.json_path)

        # Ensure schema keys exist
        self._data.setdefault("tasks", [])
        self._data.setdefault("next_id", 1)

    def _persist(self) -> None:
        save_json(self.json_path, self._data)

    def _get_tasks(self) -> List[Task]:
        return [Task.from_dict(t) for t in self._data.get("tasks", [])]

    def list_tasks(self) -> List[Task]:
        tasks = self._get_tasks()

        priority_rank = {"high": 0, "medium": 1, "low": 2}

        def sort_key(task: Task):
            done_rank = 1 if task.done else 0  # done last
            pr = priority_rank.get(task.priority, 1)  # high first
            due = task.due if task.due is not None else "9999-12-31"  # no due last
            return (done_rank, pr, due)

        return sorted(tasks, key=sort_key)

    def add_task(self, title: str, priority: str = "medium", due: Optional[str] = None) -> Task:
        title = title.strip()
        if not title:
            raise ValueError("Task title cannot be empty.")

        priority = priority.lower().strip()
        if priority not in ALLOWED_PRIORITIES:
            raise ValueError("Priority must be one of: low, medium, high")

        due_norm = parse_due(due)

        next_id = int(self._data.get("next_id", 1))
        task = Task(id=next_id, title=title, done=False, priority=priority, due=due_norm)

        self._data["tasks"].append(asdict(task))
        self._data["next_id"] = next_id + 1
        self._persist()
        return task

    def _find_index_by_id(self, task_id: int) -> Optional[int]:
        for i, t in enumerate(self._data.get("tasks", [])):
            if int(t.get("id", -1)) == task_id:
                return i
        return None

    def mark_done(self, task_id: int, done: bool = True) -> Task:
        idx = self._find_index_by_id(task_id)
        if idx is None:
            raise KeyError(f"No task found with id={task_id}")

        self._data["tasks"][idx]["done"] = bool(done)
        self._persist()
        return Task.from_dict(self._data["tasks"][idx])

    def delete_task(self, task_id: int) -> Task:
        idx = self._find_index_by_id(task_id)
        if idx is None:
            raise KeyError(f"No task found with id={task_id}")

        removed = self._data["tasks"].pop(idx)
        self._persist()
        return Task.from_dict(removed)

    def edit_task(
        self,
        task_id: int,
        title: Optional[str] = None,
        priority: Optional[str] = None,
        due: Optional[str] = None,
    ) -> Task:
        idx = self._find_index_by_id(task_id)
        if idx is None:
            raise KeyError(f"No task found with id={task_id}")

        task = self._data["tasks"][idx]

        if title is not None:
            title = title.strip()
            if not title:
                raise ValueError("Title cannot be empty.")
            task["title"] = title

        if priority is not None:
            p = priority.lower().strip()
            if p not in ALLOWED_PRIORITIES:
                raise ValueError("Priority must be one of: low, medium, high")
            task["priority"] = p

        if due is not None:
            task["due"] = parse_due(due)

        self._data["tasks"][idx] = task
        self._persist()
        return Task.from_dict(task)

    def search(self, query: str) -> List[Task]:
        q = query.lower().strip()
        if not q:
            return []
        return [t for t in self._get_tasks() if q in t.title.lower()]

    def filter_today(self) -> List[Task]:
        t = today_str()
        tasks = [x for x in self._get_tasks() if (x.due == t and not x.done)]
        # keep the same sorting as list_tasks
        return sorted(tasks, key=lambda x: ({"high": 0, "medium": 1, "low": 2}.get(x.priority, 1), x.due or "9999-12-31"))

    def filter_overdue(self) -> List[Task]:
        t = today_str()
        tasks = [x for x in self._get_tasks() if (x.due is not None and x.due < t and not x.done)]
        return sorted(tasks, key=lambda x: ({"high": 0, "medium": 1, "low": 2}.get(x.priority, 1), x.due or "9999-12-31"))
