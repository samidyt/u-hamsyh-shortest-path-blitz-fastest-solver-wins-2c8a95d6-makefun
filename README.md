[![make.fun](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/samidyt/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6-makefun/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/samidyt/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6-makefun/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

# Shortest Path Blitz: Fastest Solver

A fast exact single-source shortest path solver for large sparse directed
graphs with non-negative integer edge weights, written for the
[Shortest Path Blitz bounty](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
on make.fun. Python 3.13, standard library only.

## Input / output

- Grading: reads one case from `/input/<id>.in`, writes one answer per
  query to `/output/<id>.out`.
- Sample check: with no file in `/input`, reads standard input and writes
  standard output.

Input format: line 1 is `N M Q`. Then `M` lines `u v w` (a directed edge
from `u` to `v` of weight `w`), then `Q` lines `s t` (a query). Nodes are
numbered `0` to `N-1`. Output is one line per query, in input order: the
exact minimum total weight from `s` to `t`, or `-1` when unreachable.
`s == t` answers `0`. Weights are exact integers (answers can pass 2^53);
no floats anywhere.

## How it is fast

- One C-speed parse (`list(map(int, data.split()))`), one flat
  list-of-lists adjacency of `(v, w)` tuples.
- Queries grouped by source: one Dijkstra per distinct source, stopping
  as soon as that source's targets are all settled; duplicate `(s, t)`
  pairs answered from a per-source cache.
- Fresh distance list per source (C-speed fill) and a stamp list for
  target checks, so the hot loop is just `nd = d + w; if nd < dist[v]`.
- No edges at all: answers are `0` / `-1` with no search.
- Small weights (max <= 10000) and few sources: bucketed Dijkstra —
  buckets keyed by exact distance with a heap only over distinct
  distances, so thousands of nodes sharing a distance cost one heap push
  instead of one each. This is what makes the wide fan-out and the
  many-ties cases fast; the long chain and the many-sources cases keep
  the plain heap, where it wins.

## Verification

- All 4 public examples pass byte-for-byte against `examples/reference/`,
  in stdin mode and in file mode (`/input/<id>.in` -> `/output/<id>.out`
  under `bwrap` bind-mounts).
- Differential-tested against a plain per-source Dijkstra reference on
  800 random graphs (seeds 20261209, 777001, 31337): tiny/small/mid
  graphs, zero-heavy weights, parallel edges, self-loops, weights up to
  10^12, repeated query pairs, `s == t` — 0 mismatches.
- Benchmarks (this VM, Python 3.12, in-process, no interpreter startup):
  practice test ~85 ms, sparse ~83 ms, chain ~53 ms, fan-out ~101 ms,
  repeated pairs ~111 ms, ties ~59-69 ms, many-sources ~51-58 ms,
  road grid ~60-72 ms, no-edges ~0.5 ms. Against the plain reference
  Dijkstra: fan-out ~1.3x faster, ties ~1.6x faster, no-edges ~2.6x
  faster, the rest at parity within run-to-run noise.
