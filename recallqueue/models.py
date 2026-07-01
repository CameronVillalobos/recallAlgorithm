"""
models.py — core data model for RecallQueue.

Implements the Ebbinghaus forgetting-curve retention function
    R(t) = e^(-t / S)
where R is the fraction of material retained, t is elapsed days since the
last review, and S is a personal "stability" constant (in days) that grows
when a recall succeeds and shrinks when it fails.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List

MIN_STABILITY_DAYS = 0.5    # floor: prevents a due date from landing in the past
MAX_STABILITY_DAYS = 365.0  # ceiling: caps how far a problem can drift out


@dataclass
class Problem:
    """A single tracked LeetCode problem and its review history."""

    problem_id: str
    name: str
    difficulty: str = "medium"
    stability: float = 1.0                       # S, in days
    last_review: datetime = field(default_factory=datetime.utcnow)
    review_count: int = 0
    history: List[dict] = field(default_factory=list)

    def retention(self, now: datetime) -> float:
        """R(t) = e^(-t / S): fraction of the material still retained at `now`."""
        elapsed_days = max((now - self.last_review).total_seconds() / 86400.0, 0.0)
        return math.exp(-elapsed_days / self.stability)

    def next_review_time(self, threshold: float) -> datetime:
        """
        Timestamp at which retention is predicted to decay to `threshold`.
        Solve R(t) = e^(-t/S) = threshold for t:  t = -S * ln(threshold)
        """
        days_until_due = -self.stability * math.log(threshold)
        return self.last_review + timedelta(days=days_until_due)

    def apply_review(self, success: bool, now: datetime) -> None:
        """Update stability after a review outcome and reset the review clock."""
        if success:
            self.stability = min(self.stability * 2.0, MAX_STABILITY_DAYS)
        else:
            self.stability = max(self.stability / 2.0, MIN_STABILITY_DAYS)
        self.history.append({
            "timestamp": now.isoformat(),
            "success": success,
            "stability_after": self.stability,
        })
        self.last_review = now
        self.review_count += 1
