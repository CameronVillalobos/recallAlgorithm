#!/usr/bin/env python3
"""
seed.py — load data/sample_problems.json into a fresh RecallQueue state file.

Run once after cloning to reproduce the demo state referenced in the report:
    python seed.py
"""
import json
from datetime import datetime
from pathlib import Path

from recallqueue.models import Problem
from recallqueue.queue import RecallQueue
from recallqueue.storage import save_queue

SAMPLE_PATH = Path("data/sample_problems.json")
STATE_PATH = Path("data/problems.json")
SEED_TIME = datetime(2026, 7, 1)  # fixed timestamp so seeding is reproducible


def main() -> None:
    raw = json.loads(SAMPLE_PATH.read_text())
    problems = [
        Problem(problem_id=p["id"], name=p["name"], difficulty=p.get("difficulty", "medium"), last_review=SEED_TIME)
        for p in raw
    ]
    q = RecallQueue()
    q.build(problems, threshold=0.85)
    save_queue(q, str(STATE_PATH))
    print(f"Seeded {len(problems)} problems into {STATE_PATH}")


if __name__ == "__main__":
    main()
