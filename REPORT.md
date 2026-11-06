# Tabu search for a single-machine workflow

The problem is \(1|\mathrm{prec}|\sum_j T_j\) on the 31-job image-processing workflow in Appendix A. One job runs at a time, preemption is not allowed, processing times do not depend on the sequence, and a job is released as soon as its predecessors have finished. The objective is total tardiness \(T_j=\max(0,C_j-d_j)\). There are 38 direct precedences. On a single machine with no inserted idle time, a permutation respects the partial order if and only if every direct predecessor appears somewhere before its successor, so those 38 edges are the whole constraint set.

The sum of the processing times is 170, so every schedule has the same makespan. Eighteen of the due dates are at least 170, and those jobs are never tardy. A large part of the neighbourhood therefore has \(\Delta=0\).

## Code

`tabu.py` is the search. It takes processing times, due dates, a list of precedence edges, a tabu length \(L\), a threshold \(\gamma\), an iteration limit \(K\), and either the rejection method or the penalty method. None of those values is written into the acceptance rule. `instance.py` only stores Appendix A. `run_experiments.py` calls the search on that instance and writes the logs in `output/`.

A feasible starting schedule is built by Kahn's algorithm, always expanding the ready job of smallest index. Every edge in this workflow points from a lower index to a higher index, so that rule returns \(1,2,\ldots,31\), with total tardiness 337. The runs below do not use it. Sections 3.1 and 3.3 are started from the given

```text
1 2 3 6 13 5 12 17 7 4 10 14 9 8 18 21 11 16 15 20 19 22 24 23 25 26 27 28 29 30 31
```

which is feasible and has tardiness 341.

## Search rules

Neighbours are the \(n-1\) adjacent transpositions, scanned in positional order. The first admissible neighbour is accepted and the rest of that sweep is not built. The next iteration starts at the position after the accepted pair, wrapping around after the last position. This is the cyclic order used in Tutorial 3.

A neighbour that swaps jobs \(i\) and \(j\) is admissible when

\[
\Delta > -\gamma \quad\text{and}\quad (i,j)\notin T,
\]

or when its search cost is strictly smaller than the best search cost seen so far. \(\Delta\) is the current search cost minus the neighbour's search cost, as in the lecture pseudocode. The second test is the aspiration criterion. It overrides the tabu list, and the accepted pair is still written into the list. If the pair is already present, the old copy is removed first, so the tenure restarts. Problem 11 is the check for that restart: without it, the search cycles between `1 4 3 2` and `4 1 3 2`.

The tabu list stores unordered job pairs, not positions, and it keeps the \(L\) most recently accepted pairs. Costs on this instance are integers, so \(\Delta>-\gamma\) allows a worsening of at most \(\gamma-1\). In particular \(\gamma=0\) accepts only a strict improvement, while \(\gamma=1\) also accepts a move that leaves the cost unchanged.

Iteration 0 is the initial schedule. Each accepted move adds one to the iteration index, and the search stops when the index reaches \(K\). A run with parameter \(K\) therefore reports schedules \(x_0,\ldots,x_K\). That is the range printed for Problem 9, whose solution table ends at solution index 3 and does not explore the neighbourhood of that solution. The lecture line `until k > K` performs one extra sweep if \(k\) counts only the passes through the loop; the worked table fixes the count used here. The search also stops immediately if a full sweep of \(n-1\) neighbours is inadmissible. A neighbour is inadmissible when it is tabu and fails aspiration, when it fails the threshold, or when the rejection method skips it. The schedule returned is the feasible schedule of smallest true tardiness seen on the run, which is not always the last schedule.

`verify_tutorial.py` checks this reading against Problems 9, 10 and 11. Problem 9 ends at cost 408 on `1 4 2 3`. Problem 10 stops with the neighbourhood exhausted and returns `3 4 2 1` at cost 219. Problem 11 applies aspiration at the move into `4 1 3 2` and then rejects every neighbour, returning cost 189.

## Precedences

The rejection method discards any neighbour that breaks an edge and continues the sweep. It needs a feasible start, and every schedule it visits stays feasible.

The penalty method allows those neighbours. For each edge \(i\to j\), meaning \(i\) must precede \(j\),

\[
h_k(S)=\mathrm{pos}(i)-\mathrm{pos}(j).
\]

If \(i\) is before \(j\), then \(h_k\le -1\), so \(\max(0,h_k)=0\). If \(j\) is earlier, \(h_k\) is the number of positions by which the edge is violated. The search minimises

