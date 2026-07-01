"""cli.py — command-line interface for RecallQueue.

Usage:
    python main.py add LC0001 "Two Sum" --difficulty easy
    python main.py review LC0001 pass
    python main.py due
    python main.py stats
"""
from __future__ import annotations

import argparse
from datetime import datetime

from .models import Problem
from .storage import load_queue, save_queue

DEFAULT_DATA_PATH = "data/problems.json"


def cmd_add(args: argparse.Namespace) -> None:
    q = load_queue(args.data)
    if any(p.problem_id == args.problem_id for p in q.all_problems()):
        print(f"Problem {args.problem_id} is already tracked.")
        return
    p = Problem(problem_id=args.problem_id, name=args.name, difficulty=args.difficulty)
    q.add_problem(p)
    save_queue(q, args.data)
    print(f"Added {args.problem_id} ({args.name}). Next review: {p.next_review_time(q.threshold).date()}")


def cmd_review(args: argparse.Namespace) -> None:
    q = load_queue(args.data)
    success = args.result == "pass"
    problem = q.review(args.problem_id, success, now=datetime.utcnow())
    save_queue(q, args.data)
    print(
        f"Recorded {args.result} for {args.problem_id}. "
        f"New stability: {problem.stability:.2f} days. "
        f"Next review: {problem.next_review_time(q.threshold).date()}"
    )


def cmd_due(args: argparse.Namespace) -> None:
    q = load_queue(args.data)
    due = q.due_problems(datetime.utcnow())
    if not due:
        print("Nothing due today.")
        return
    print(f"{len(due)} problem(s) due (retention < {q.threshold}):")
    for problem, retention in due:
        print(
            f"  {problem.problem_id:>8}  {problem.name:<40}  "
            f"retention={retention:.3f}  stability={problem.stability:.2f}d"
        )


def cmd_stats(args: argparse.Namespace) -> None:
    q = load_queue(args.data)
    problems = q.all_problems()
    print(f"Tracking {len(problems)} problems.")
    for p in sorted(problems, key=lambda p: p.next_review_time(q.threshold)):
        print(
            f"  {p.problem_id:>8}  {p.name:<40}  reviews={p.review_count:>2}  "
            f"stability={p.stability:>6.2f}d  next_due={p.next_review_time(q.threshold).date()}"
        )


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="recallqueue", description="Forgetting-curve LeetCode review scheduler.")
    parser.add_argument("--data", default=DEFAULT_DATA_PATH, help="path to the JSON state file")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="track a new problem")
    p_add.add_argument("problem_id")
    p_add.add_argument("name")
    p_add.add_argument("--difficulty", default="medium")
    p_add.set_defaults(func=cmd_add)

    p_review = sub.add_parser("review", help="record a review outcome")
    p_review.add_argument("problem_id")
    p_review.add_argument("result", choices=["pass", "fail"])
    p_review.set_defaults(func=cmd_review)

    p_due = sub.add_parser("due", help="list problems due for review")
    p_due.set_defaults(func=cmd_due)

    p_stats = sub.add_parser("stats", help="show all tracked problems")
    p_stats.set_defaults(func=cmd_stats)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
