#!/usr/bin/env python3
"""
benchmark.py — runtime and memory measurements for RecallQueue on
representative data (n = 2000 synthetic problems, a realistic size for a
few years of daily LeetCode practice).

Methodology: time.perf_counter() for wall-clock timing (best of 3 for the
per-call figures), tracemalloc for peak Python-heap memory. Run:
    python benchmark.py
"""
import random
import statistics
import time
import tracemalloc
from datetime import datetime, timedelta

from recallqueue.models import Problem
from recallqueue.queue import RecallQueue

N = 2000
THRESHOLD = 0.85
BASE_TIME = datetime(2026, 7, 1)


def make_problems(n):
    rng = random.Random(42)
    problems = []
    for i in range(n):
        stability = rng.uniform(0.5, 10.0)
        last_review = BASE_TIME - timedelta(days=rng.uniform(0, 5))
        problems.append(Problem(problem_id=f"LC{i:04d}", name=f"Problem {i}",
                                 stability=stability, last_review=last_review))
    return problems


def time_it(fn, repeats=3):
    samples = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        samples.append(time.perf_counter() - t0)
    return min(samples), statistics.mean(samples)


def main():
    print(f"RecallQueue benchmark — n = {N} problems\n")

    tracemalloc.start()

    # 1. Bulk build: O(n)
    problems = make_problems(N)
    t0 = time.perf_counter()
    q = RecallQueue()
    q.build(problems, threshold=THRESHOLD)
    build_ms = (time.perf_counter() - t0) * 1000
    _, build_peak = tracemalloc.get_traced_memory()
    print(f"build() over n={N}:          {build_ms:8.3f} ms   peak so far {build_peak/1024:8.2f} KB")

    # 2. N sequential review() calls: O(log n) each
    rng = random.Random(7)
    review_args = [(f"LC{i:04d}", rng.random() > 0.3, BASE_TIME + timedelta(days=rng.uniform(0, 10)))
                    for i in range(N)]

    def run_reviews():
        for pid, success, now in review_args:
            q.review(pid, success, now=now)

    t0 = time.perf_counter()
    run_reviews()
    reviews_ms = (time.perf_counter() - t0) * 1000
    _, review_peak = tracemalloc.get_traced_memory()
    print(f"{N} x review():              {reviews_ms:8.3f} ms total   "
          f"{(reviews_ms * 1000 / N):6.2f} us/call   peak {review_peak/1024:8.2f} KB")

    # 3. peek_next(): O(1) amortized
    best, mean = time_it(lambda: q.peek_next(), repeats=5)
    print(f"peek_next() (x5, best/mean): {best*1e6:8.2f} / {mean*1e6:8.2f} us")

    # 4. due_problems(): O(k log n) scan
    t0 = time.perf_counter()
    due = q.due_problems(now=BASE_TIME + timedelta(days=20))
    due_ms = (time.perf_counter() - t0) * 1000
    print(f"due_problems() scan:         {due_ms:8.3f} ms   ({len(due)} due out of {N})")

    current, peak = tracemalloc.get_traced_memory()
    print(f"\nFinal live memory: {current/1024:.2f} KB   Peak memory: {peak/1024:.2f} KB")
    tracemalloc.stop()


if __name__ == "__main__":
    main()
