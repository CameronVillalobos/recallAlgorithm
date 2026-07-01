# RecallQueue

A LeetCode review scheduler driven by a forgetting-curve priority queue.

## Problem

Solving a LeetCode problem once isn't enough — retention decays over time
following the Ebbinghaus forgetting curve `R(t) = e^(-t/S)`, where `R` is
retention, `t` is elapsed days, and `S` is a personal stability constant.
RecallQueue tracks solved problems in a min-heap keyed on each problem's
predicted next-review time, so the problem due soonest is always at the top.
A successful review doubles `S` (pushing the next review further out); a
failed review halves it (pulling the next review sooner).

## Requirements

- Python 3.10+ (standard library only for the core package)
- `pytest` for running the test suite (see `requirements.txt`)

## Setup

```bash
git clone https://github.com/CameronVillalobos/recallAlgorithm.git
cd recallAlgorithm
pip install -r requirements.txt
python3 seed.py        # loads data/sample_problems.json -> data/problems.json
```

## Usage

```bash
python3 main.py add LC0001 "Two Sum" --difficulty easy   # track a new problem
python3 main.py review LC0001 pass                       # record a review outcome
python3 main.py due                                       # list problems due today
python3 main.py stats                                      # show all tracked problems
```

Or via the Makefile:

```bash
make seed    # reproduce the demo state
make run     # python3 main.py due
make test    # run the pytest suite
make bench   # run the runtime/memory benchmark
```

## Project layout

```
recallqueue/
  models.py     Problem dataclass + retention/scheduling math
  queue.py      RecallQueue min-heap (lazy deletion)
  storage.py    JSON persistence
  cli.py        argparse command-line interface
main.py         entry point (python main.py ...)
seed.py         loads data/sample_problems.json into a fresh state file
benchmark.py    runtime/memory measurements on n=2000 synthetic problems
data/sample_problems.json   30 representative LeetCode problems (reproducible input data)
tests/test_recallqueue.py   pytest suite
```

## Complexity

| Operation        | Time       | Notes                                   |
|------------------|------------|------------------------------------------|
| `build(n items)` | O(n)       | `heapq.heapify`                          |
| `add_problem`    | O(log n)   | single heap push                         |
| `review`         | O(log n)   | invalidate old entry, push updated entry |
| `peek_next`      | O(1) amortized | skips stale entries lazily           |
| `due_problems`   | O(k log n) | k = number of problems currently due     |

Space is O(n).

## Testing

```bash
make test
```

7 tests cover: stability doubling on success, stability halving with a floor
on repeated failure, threshold/ordering correctness in `due_problems`, heap
consistency under repeated lazy-deletion updates, bulk `build()` vs.
sequential `add_problem()` parity, empty-queue safety, and the retention
formula against its closed-form solution.

## License

MIT
