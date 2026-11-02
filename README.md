# 70068 tabu search

Single-machine tabu search for \(1|\mathrm{prec}|\sum T_j\). Python 3.10 or newer, standard library only.

```text
python verify_tutorial.py
python run_experiments.py
```

`verify_tutorial.py` reproduces Problems 9, 10 and 11 of Tutorial 3, and a two-job check that separates the rejection method from the penalty method.

`run_experiments.py` runs sections 3.1 to 3.3. It writes:

- `output/3.1/rejection_L20_gamma10_K10.txt`, `K100`, `K1000`: full trace of the rejection search. Each iteration prints the current schedule and its total tardiness, then every neighbour that was examined.
- `output/3.2/grid_L*_gamma*.txt`: one line per iteration (schedule and cost), no neighbour dump.
- `output/3.3/penalty_lambda*_K1000.txt` and `output/3.3/edd_lambda*_K1000.txt`.
- `output/3.3/best_feasible.svg`: best feasible tardiness against iteration.
- `output/summary.json`: costs, schedules and the iterations at which the feasible record improved.

`slot` in a trace is the 1-based index of the left position in an adjacent pair. `pair` is the unordered pair of job numbers. The discussion of the runs is in `REPORT.md`.
