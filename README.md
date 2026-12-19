# 32 Road Networks — Packed-Int Multi-Source Dijkstra for 32 Maps, 5000 Nodes, 25000 Roads

[![make.fun · u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/xiaoxiao87ns/makefun-road32/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/xiaoxiao87ns/makefun-road32/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

A single-file, standard-library-only Python 3 entry for the make.fun bounty
"32 Road Networks: Fastest Python Shortest Paths". Each run reads one input
file holding up to 32 directed road networks and, for every network, reports
how many nodes are reachable from the nearest hub and the sum of those
shortest distances. Ranking is by CPU time, so the implementation is a
multi-source Dijkstra stripped of every avoidable Python-level cost:
packed-integer roads, packed-integer heap entries, streaming integer
parsing, and a bytearray visited set.

## Input format

```
T
N M S
hub_1 hub_2 ... hub_S
u v w        (M lines, directed road u -> v with weight w)
...          (T networks total)
```

Constraints: `1 <= T <= 32`, `N <= 5000`, `M <= 25000`, `S <= 10`,
`0 <= w <= 10^6`. Node ids are 0-based. Self-loops, parallel roads and
zero-weight roads are allowed; some nodes may be unreachable.

## Output format

One line per network:

```
<reachable node count, hubs included> <sum of shortest distances>
```

## Algorithm

Weights are non-negative, so one multi-source Dijkstra per network (all
hubs seeded at distance 0) settles every reachable node exactly once:
`O((N + M) log N)` time, `O(N + M)` memory. The speed comes from the
representation, detailed in [docs/strategy.md](docs/strategy.md):

- integers stream from `map(int, data.split())`, roads read three at a
  time via `zip(it, it, it)` — no giant intermediate list;
- each road is one packed int `(to << 20) | weight`;
- each heap entry is one packed int `(dist << 13) | node`, so heap
  comparisons are single-int compares;
- a `bytearray` marks finalized nodes, skipping stale heap entries and
  roads into settled nodes with one byte test;
- the count and distance sum accumulate as nodes finalize, and the search
  stops as soon as every node is settled.

## Running locally

The judge runs `python3 -P -s main.py`, reads the single `.in` file from
`/input`, and writes the matching `.out` file to `/output` (the
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` environment variables override
those directories). With no input directory present it falls back to
stdin/stdout, which is handy for local checks:

```sh
printf '1\n5 6 2\n0 3\n0 1 4\n1 2 2\n3 2 1\n2 4 5\n0 4 10\n3 1 10\n' | python3 -P -s main.py
# 5 11
```

## Verification

- All three kit examples (`ex1-brief`, `ex2-edges`, `p1-practice`) match
  the reference outputs exactly.
- 62 randomized small cases (zero weights, parallel roads, self-loops,
  disconnected graphs, duplicate hubs, empty road sets) match a naive
  Bellman-Ford reference.
- A maximal synthetic input (32 networks x 5000 nodes x 25000 roads,
  13.2 MB) runs in about 1.0 s end-to-end on the build machine, down from
  about 1.34 s for the first straightforward version.
