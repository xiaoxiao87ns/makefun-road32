# Optimization Strategy

## The problem in one line

Up to 32 directed graphs, each up to 5000 nodes / 25000 roads / 10 hubs,
weights in `[0, 10^6]`. Per graph: reachable count from the nearest hub
plus the sum of shortest distances. All 14 hidden tests must pass, then
ranking is pure CPU time, so this is a constant-factor fight inside
CPython, not an asymptotics fight: multi-source Dijkstra with a binary
heap is `O((N + M) log N)` and nothing in the standard library beats it
for non-negative weights up to 10^6 (Dial's bucket queue would need a
distance range up to ~5 x 10^9; a Python-level radix heap loses to the
C-accelerated `heapq` on every operation).

## Where the time actually goes

Profiling a maximal input (32 x 5000 x 25000, 13.2 MB of text) showed
three roughly equal costs: integer parsing (~1/3), adjacency building,
and the Dijkstra relaxation loop. Each got one targeted change between
v1 and v2; the algorithm itself never changed.

## v1 — straightforward baseline

- `nums = list(map(int, data.split()))`, index cursor over the list.
- Adjacency as lists of `(to, weight)` tuples.
- Heap entries as `(dist, node)` tuples.
- `dist` list of `None`/int; final scan of `dist` for count and sum.

Correct on all kit examples and on 62 randomized cases checked against a
naive Bellman-Ford (zero weights, parallel roads, self-loops,
disconnected graphs, duplicate hubs). But tuple creation and tuple
comparison dominated dense inputs.

## v2 — packed ints everywhere (shipped)

1. **Streaming parse.** Integers are consumed directly from
   `map(int, data.split())`; roads are read with the `zip(it, it, it)`
   triple trick. No 2.4-million-element intermediate list on maximal
   inputs. (A `m == 0` guard keeps the zip from eating the next graph's
   header.)
2. **Packed roads.** Each road is a single int `(to << 20) | weight`
   (weight < 2^20 by spec). Adjacency lists hold plain ints; building
   them creates no tuples. This was the single biggest win.
3. **Packed heap entries.** `(dist << 13) | node` (node < 8192 by spec),
   so `heapq` compares single ints instead of tuples.
4. **Bytearray finalized set.** One byte test skips stale heap entries
   and roads into already-settled nodes (whose distance can never
   improve, zero weights included, since settled distance <= current
   distance <= any candidate through it).
5. **Accumulate on finalize.** Reachable count and distance sum are
   tallied as nodes settle — no final `O(N)` scan — and the search stops
   the moment all `N` nodes are settled instead of draining stale heap
   entries.
6. **Localized hot functions.** `heapq.heappush` / `heappop` are bound to
   locals once; only `heapq`, `os`, `sys` are imported, keeping startup
   (which counts) minimal.

Variants measured and rejected: CSR flat arrays (index-loop iteration
loses to list-of-lists), skipping self-loops at build time (the extra
branch costs more than the saved relaxation), tuple adjacency with only
the heap packed (tuple creation still dominates), and a seen-guard-free
relaxation loop (slightly slower on dense inputs, equal on the kit
practice file).

## Measured results (build machine, Python 3.12, best of repeated runs)

In-process `solve()` on a maximal 32 x (5000, 25000) input, weights up
to 10^6: v1 ~1270 ms -> v2 ~907 ms (about 29% faster). Kit practice
file: v1 ~46.5 ms -> v2 ~44 ms.

End-to-end subprocess (`python3 -P -s main.py`, stdin mode, best of 3):

| Input | v1 | v2 |
|---|---|---|
| 32 x (5000, 25000), w <= 10^6, 13.2 MB | 1340 ms | 997 ms |
| 32 x (5000, 25000), w <= 10, 9.3 MB | 1224 ms | 868 ms |
| 32 x (5000, 25000), 50% zero weights | 1410 ms | 980 ms |
| 1 x (5000, 25000) | 66 ms | 60 ms |
| kit `p1-practice` | 111 ms | 82 ms |
| kit `ex2-edges` | 46 ms | 36 ms |
| kit `ex1-brief` | 34 ms | 28 ms |

## Correctness checks

- All three kit examples match the reference outputs byte-for-byte, in
  both stdin mode and `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` mode.
- 62 randomized small cases (including zero-weight, parallel and
  self-loop roads, disconnected graphs, duplicate hubs, `M = 0`,
  `N = 1`) match a naive Bellman-Ford reference exactly.
- Packed-field bounds rely only on the stated spec limits
  (`N <= 5000 < 8192`, `w <= 10^6 < 2^20`); distances fit comfortably in
  Python ints regardless.
