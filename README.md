# 70068 Scheduling and Resource Allocation

Single-machine tabu search for `1|prec|sum T_j` on the 31-job workflow in the specification.

## Requirements

Python 3.10 or newer. The standard library only. There is nothing to install.

## Run

From this directory:

```text
python run_experiments.py
```

This runs sections 3.1, 3.2 and 3.3 and writes one text file per run under `output/`.

## Code

`instance.py` holds the processing times, the due dates, the 38 precedence edges, and the forced initial schedule `X0`.

`tabu.py` is the search. `tabu_search` takes those arrays, the tabu length `L`, the threshold `gamma`, the iteration limit `K`, and a method, either `rejection` or `penalty`. The same file builds a feasible initial schedule with Kahn's algorithm: when several jobs are ready, it takes the smallest index. It also builds the earliest-due-date order. That order can break precedences. It is the infeasible start used in section 3.3, not the feasible generator.

`run_experiments.py` is the only place that chooses the settings for sections 3.1 to 3.3.

`plot.py` draws the figure. `BestFeasiblePlot` takes the best feasible cost at each iteration and writes the SVG. The search settings stay in `run_experiments.py`.

## Another instance

Jobs are numbered from 1. In `instance.py`, replace `P` (processing times), `D` (due dates), `EDGES` (pairs `(i, j)` meaning `i` finishes before `j` starts), and `X0`. The length of `P` is `n`. `D` and `X0` must have that length, and `X0` must be a permutation of `1..n` satisfying all precedences. The full experiment driver always requires this feasible start for its rejection runs and its feasible-start penalty runs. The edges must form a directed acyclic graph. Then `python run_experiments.py` runs sections 3.1 to 3.3 on the new lists.

A feasible start for any DAG is `topological_schedule(n, EDGES)` in `tabu.py`: Kahn's algorithm, smallest ready index when several jobs are available. Rejection needs a feasible start. The penalty method may start from an infeasible order; pass `method="penalty"` and `lam` greater than 0. A single run can also call `tabu_search` directly:

```text
from instance import P, D, EDGES
from tabu import tabu_search, topological_schedule, write_trace

x0 = topological_schedule(len(P), EDGES)
result = tabu_search(P, D, EDGES, x0, L=20, gamma=10, K=1000, method="rejection")
write_trace(result, "output/other.txt")
```

## Output

| Path | What it is |
| --- | --- |
| `output/3.1/` | Rejection, `L = 20`, `gamma = 10`, stopped at `K = 10`, `100` and `1000`. Each log lists every neighbour that was examined. |
| `output/3.2/` | The same rejection search on a grid of `gamma` and `L`, with `K = 1000`. One line per iteration. `table_gamma_L.txt` is the summary. |
| `output/3.3/` | Penalty method at `lambda` = 0.1, 1, 10, 100 and 1000. First from the forced start, then from the earliest-due-date order. `best_feasible.svg` is the plot. `table_penalty_lambda.txt` and `table_edd_lambda.txt` are the summaries. |
| `output/summary.json` | Costs and schedules summarised directly from the search results. |

## How to read a line

Iteration 0 is the initial schedule. A run records schedules through `K` unless the neighbourhood is exhausted earlier.

A solution line gives `k`, the job order, and the total tardiness. In the section 3.1 logs, `slot` is the 1-based position of the left job in an adjacent pair, and `pair` is that pair of job numbers.

If a penalty run never visits a feasible schedule, `best_schedule=[-]`. That means the best feasible record is empty. The iteration log is still there. The next line, marked `fallback=yes`, is the Kahn schedule handed back so the returned schedule is feasible. The search did not find that line.

The discussion of the runs is in the submitted PDF.

## Report and Overleaf

The Python search uses only the standard library. Preparing the report is a separate step: `run_experiments.py` calls `BestFeasiblePlot` in `plot.py` to create `output/3.3/best_feasible.svg`, while `report/main.tex` includes `report/best_feasible.pdf`. Running the experiments does not update that PDF automatically.

To convert an existing SVG without rerunning any searches, install the optional conversion packages and run these commands from the repository root:

```text
python -m pip install reportlab svglib
python -c "from svglib.svglib import svg2rlg; from reportlab.graphics import renderPDF; renderPDF.drawToFile(svg2rlg('output/3.3/best_feasible.svg'), 'report/best_feasible.pdf')"
```

Upload these four files from `report/` into the same directory in an Overleaf project:

```text
main.tex
opening.tex
newbests.tex
best_feasible.pdf
```

Set the main document to `main.tex`, select pdfLaTeX, and recompile. The code-structure diagram is written in TikZ inside `main.tex`; it is rebuilt during compilation. Check both figures, table references, and page breaks before downloading the final PDF. For an existing Overleaf project, download a source backup before replacing its files.
