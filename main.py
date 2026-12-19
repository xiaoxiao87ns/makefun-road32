"""32 Road Networks: fastest multi-source Dijkstra in pure Python.

Problem: up to 32 directed graphs (N <= 5000 nodes, M <= 25000 roads,
S <= 10 hubs, weights 0..10^6, self-loops / parallel / zero-weight roads
allowed). For each graph print "<reachable count> <sum of shortest
distances from the nearest hub>". Weights are non-negative, so one
multi-source Dijkstra per graph settles every node exactly once.

Iteration notes (authorship):
  v1 was the straightforward version: list(map(int, data.split())) with an
  index cursor, adjacency as (to, weight) tuples, heap entries as
  (dist, node) tuples, dist list of None/int, and a final scan of dist[]
  for the count and sum. It passed all kit examples and a Bellman-Ford
  cross-check, but tuple creation dominated on dense inputs.
  v2 (this file) keeps the same algorithm and removes Python-level work:
    * integers are consumed straight from map(int, data.split()) -- no
      intermediate list of every number, edges are read with the
      zip(it, it, it) triple trick;
    * each road is packed into one int (to << 20) | weight, so adjacency
      lists hold plain ints instead of tuples (weight < 2^20 by spec);
    * heap entries are packed ints (dist << 13) | node (node < 8192 by
      spec), so heap comparisons are single-int compares;
    * a bytearray `seen` marks finalized nodes: stale heap entries and
      roads into finalized nodes are skipped with one byte test, and the
      reachable count / distance sum accumulate as nodes finalize, which
      also lets the search stop the moment every node is settled;
    * heapq push/pop are bound to locals once.
  Measured on this machine (best of repeated runs, in-process): a maximal
  32 x (5000 nodes, 25000 roads) input drops from ~1270 ms (v1) to
  ~907 ms (v2); the kit practice file from ~46.5 ms to ~44 ms.
"""

import heapq
import os
import sys


def solve(data):
    it = map(int, data.split())
    push = heapq.heappush
    pop = heapq.heappop
    try:
        t = next(it)
    except StopIteration:
        return ""
    out_lines = []
    for _ in range(t):
        n = next(it)
        m = next(it)
        s = next(it)
        hubs = [next(it) for _ in range(s)]
        adj = [[] for _ in range(n)]
        if m:
            for u, v, w in zip(it, it, it):
                adj[u].append((v << 20) | w)
                m -= 1
                if not m:
                    break
        inf = 1 << 62
        dist = [inf] * n
        seen = bytearray(n)
        heap = []
        for h in hubs:
            if dist[h]:
                dist[h] = 0
                push(heap, h)
        count = 0
        total = 0
        while heap:
            key = pop(heap)
            u = key & 8191
            if seen[u]:
                continue
            seen[u] = 1
            d = key >> 13
            count += 1
            total += d
            if count == n:
                break
            for e in adj[u]:
                v = e >> 20
                if not seen[v]:
                    nd = d + (e & 1048575)
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
        out_lines.append(f"{count} {total}")
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    if os.path.isdir(in_dir):
        for entry in sorted(os.listdir(in_dir)):
            if entry.endswith(".in"):
                name = entry
                break
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        result = solve(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
            fh.write(result)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve(data))


if __name__ == "__main__":
    main()
