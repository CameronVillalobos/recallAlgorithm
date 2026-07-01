"""
test_recallqueue.py — pytest suite for RecallQueue.

Uses fixed, explicit `now` timestamps throughout (never datetime.utcnow())
so every test is fully deterministic and reproducible on any machine.
"""
import math
from datetime import datetime, timedelta

import pytest

from recallqueue.models import MAX_STABILITY_DAYS, MIN_STABILITY_DAYS, Problem
from recallqueue.queue import RecallQueue

T0 = datetime(2026, 1, 1)
THRESHOLD = 0.85


def make_problem(pid, stability=1.0, last_review=T0):
    return Problem(problem_id=pid, name=f"Problem {pid}", stability=stability, last_review=last_review)


# ---------------------------------------------------------------------------
# Case 1: a successful review doubles stability and pushes the due date later
# ---------------------------------------------------------------------------
def test_review_success_doubles_stability_and_reschedules_later():
    q = RecallQueue()
    p = make_problem("LC0001", stability=2.0)
    q.add_problem(p)

    due_before = p.next_review_time(THRESHOLD)
    q.review("LC0001", success=True, now=T0 + timedelta(days=1))

    assert p.stability == pytest.approx(4.0)          # doubled from 2.0
    assert p.review_count == 1
    due_after = p.next_review_time(THRESHOLD)
    assert due_after > due_before                      # rescheduled further out
    assert q.peek_next().problem_id == "LC0001"        # still the only entry


# ---------------------------------------------------------------------------
# Case 2: a failed review halves stability, with a floor, and reschedules sooner
# ---------------------------------------------------------------------------
def test_review_failure_halves_stability_with_floor():
    q = RecallQueue()
    p = make_problem("LC0002", stability=1.0)
    q.add_problem(p)

    q.review("LC0002", success=False, now=T0 + timedelta(hours=6))
    assert p.stability == pytest.approx(0.5)

    # Failing again should be clamped at MIN_STABILITY_DAYS, not go to 0.25
    q.review("LC0002", success=False, now=T0 + timedelta(hours=12))
    assert p.stability == pytest.approx(MIN_STABILITY_DAYS)


# ---------------------------------------------------------------------------
# Case 3: due_problems() respects the threshold and returns soonest-due first
# ---------------------------------------------------------------------------
def test_due_problems_orders_by_urgency_and_respects_threshold():
    q = RecallQueue()
    # Low stability -> decays past threshold quickly; high stability -> slowly.
    urgent = make_problem("LC0003", stability=0.5, last_review=T0)
    soon = make_problem("LC0004", stability=2.0, last_review=T0)
    far_out = make_problem("LC0005", stability=50.0, last_review=T0)
    q.build([urgent, soon, far_out], threshold=THRESHOLD)

    now = T0 + timedelta(days=3)  # enough for the two low-stability ones to decay
    due = q.due_problems(now)

    due_ids = [p.problem_id for p, _ in due]
    assert due_ids == ["LC0003", "LC0004"]             # far_out not due yet
    assert "LC0005" not in due_ids
    for _, retention in due:
        assert retention < THRESHOLD                   # actually below threshold
    # soonest-due (lowest stability) must be listed first
    assert due_ids[0] == "LC0003"


# ---------------------------------------------------------------------------
# Case 4: lazy deletion keeps the heap consistent after repeated reviews
# ---------------------------------------------------------------------------
def test_lazy_deletion_keeps_heap_consistent_after_repeated_reviews():
    q = RecallQueue()
    p = make_problem("LC0006", stability=1.0)
    q.add_problem(p)

    # Review the same problem many times in a row; each call invalidates the
    # previous heap entry and pushes a new one instead of mutating in place.
    now = T0
    for i in range(10):
        now += timedelta(hours=1)
        q.review("LC0006", success=(i % 2 == 0), now=now)

    # Only one live entry should remain for this problem, no stale duplicates.
    assert len(q) == 1
    live_entries = [e for e in q._heap if e[2] != "<removed>"]
    assert len(live_entries) == 1
    assert q.peek_next().problem_id == "LC0006"
    assert p.review_count == 10


# ---------------------------------------------------------------------------
# Case 5: bulk build() produces the same schedule as sequential add_problem()
# ---------------------------------------------------------------------------
def test_build_bulk_load_matches_sequential_add():
    problems_a = [make_problem(f"LC{i:02d}", stability=1.0 + i) for i in range(5)]
    q_build = RecallQueue()
    q_build.build(problems_a, threshold=THRESHOLD)

    problems_b = [make_problem(f"LC{i:02d}", stability=1.0 + i) for i in range(5)]
    q_seq = RecallQueue()
    q_seq.threshold = THRESHOLD
    for p in problems_b:
        q_seq.add_problem(p)

    assert len(q_build) == len(q_seq) == 5
    assert q_build.peek_next().problem_id == q_seq.peek_next().problem_id


# ---------------------------------------------------------------------------
# Case 6: empty queue behaves safely
# ---------------------------------------------------------------------------
def test_empty_queue_peek_and_due_are_safe():
    q = RecallQueue()
    assert q.peek_next() is None
    assert q.due_problems(T0) == []
    assert len(q) == 0


# ---------------------------------------------------------------------------
# Case 7: retention formula sanity check against the closed-form solution
# ---------------------------------------------------------------------------
def test_retention_formula_matches_closed_form():
    p = make_problem("LC0007", stability=4.0, last_review=T0)
    now = T0 + timedelta(days=4)
    expected = math.exp(-4.0 / 4.0)  # e^-1
    assert p.retention(now) == pytest.approx(expected)

    due = p.next_review_time(0.85)
    elapsed = (due - T0).total_seconds() / 86400.0
    assert p.retention(T0 + timedelta(days=elapsed)) == pytest.approx(0.85, rel=1e-6)
