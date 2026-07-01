"""storage.py — JSON persistence for RecallQueue state files."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .models import Problem
from .queue import RecallQueue


def problem_to_dict(p: Problem) -> dict:
    return {
        "problem_id": p.problem_id,
        "name": p.name,
        "difficulty": p.difficulty,
        "stability": p.stability,
        "last_review": p.last_review.isoformat(),
        "review_count": p.review_count,
        "history": p.history,
    }


def problem_from_dict(d: dict) -> Problem:
    return Problem(
        problem_id=d["problem_id"],
        name=d["name"],
        difficulty=d.get("difficulty", "medium"),
        stability=d.get("stability", 1.0),
        last_review=datetime.fromisoformat(d["last_review"]),
        review_count=d.get("review_count", 0),
        history=d.get("history", []),
    )


def load_queue(path: str, threshold: float = 0.85) -> RecallQueue:
    q = RecallQueue()
    file = Path(path)
    if not file.exists():
        q.threshold = threshold
        return q
    data = json.loads(file.read_text())
    problems = [problem_from_dict(d) for d in data.get("problems", [])]
    q.build(problems, threshold=data.get("threshold", threshold))
    return q


def save_queue(q: RecallQueue, path: str) -> None:
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "threshold": q.threshold,
        "problems": [problem_to_dict(p) for p in q.all_problems()],
    }
    file.write_text(json.dumps(data, indent=2))
