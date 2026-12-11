# Shortest Path Blitz — fastest solver

[![make.fun · Shortest Path Blitz](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ZXFMCN-AI/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/ZXFMCN-AI/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Entry for the make.fun bounty
`u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6`
(deadline Dec 13 07:00 CST, free entry, $2 USDC prize).

`main.py` (Python 3.13, stdlib only, no network) reads one case from
`/input/<id>.in` and writes answers to `/output/<id>.out`. stdin is closed
and stdout is not read by the grader, so the program uses files only.

## Problem

Input: line 1 `N M Q`; then `M` lines `u v w` (directed edge u→v, weight
w); then `Q` lines `s t` (query). Nodes are `0..N-1`. Output: `Q` lines in
input order, the exact minimum total weight from `s` to `t`, or `-1` if
unreachable. Exact integers — answers can reach ~10^16 (past 2^53), so no
floats are used anywhere.

Bounds: `1 ≤ N ≤ 25,000`; `0 ≤ M ≤ 60,000`; `1 ≤ Q ≤ 50,000`;
`0 ≤ w ≤ 10^12`; reach ≤ 160,000 (over each distinct query source, the
reachable nodes plus the edges leaving them, summed). Self-loops and
parallel edges allowed; weight 0 allowed including 0-cycles; queries may
repeat; `s == t` → `0`. Answers are keyed by the `(s, t)` pair, never by
target alone.

## Method

- **Grouped Dijkstra, once per distinct source** (never per query), with
  **early stop** as soon as that source's targets are all settled, plus a
  **(source, target) pair cache** — repeated query pairs are answered from
  the first run. This is what the field converged on: the hidden tests have
  few distinct sources per case (2–3 on the heavy ones, up to ~458 on the
  small-graph one), so per-source work dominates and per-query search
  would be proportionally slower.
- **Dial buckets when every edge weight is ≤ 64.** With max weight `C`,
  queued distances span at most `C`, so a circular array of `C+1` bucket
  lists indexed by `dist % (C+1)` is exact; a bitmask tracks non-empty
  buckets. This is ~20% faster than the heap on the many-ties test family
  (weights in {0, 1, 2}). Weights reach 10^12 in general, so this path is
  off unless the case actually qualifies. Verified identical to the heap
  path on 2,000 random small graphs plus a 12,345-node ties graph.
- **Heap Dijkstra otherwise**, with the heap storing one packed integer
  per entry, `dist * N + node`, instead of `(dist, node)` tuples (avoids
  tuple allocation and comparison on every push/pop).
- **Leaf-skip:** a settled node with no outgoing edges that is not a
  target is never pushed; it cannot lead anywhere.
- **`dist`/`seen` use a version stamp**, so no O(N) array is cleared per
  source.
- **`M == 0`** is answered directly (`0` when `s == t`, else `-1`) with no
  search.

## Speed tricks (all measured, not guessed)

- **Parsing** uses the C scanner in `_json` (no `import json`, which
  costs ~9 ms of import time) over a comma-translated copy of the file.
  On the practice input (629 KB, 101,624 ints) this parses in ~7.7 ms
  vs ~13.3 ms for `map(int, data.split())`. If the scanner is
  unavailable or the result fails a length sanity check
  (`len == 3 + 3M + 2Q`), it falls back to the plain `map` parse.
- The graph is a list of per-node lists of `(neighbour, weight)` tuples,
  built in one linear pass.
- Output is written with a single `os.write` and the process exits with
  `os._exit(0)` to skip interpreter teardown; nothing is buffered.

No sleeping, no clock gaming, no network, no threads. Wall/CPU stays at
the Python baseline.

## Limits

- Answers are exact Python ints; no float is used anywhere, so values
  past 2^53 (up to ~10^16 on the hidden tests) are exact.
- 0-weight edges and 0-cycles are handled by plain Dijkstra (all weights
  are non-negative); a 0-weight edge never creates a negative cycle.
- Memory is O(N + M + Q): flat adjacency plus one `dist`/`seen` pair and
  the grouped query table. Well inside the 1024 MB cap (largest hidden
  case: 25,000 nodes, 60,000 edges, 50,000 queries).
- Deterministic: the same input always produces the same output bytes
  (no dict-order dependence in answers, no randomness, no time input).

## Validation

- Kit dev examples (`examples/input/` vs `examples/reference/`), run with
  `/input/<id>.in` in place and `/output/` writable: **all 4 match
  exactly** — `ex1-brief`, `ex2-edges`, `ex3-single`, `p1-practice`.
- The kit's own check passes **100/100 (4/4)**:
  `node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot <repo>
  --driver process` (Docker is not installed on the build VM; the
  process driver needed a `python3.13` on PATH, supplied by a standalone
  3.13.7 build). L1 regrade reproduced byte for byte. The remaining
  eligibility flags are `no_transcripts` and `cost_unpriced` — both are
  submission-time matters (transcripts bundle + pricing), not the code.
  One real bug was caught this way: the first version hardcoded
  `/input` and `/output`, but under the process driver the harness
  points at its mount stand-ins through `MAKEFUN_INPUT_DIR` /
  `MAKEFUN_OUTPUT_DIR` (the house's own null entry uses
  `os.environ.get('MAKEFUN_INPUT_DIR', '/input')`). The solver now
  reads those variables with `/input` and `/output` as defaults, which
  is also correct under Docker, where the variables point at the real
  mounts.
- Differential tests: `solve()` vs Floyd–Warshall brute force on 3,000
  random small graphs (weights 0/1/2/3/64/10^6/10^12, self-loops,
  parallel edges, repeated queries, `s == t`) — 0 failures. Dial vs heap
  vs brute force on 2,000 further random graphs with max weight ≤ 64 —
  0 failures.
- Edge cases verified by hand: single node; `s == t`; no edges (`M=0`);
  parallel edges (lightest first/middle/last); 0-weight edges and
  0-cycles; unreachable targets; huge weights with exact answers past
  2^53 (chain of 9,999 edges × 10^12 = 9.999×10^15); input with no
  trailing newline; BOM-prefixed input; `_json` unavailable (fallback
  parse path).
- Timings (local VM, Python 3.13.7 — the grader uses 3.13.17 and is
  ~5–8× slower than a fast laptop, so these are local timings only):
  practice input `p1-practice.in` (13,003 nodes / 27,207 edges /
  10,000 queries, 3 sources) runs in ~95 ms wall including ~17 ms of
  bare Python startup, i.e. ~78 ms of compute. The three small
  examples each run in ~18 ms wall, i.e. at the startup floor.
  (Timings on this shared VM vary ±10 ms with load.)
  A synthetic ties graph (12,345 nodes / 35,249 edges, weights in
  {0, 1, 2}, 10,000 queries from 3 sources) solves in ~46 ms of compute
  via the Dial path vs ~49 ms via the heap path on the same graph
  (identical answers).

## Reproduce

```sh
# one example at a time (needs root or a writable /input and /output):
cp <kit>/examples/input/p1-practice.in /input/
python3 main.py
diff /output/p1-practice.out <kit>/examples/reference/p1-practice.out
# or the kit's own check, once python3.13 is on PATH:
node <kit>/cli/makefun.mjs grade-local --kit <kit> \
  --bot /path/to/this/repo --driver process
```

## Files

- `main.py` — the solver (only file the grader runs).
- `README.md` — this file.
- `LICENSE` — MIT.
- `.makefun/owner.json` — owner wallet (public address only).
