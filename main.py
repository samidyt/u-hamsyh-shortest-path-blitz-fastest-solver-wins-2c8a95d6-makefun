"""Shortest Path Blitz - fastest single-source shortest path solver.

Reads one case (N M Q, M directed edges u v w, Q queries s t) and writes
one line per query: the exact minimum total weight from s to t, or -1.

Grading mode: reads /input/<id>.in, writes /output/<id>.out (stdin is
closed when graded). Local mode: reads stdin, writes stdout.

Speed plan (all exact, integer arithmetic only):
  * one C-speed parse: list(map(int, data.split()))
  * queries grouped by source; one Dijkstra per distinct source, stopping
    as soon as that source's targets are all settled; duplicate (s, t)
    pairs answered from a per-source cache
  * fresh distance list per source (C-speed fill, cheaper than per-edge
    bookkeeping when a test has few sources)
  * M == 0: answers are 0 / -1 with no search at all
  * small weights (max <= 10000) and few sources: bucketed Dijkstra -
    buckets keyed by exact distance, a heap only over distinct distances,
    so many nodes sharing a distance cost one heap push, not one each
    (also covers every weight 0: a single bucket is pure reachability)
  * otherwise: heapq Dijkstra with a tight inner loop over a flat
    list-of-lists adjacency of (v, w) tuples
"""

import os
import sys
from heapq import heappop, heappush


def _channels():
    """Return (data_bytes, write_fn). File mode when /input holds a case."""
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        in_path = "/input/" + name
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        out_path = "/output/" + out_name
        with open(in_path, "rb") as f:
            data = f.read()

        def write(out):
            try:
                os.makedirs("/output", exist_ok=True)
            except OSError:
                pass
            with open(out_path, "wb") as f:
                f.write(out)

        return data, write
    data = sys.stdin.buffer.read()

    def write(out):
        sys.stdout.buffer.write(out)

    return data, write


def main():
    data, write = _channels()
    nums = list(map(int, data.split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    ans = [-1] * q
    if q == 0:
        write(b"")
        return

    # ---- queries grouped by source: {s: [(t, qi), ...]} ----
    by_src = {}
    base_q = 3 + 3 * m
    for qi in range(q):
        s = nums[base_q + 2 * qi]
        t = nums[base_q + 2 * qi + 1]
        if s == t:
            ans[qi] = 0
            continue
        lst = by_src.get(s)
        if lst is None:
            by_src[s] = [(t, qi)]
        else:
            lst.append((t, qi))
    if not by_src:
        write(("\n".join(map(str, ans)) + "\n").encode())
        return

    # ---- adjacency: list of lists of (v, w); also track max weight ----
    adj = [[] for _ in range(n)]
    max_w = 0
    for i in range(3, 3 + 3 * m, 3):
        w = nums[i + 2]
        if w > max_w:
            max_w = w
        adj[nums[i]].append((nums[i + 1], w))

    if m == 0:
        # No edges: only s == t is reachable, already answered 0.
        write(("\n".join(map(str, ans)) + "\n").encode())
        return

    tstamp = [0] * n  # per-source target marks

    if max_w <= 10000 and len(by_src) <= 32:
        _solve_bucketed(n, adj, by_src, ans, tstamp)
    else:
        _solve_heap(n, adj, by_src, ans, tstamp)

    write(("\n".join(map(str, ans)) + "\n").encode())


def _solve_heap(n, adj, by_src, ans, tstamp):
    INF = 1 << 62  # every true distance is far below this; INF never collides
    tmark = 0
    for s, qlist in by_src.items():
        # dedup targets: {t: [qi, ...]}; mark targets in tstamp as we go
        tmark += 1
        tmap = {}
        for t, qi in qlist:
            prev = tmap.get(t)
            if prev is None:
                tmap[t] = [qi]
                tstamp[t] = tmark
            else:
                prev.append(qi)
        remaining = len(tmap)
        dist = [INF] * n
        dist[s] = 0
        heap = [(0, s)]
        pop = heappop
        push = heappush
        while heap and remaining:
            d, u = pop(heap)
            if d != dist[u]:
                continue
            if tstamp[u] == tmark:
                hit = tmap.pop(u, None)
                if hit is not None:
                    for qi in hit:
                        ans[qi] = d
                    remaining -= 1
            for v, w in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    push(heap, (nd, v))


def _solve_bucketed(n, adj, by_src, ans, tstamp):
    INF = 1 << 62
    # Bucketed Dijkstra: buckets keyed by exact distance, a binary heap
    # only over the distinct distances that currently hold nodes. Exact
    # for non-negative integer weights: buckets are drained in increasing
    # distance order, and every relaxation lands at distance >= the one
    # being drained, so no processed distance can ever be re-created
    # (except distance d itself via a 0-weight edge, which just re-queues
    # d). Also covers max_w == 0 (a single bucket: pure reachability).
    tmark = 0
    for s, qlist in by_src.items():
        # dedup targets: {t: [qi, ...]}; mark targets in tstamp as we go
        tmark += 1
        tmap = {}
        for t, qi in qlist:
            prev = tmap.get(t)
            if prev is None:
                tmap[t] = [qi]
                tstamp[t] = tmark
            else:
                prev.append(qi)
        remaining = len(tmap)
        dist = [INF] * n
        dist[s] = 0
        bmap = {0: [s]}
        bh = [0]
        pop = heappop
        push = heappush
        bget = bmap.get
        while bh and remaining:
            d = pop(bh)
            bucket = bmap.pop(d)
            for u in bucket:
                if dist[u] != d:
                    continue
                if tstamp[u] == tmark:
                    hit = tmap.pop(u, None)
                    if hit is not None:
                        for qi in hit:
                            ans[qi] = d
                        remaining -= 1
                        if not remaining:
                            break
                for v, w in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        b = bget(nd)
                        if b is None:
                            bmap[nd] = [v]
                            push(bh, nd)
                        else:
                            b.append(v)


if __name__ == "__main__":
    main()
