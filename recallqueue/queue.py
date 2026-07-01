"""
queue.py — RecallQueue: a min-heap priority queue keyed on next-review time.

Uses the standard heapq "lazy deletion" idiom (see the Python docs' Priority
Queue Implementation Notes): rather than reordering the heap in place when a
problem's schedule changes, we push a fresh entry and mark the old one
removed. Stale entries are discarded lazily whenever they surface at the top.

Complexity (n = number of tracked problems):
    build()        O(n)       heapq.heapify over n entries
    add_problem()  O(log n)   single heap push
    review()       O(log n)   invalidate old entry + push updated entry
    peek_next()    O(1) amortized
    due_problems() O(k log n) for k problems currently due
"""
from __future__ import annotations

import heapq
import itertools
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from .models import Problem

_REMOVED = "<removed>"


class RecallQueue:
    def __init__(self) -> None:
        self._heap: List[list] = []                 # [timestamp, seq, problem_id | _REMOVED]
        self._entry_finder: Dict[str, list] = {}     # problem_id -> live heap entry
        self._problems: Dict[str, Problem] = {}
        self._counter = itertools.count()            # tie-breaker for equal timestamps
        self.threshold = 0.85

    # ---- construction ---------------------------------------------------

    def build(self, problems: Iterable[Problem], threshold: float = 0.85) -> None:
        """Bulk-load problems in O(n) via heapq.heapify."""
        self.threshold = threshold
        self._problems = {}
        self._entry_finder = {}
        raw: List[list] = []
        for p in problems:
            self._problems[p.problem_id] = p
            entry = [p.next_review_time(threshold), next(self._counter), p.problem_id]
            self._entry_finder[p.problem_id] = entry
            raw.append(entry)
        heapq.heapify(raw)
        self._heap = raw

    # ---- mutation ---------------------------------------------------------

    def add_problem(self, problem: Problem) -> None:
        """Insert a single new problem. O(log n)."""
        self._problems[problem.problem_id] = problem
        self._push(problem)

    def _push(self, problem: Problem) -> None:
        entry = [problem.next_review_time(self.threshold), next(self._counter), problem.problem_id]
        self._entry_finder[problem.problem_id] = entry
        heapq.heappush(self._heap, entry)

    def _invalidate(self, problem_id: str) -> None:
        old_entry = self._entry_finder.pop(problem_id, None)
        if old_entry is not None:
            old_entry[2] = _REMOVED

    def review(self, problem_id: str, success: bool, now: Optional[datetime] = None) -> Problem:
        """Record a review outcome, reschedule, and re-heapify. O(log n)."""
        now = now or datetime.utcnow()
        problem = self._problems[problem_id]
        self._invalidate(problem_id)
        problem.apply_review(success, now)
        self._push(problem)
        return problem

    # ---- queries ------------------------------------------------------------

    def peek_next(self) -> Optional[Problem]:
        """Return the problem due soonest, without removing it. O(1) amortized."""
        while self._heap and self._heap[0][2] == _REMOVED:
            heapq.heappop(self._heap)
        if not self._heap:
            return None
        return self._problems[self._heap[0][2]]

    def due_problems(self, now: Optional[datetime] = None) -> List[Tuple[Problem, float]]:
        """
        Return every problem whose scheduled review time has arrived (soonest
        first), as (problem, current_retention) pairs. Entries are popped to
        skip stale ones, then pushed back unchanged: nothing is rescheduled
        until an explicit review() call is recorded, so re-running this
        without reviewing shows the same problems again.
        """
        now = now or datetime.utcnow()
        popped: List[list] = []
        while self._heap and self._heap[0][0] <= now:
            entry = heapq.heappop(self._heap)
            if entry[2] == _REMOVED:
                continue
            popped.append(entry)

        due = [(self._problems[e[2]], self._problems[e[2]].retention(now)) for e in popped]
        for entry in popped:
            heapq.heappush(self._heap, entry)
            self._entry_finder[entry[2]] = entry

        due.sort(key=lambda pair: pair[0].next_review_time(self.threshold))
        return due

    def all_problems(self) -> List[Problem]:
        return list(self._problems.values())

    def __len__(self) -> int:
        return len(self._entry_finder)