\[
g'(S)=\sum_j T_j+\lambda\sum_k\max(0,h_k(S))
\]

with the same \(\lambda>0\) on every edge. Threshold, aspiration and the internal \(g_{\mathrm{best}}\) all use \(g'\). The reported cost is still \(\sum T_j\), and only feasible schedules compete for it.

The position gap is used instead of a 0-1 indicator because a violated edge that is almost corrected and one that is twenty positions wrong would otherwise look the same. An adjacent swap that moves a predecessor one step forward reduces that term by 1 even while the edge is still broken, so from an infeasible start the penalty has a direction. On a feasible schedule an adjacent swap creates a gap of exactly 1 or creates none, so the two definitions would agree there. They do not agree on the earliest-due-date start used in section 3.3, whose total gap is 216.

## 3.1 Rejection, \(L=20\), \(\gamma=10\)

The same trajectory is cut off at \(K=10\), \(K=100\) and \(K=1000\). None of the three runs exhausts the neighbourhood.

| \(K\) | best total tardiness | iteration of that schedule |
|---:|---:|---:|
| 10 | 335 | 10 |
| 100 | 214 | 98 |
| 1000 | 188 | 877 |

The \(K=10\) schedule is

```text
1 3 6 13 5 12 17 7 4 10 14 2 9 8 18 21 11 16 15 20 19 22 24 23 25 26 27 28 29 30 31
```

The \(K=100\) schedule is

```text
1 5 7 3 10 14 12 2 8 6 13 18 16 9 4 11 20 21 23 22 26 15 24 28 19 25 17 27 29 30 31
```

The \(K=1000\) schedule is

```text
1 7 6 13 14 2 3 5 8 9 12 4 10 16 18 21 23 11 20 17 22 26 15 19 25 27 29 24 28 30 31
```

The opening iterations are almost all plateau moves. At iteration 0 the transposition of positions 1 and 2 is skipped, because job 1 must precede job 2. The transposition of positions 2 and 3 swaps jobs 2 and 3, has \(\Delta=0\), and is accepted. Iterations 1 to 8 keep sliding job 2 to the right at \(\Delta=0\). At iteration 9 that slide swaps jobs 2 and 14 and the tardiness falls from 341 to 335. The full neighbour lists are in `output/3.1/rejection_L20_gamma10_K1000.txt`.

The threshold is used. At iteration 20 the current tardiness is 300. After the precedence skip of jobs 25 and 27, swapping jobs 27 and 28 gives tardiness 305, so \(\Delta=-5\). Since \(-5>-10\) and the pair is not tabu, the worsening move is accepted. The recorded best stays 300.

Each later record is a feasible schedule whose tardiness is strictly smaller than every feasible schedule seen earlier.

| \(k\) | \(\sum T_j\) | schedule |
|---:|---:|---|
| 0 | 341 | `1 2 3 6 13 5 12 17 7 4 10 14 9 8 18 21 11 16 15 20 19 22 24 23 25 26 27 28 29 30 31` |
| 10 | 335 | `1 3 6 13 5 12 17 7 4 10 14 2 9 8 18 21 11 16 15 20 19 22 24 23 25 26 27 28 29 30 31` |
| 15 | 333 | `1 3 6 13 5 12 17 7 4 10 14 2 8 18 21 11 16 9 15 20 19 22 24 23 25 26 27 28 29 30 31` |
| 16 | 323 | `1 3 6 13 5 12 17 7 4 10 14 2 8 18 21 11 16 9 20 15 19 22 24 23 25 26 27 28 29 30 31` |
| 19 | 305 | `1 3 6 13 5 12 17 7 4 10 14 2 8 18 21 11 16 9 20 15 22 24 23 19 25 26 27 28 29 30 31` |
| 20 | 300 | `1 3 6 13 5 12 17 7 4 10 14 2 8 18 21 11 16 9 20 15 22 24 23 19 26 25 27 28 29 30 31` |
| 38 | 290 | `1 6 13 5 12 17 7 3 10 14 2 8 18 21 4 16 9 11 20 22 24 23 15 19 26 25 28 27 29 30 31` |
| 39 | 272 | `1 6 13 5 12 17 7 3 10 14 2 8 18 21 4 16 9 11 20 22 24 23 15 26 19 25 28 27 29 30 31` |
| 47 | 267 | `1 6 5 12 17 7 3 10 14 13 2 8 18 21 4 16 9 11 20 22 24 23 15 26 19 28 25 27 29 30 31` |
| 50 | 264 | `1 6 5 12 17 7 3 10 14 2 8 13 18 21 16 4 9 11 20 22 24 23 15 26 19 28 25 27 29 30 31` |
| 52 | 259 | `1 6 5 12 17 7 3 10 14 2 8 13 18 21 16 9 4 11 20 22 23 24 15 26 19 28 25 27 29 30 31` |
| 53 | 249 | `1 6 5 12 17 7 3 10 14 2 8 13 18 21 16 9 4 11 20 22 23 24 26 15 19 28 25 27 29 30 31` |
| 61 | 244 | `1 5 12 17 7 3 10 14 6 2 8 13 18 21 16 9 4 11 20 22 23 24 26 15 28 19 25 27 29 30 31` |
| 64 | 243 | `1 5 12 17 7 3 10 14 2 8 6 13 18 16 21 9 4 11 20 22 23 24 26 15 28 19 25 27 29 30 31` |
| 68 | 235 | `1 5 12 17 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 22 23 24 26 15 28 19 25 27 29 30 31` |
| 69 | 229 | `1 5 12 17 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 22 24 26 15 28 19 25 27 29 30 31` |
| 70 | 224 | `1 5 12 17 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 22 26 24 15 28 19 25 27 29 30 31` |
| 75 | 222 | `1 5 12 7 3 10 14 17 2 8 6 13 18 16 9 4 11 20 21 23 22 26 15 24 28 19 25 27 29 30 31` |
| 87 | 220 | `1 5 12 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 17 22 26 15 24 28 19 25 27 29 30 31` |
| 89 | 218 | `1 5 12 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 22 26 17 15 24 28 19 25 27 29 30 31` |
| 94 | 217 | `1 5 12 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 22 26 15 24 28 19 25 17 27 29 30 31` |
| 98 | 214 | `1 5 7 3 10 14 12 2 8 6 13 18 16 9 4 11 20 21 23 22 26 15 24 28 19 25 17 27 29 30 31` |
| 110 | 211 | `1 5 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 12 22 26 15 24 28 19 25 17 27 29 30 31` |
| 112 | 208 | `1 5 7 3 10 14 2 8 6 13 18 16 9 4 11 20 21 23 22 26 12 15 24 28 19 25 17 27 29 30 31` |
| 121 | 205 | `1 7 3 10 14 5 2 8 6 13 18 16 9 4 11 20 21 23 22 26 15 24 28 19 25 12 17 27 29 30 31` |
| 324 | 204 | `1 3 4 10 16 7 14 11 6 20 13 5 18 12 17 21 23 2 9 8 22 26 24 15 19 25 27 28 29 30 31` |
| 325 | 199 | `1 3 4 10 16 7 14 11 6 20 13 5 18 12 17 21 23 2 9 8 22 26 24 15 19 25 27 29 28 30 31` |
| 329 | 196 | `1 3 10 16 7 14 4 11 6 20 13 5 18 12 17 21 23 2 9 8 22 26 24 15 19 25 27 29 28 30 31` |
| 401 | 195 | `1 7 14 6 3 4 5 13 12 17 18 21 2 9 8 23 10 16 11 20 22 26 15 19 25 27 29 24 28 30 31` |
| 698 | 189 | `1 5 3 4 6 13 18 11 10 16 7 14 20 21 23 22 26 2 12 17 8 9 15 19 25 27 29 24 28 30 31` |
| 877 | 188 | `1 7 6 13 14 2 3 5 8 9 12 4 10 16 18 21 23 11 20 17 22 26 15 19 25 27 29 24 28 30 31` |

Most of the decrease, from 341 to 205, happens by iteration 121. The last 800 iterations buy only 17 more. The run has not stalled completely at \(K=1000\): the last improvement is at iteration 877, so a larger \(K\) could still move.

## 3.2 Varying \(\gamma\) and \(L\)

Rejection, \(K=1000\), same initial schedule. Entries are the best feasible tardiness.

| \(\gamma\backslash L\) | 1 | 2 | 5 | 10 | 20 | 40 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 257 | 257 | 257 | 257 | 257 | 257 |
| 1 | 158 | 158 | 158 | 158 | 158 | 158 |
| 5 | 170 | 170 | 170 | 170 | 158 | 168 |
| 10 | 198 | 198 | 198 | 198 | 188 | 178 |
| 20 | 260 | 260 | 260 | 260 | 196 | 178 |
| 50 | 260 | 260 | 260 | 260 | 196 | 178 |
| 100 | 260 | 260 | 260 | 260 | 196 | 178 |
| 500 | 260 | 260 | 260 | 260 | 196 | 178 |

The best cost found is 158. One schedule that attains it, from \(L=1\), \(\gamma=1\), is

```text
1 7 14 6 5 13 18 21 3 4 23 11 10 16 20 22 26 2 12 17 8 9 15 19 25 27 29 24 28 30 31
```

The same cost is reached for every \(L\) at \(\gamma=1\), and again at \(L=20\), \(\gamma=5\). Those runs produce four distinct permutations, so 158 is not a single isolated schedule. Logs are `output/3.2/grid_L*_gamma*.txt`.

\(\gamma\) and \(L\) do not act independently, and neither should be pushed up by default.

With \(\gamma=0\) every run dies at iteration 14 with cost 257, for every tabu length. Only strict improvements are legal. The first time the positional sweep finds none, the search stops. Aspiration cannot save it unless a tabu move beats the historical best, and no such move appears. The tabu list never gets a chance to change the path: all six lengths follow the same 14 moves.

\(\gamma=1\) is the useful step beyond that. Because tardiness is an integer, \(\Delta>-1\) is exactly \(\Delta\ge 0\). The search may walk along the large set of equal-cost swaps, which is where the eighteen non-tardy jobs live, and it may not accept a genuine deterioration. Every tabu length then reaches 158. A long list eventually blocks the sweep: \(L=20\) stops at iteration 255 and \(L=40\) stops at iteration 199, both already holding 158. Shorter lists are still moving at iteration 1000, but they do not improve on 158.

Against the \(\gamma=1\) row, every larger threshold is worse, except a tie at \(L=20\), \(\gamma=5\), which also reaches 158. Moving from \(\gamma=10\) to \(\gamma=20\) makes five of the six columns worse and leaves \(L=40\) unchanged at 178. First-acceptance is the reason. The sweep does not choose the best neighbour. It takes the first pair whose deterioration is smaller than \(\gamma\). A damaging move that sits early in the positional order is taken even when a later pair would have improved the cost. Once that is allowed, extra threshold does nothing: from \(\gamma=20\) through \(\gamma=500\) the six columns are identical. Every move this scan actually wants already satisfies \(\Delta>-20\).

A longer tabu list limits the damage of those accepted deteriorations, but only after it is long enough to matter. For \(\gamma\ge 10\), the columns \(L=1,2,5,10\) are identical, and \(L=20\) then \(L=40\) steadily improve them (260, then 196, then 178 at the large thresholds; 198, then 188, then 178 at \(\gamma=10\)). \(L=40\) is longer than one full sweep of 30 adjacent slots, so a recently undone pair cannot be restored on the next pass. The effect is not monotone at a tight threshold. At \(\gamma=5\), \(L=20\) reaches 158 and stops at iteration 303, while \(L=40\) stops at iteration 240 with the worse cost 168. The extra forbidden pairs have cut off the moves that the shorter memory was still using.

The setting in section 3.1, \(L=20\) and \(\gamma=10\), lands at 188. On this instance that is a middling choice: the threshold accepts deteriorations of up to 9, and the memory is long enough to avoid the 260 region but not tight enough to reach 158.

## 3.3 Penalty against rejection

Same \(x_0\), \(L=20\), \(\gamma=10\), \(K=1000\). An iteration is counted as infeasible when the schedule held at that iteration breaks at least one edge. There are 1001 iterations, numbered 0 through 1000.

| \(\lambda\) | best feasible tardiness | infeasible iterations |
|---:|---:|---:|
| 0.1 | 341 | 1000 / 1001 |
| 1 | 341 | 1000 / 1001 |
| 10 | 300 | 980 / 1001 |
| 100 | 188 | 0 / 1001 |
| 1000 | 188 | 0 / 1001 |

The rejection run from section 3.1 has best tardiness 188 and no infeasible iteration. The figure below plots that run against \(\lambda\in\{0.1,10,1000\}\). The curve is the best feasible tardiness found on iterations \(0,\ldots,k\).

![Best feasible tardiness](output/3.3/best_feasible.svg)

For \(\lambda=0.1\) and \(\lambda=1\) the only feasible schedule ever visited is \(x_0\). The curve stays at 341. An adjacent swap that breaks one edge adds \(\lambda\) to \(g'\) while changing tardiness by at most \(p_a+p_b\). Both jobs change completion time by the other's processing time, and nothing else moves. With \(\lambda\le 1\) and \(\gamma=10\), that penalty is small enough that the first infeasible pair in the sweep is accepted immediately. Once the search is off the feasible set, \(g'\) can undercut every feasible tardiness, because a modest gap plus a very small \(\lambda\) is cheaper than the feasible costs, which start at 341 and in the best rejection run only fall to 188. A feasible neighbour then fails both the threshold and aspiration, so the search never comes back.

\(\lambda=10\) follows the rejection improvements through iteration 20, down to 300. Iterations 0 through 20 are feasible and iterations 21 through 1000 are all infeasible, so the curve is flat after 300. A single broken adjacent edge now adds exactly 10. Combined with \(\Delta>-10\), an infeasible swap is accepted only when it strictly reduces tardiness. The first such move is taken at iteration 20, and the search does not return to a feasible schedule.

\(\lambda=100\) and \(\lambda=1000\) never leave the feasible set, and they reproduce the rejection trajectory, including the same 188 schedule at iteration 877. The curves lie on top of the rejection curve. From a feasible schedule an adjacent violation adds 100 (or 1000) to \(g'\). Tardiness can fall by at most the sum of the two processing times, which is at most \(18+14=32\), so the penalised cost still rises by at least 68. That fails \(\gamma=10\). Aspiration could in principle accept the neighbour while \(g_{\mathrm{best}}\) is still above the neighbour's \(g'\), but on this run it does not: the fraction of infeasible iterations is zero. Past a point, a larger \(\lambda\) is the same algorithm as rejection.

The earliest-due-date order, ties broken by the smaller job index, is

```text
14 26 7 16 23 5 20 29 11 27 4 25 8 30 10 19 15 21 22 28 9 31 12 6 13 18 2 17 1 3 24
```

It has total tardiness 0 and total position gap 216, so it is not feasible. Rejection cannot start from it. The penalty method was run from it at \(\lambda=100\), the smallest tested value that reaches the feasible region. The same \(L\), \(\gamma\) and \(K\) were kept.

Iterations 0 through 501 are infeasible. Iteration 502 is the first feasible schedule, at tardiness 236. The search does not leave the feasible set again, and the best feasible cost falls to 179 at iteration 786:

```text
1 6 13 7 14 18 21 23 3 4 11 10 16 20 5 22 26 2 12 17 24 28 9 8 15 19 25 27 29 30 31
```

\(\lambda=1000\) produces the same schedule and the same iteration counts. \(\lambda\le 10\) spends all 1001 iterations infeasible, so the best feasible record stays empty. The schedule handed back is the Kahn order \(1,2,\ldots,31\), tardiness 337, and it is marked as a fallback: the search never visited it. The initial penalised cost is \(\lambda\times 216\). For \(\lambda=10\) that is 2160, which is larger than a feasible tardiness, but the search can cut the gap while keeping tardiness near zero until \(g'\) drops below every feasible cost it might step onto. After that, entering the feasible set is an uphill move larger than \(\gamma\), and aspiration does not fire. The position-gap penalty does give a direction; with too small a weight the direction stops being worth following before the gap hits zero.

## Which method to use

Use rejection when a feasible schedule is already in hand and staying feasible is cheap. On this DAG an adjacent swap is easy to test, most neighbours of a feasible schedule remain feasible, and rejection then spends every iteration on the cost that is actually being reported. It cannot be started from the earliest-due-date order.

Use the penalty method when the start is infeasible, or when the feasible set is hard to stay inside. It is only a substitute for rejection if \(\lambda\) is large enough that a violated edge is worse, under \(g'\), than the deteriorations \(\gamma\) is willing to accept. Here that begins at \(\lambda=100\) for a feasible start: the run copies rejection and finishes at 188. The same weight, started from the infeasible earliest-due-date order, finishes at 179, which is better than the forced feasible start. So the value of the penalty method on this instance is not that it searches the feasible set differently. It is that it can walk into the feasible set from a seed rejection is not allowed to use.

The failure mode is a small \(\lambda\). Below the scale of \(\sum T_j\), infeasible schedules win the penalised comparison, the feasible record freezes at whatever was seen before the search left, and the returned cost can be worse than doing nothing to \(x_0\). The weight has to be read against both \(\gamma\) and the size of a one-step gap, not chosen as a generic large constant.
