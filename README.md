# 70068 Scheduling and Resource Allocation

Single-machine tabu search for `1|prec|sum T_j` on the 31-job workflow in the specification.

Python 3.10 or newer. Standard library only; there is nothing to install.

## Run

From this directory:

```text
python run_experiments.py
```

That runs sections 3.1, 3.2 and 3.3. Each run writes one text file under `output/`. A line is one iteration: the index `k`, the schedule held at that iteration, and its total tardiness. Iteration 0 is the start. A run with limit `K` prints schedules 0 through `K`.

## Where the code sits

`instance.py` stores the processing times, the due dates, the precedence edges, and the forced initial schedule.

`tabu.py` is the search. `tabu_search` receives those arrays together with the tabu length `L`, the threshold `gamma`, the iteration limit `K`, and a method, either `rejection` or `penalty`. The same file builds a feasible initial schedule by Kahn's algorithm. It also builds the earliest-due-date order, which may break precedences.

`run_experiments.py` is the only place that chooses the settings used in sections 3.1 to 3.3.

## What the output files are

- `output/3.1/`: rejection with `L = 20` and `gamma = 10`, stopped at `K = 10`, `100` and `1000`. These logs also list every neighbour that was examined. `slot` is the 1-based position of the left job in an adjacent pair. `pair` is that pair of job numbers.
- `output/3.2/`: the same rejection search over a grid of `gamma` and `L`, with `K = 1000`. One line per iteration. `output/3.2/table_gamma_L.txt` is the summary table.
- `output/3.3/`: the penalty method at `lambda` equal to 0.1, 1, 10, 100 and 1000, first from the forced start and then from the earliest-due-date order. `best_feasible.svg` is the plot of best feasible tardiness against iteration. The two `table_*.txt` files are the summary tables.
- `output/summary.json`: the costs and schedules collected from the logs.

If a penalty run never visits a feasible schedule, the best feasible record stays empty (`best_schedule=[-]`). The iteration log is still there. The next line, marked `fallback=yes`, is a Kahn schedule handed back so the returned schedule is feasible. That line was not produced by the search.

The discussion of these runs is in the submitted PDF.
