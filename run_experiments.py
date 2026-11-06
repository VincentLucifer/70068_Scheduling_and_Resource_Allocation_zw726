"""Run Q3.1--3.3. One log file per run."""

from __future__ import annotations
import json
import os
from instance import D, EDGES, P, X0
from tabu import (
    earliest_due_date_schedule,
    format_schedule,
    is_feasible,
    tabu_search,
    topological_schedule,
    total_cost,
    write_trace,
)

OUTPUT = "output"

def improvements(result):
    """Iterations where the best feasible cost actually dropped."""
    events = []
    best = None
    for row in result.iterations:
        if not row.feasible:
            continue
        if best is None or row.tardiness < best:
            best = row.tardiness
            events.append(
                {
                    "k": row.k,
                    "tardiness": row.tardiness,
                    "schedule": list(row.schedule),
                }
            )
    return events


def summarise(result):
    """Numbers copied into summary.json and the printed tables."""
    return {
        "best_tardiness": result.best_tardiness,
        "best_schedule": None if result.best_schedule is None else list(result.best_schedule),
        "stopped": result.stopped,
        "last_k": result.iterations[-1].k,
        "n_iterations": result.n_iterations,
        "infeasible_fraction": result.infeasible_fraction,
        "infeasible_iterations": result.infeasible_iterations,
        "improvements": improvements(result),
        "curve": [row.best_feasible for row in result.iterations],
    }


def run_case(method, K, L, gamma, lam, x0, filename, candidates=True):
    """One search and its log under output/."""

    result = tabu_search(
        P,              # processing times
        D,              # due dates
        EDGES,          # precedences, i before j
        x0,             # initial schedule
        L=L,            # tabu list length
        gamma=gamma,    # accept a worsening only if it is smaller than this
        K=K,            # stop when the iteration index reaches K
        method=method,  # "rejection" or "penalty"
        lam=lam,        # penalty weight; rejection ignores it
    )
    path = os.path.join(OUTPUT, filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    write_trace(result, path, candidates=candidates)
    return summarise(result)


def run_section_3_1():
    """Rejection from x0, L=20, gamma=10, cut off at K=10, 100 and 1000."""
    results = {}
    for K in (10, 100, 1000):
        item = run_case(
            method="rejection",
            K=K,
            L=20,
            gamma=10,
            lam=0.0,
            x0=X0,
            filename=f"3.1/rejection_L20_gamma10_K{K}.txt",
        )
        results[str(K)] = item
        print(
            f"3.1 K={K} best={item['best_tardiness']} "
            f"stop={item['stopped']} at k={item['last_k']} "
            f"improvements={len(item['improvements'])}"
        )
    return results


# 0 accepts only a strict improvement; 1 also accepts an equal cost.
# 10 is the 3.1 threshold. Larger values check when raising gamma stops mattering.
# L=20 matches 3.1. L=40 is longer than the 30 adjacent slots.
GAMMAS = [0, 1, 5, 10, 20, 50, 100, 500]
LENGTHS = [1, 2, 5, 10, 20, 40]


def boxed(rows, align=">"):
    """Fixed-width text table."""

    widths = [max(len(str(cell)) for cell in column) for column in zip(*rows)]
    if isinstance(align, str):
        align = [align] * len(widths)

    def rule(left, middle, right):
        return left + middle.join("─" * (width + 2) for width in widths) + right

    def body(row):
        cells = [
            f" {str(cell):{side}{width}} "
            for cell, width, side in zip(row, widths, align)
        ]
        return "│" + "│".join(cells) + "│"

    lines = [rule("┌", "┬", "┐"), body(rows[0]), rule("├", "┼", "┤")]
    lines.extend(body(row) for row in rows[1:])
    lines.append(rule("└", "┴", "┘"))
    return lines


def grid_table(results):
    """One page for the 48 runs: best tardiness, and the iteration where each run stopped."""
    by_gamma = {}
    for item in results:
        by_gamma.setdefault(item["gamma"], {})[item["L"]] = item

    def grid(key):
        rows = [["gamma\\L", *LENGTHS]]
        for gamma in GAMMAS:
            rows.append([gamma, *[by_gamma[gamma][length][key] for length in LENGTHS]])
        return boxed(rows)

    best_cost = min(item["best_tardiness"] for item in results)
    hits = [item for item in results if item["best_tardiness"] == best_cost]
    hit_rows = [["L", "gamma", "stopped", "k"]]
    for item in hits:
        hit_rows.append([item["L"], item["gamma"], item["stopped"], item["last_k"]])

    lines = ["rejection, K=1000", "", "best tardiness"]
    lines.extend(grid("best_tardiness"))
    lines.extend(["", "stopped at k", "1000 means the iteration limit was hit"])
    lines.extend(grid("last_k"))
    lines.extend(["", f"best {best_cost}, {len(hits)} runs"])
    lines.extend(boxed(hit_rows, align=[">", ">", "<", ">"]))
    return "\n".join(lines) + "\n"


def run_section_3_2():
    """Rejection on the gamma and L grid, K=1000."""
    results = []
    for gamma in GAMMAS:
        for length in LENGTHS:
            item = run_case(
                method="rejection",
                K=1000,
                L=length,
                gamma=gamma,
                lam=0.0,
                x0=X0,
                filename=f"3.2/grid_L{length}_gamma{gamma}.txt",
                candidates=False,
            )
            item["L"] = length
            item["gamma"] = gamma
            item.pop("curve")  # grid doesn't go on the plot
            results.append(item)
    path = os.path.join(OUTPUT, "3.2", "table_gamma_L.txt")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    text = grid_table(results)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(text, end="")
    return results


LAMBDAS = [0.1, 1, 10, 100, 1000]
PLOT_LAMBDAS = [0.1, 10, 1000]


def penalty_table(results):
    """Best feasible tardiness and how often the schedule was infeasible."""
    rows = [["lambda", "best tardiness", "infeasible iterations"]]
    for item in results:
        cost = item["best_tardiness"]
        rows.append([
            item["lambda"],
            "-" if cost is None else cost,
            f"{item['infeasible_iterations']}/{item['n_iterations']}",
        ])
    lines = ["penalty from x0, L=20, gamma=10, K=1000", ""]
    lines.extend(boxed(rows))
    return "\n".join(lines) + "\n"


def edd_table(results):
    """EDD start breaks precedences. Record whether each lambda ever gets back to a feasible schedule."""
    rows = [["lambda", "best tardiness", "first feasible k", "infeasible iterations"]]
    for item in results:
        cost = item["best_tardiness"]
        events = item["improvements"]
        rows.append([
            item["lambda"],
            "-" if cost is None else cost,
            "-" if not events else events[0]["k"],
            f"{item['infeasible_iterations']}/{item['n_iterations']}",
        ])
    lines = ["penalty from the earliest-due-date order, L=20, gamma=10, K=1000", ""]
    lines.extend(boxed(rows))
    reached = [item for item in results if item["best_tardiness"] is not None]
    if reached:
        chosen = reached[0]
        found = [event for event in chosen["improvements"] if event["tardiness"] == chosen["best_tardiness"]][-1]
        schedule = " ".join(str(job) for job in found["schedule"])
        lines.extend([
            "",
            f"chosen lambda={chosen['lambda']}, the smallest weight in the x0 table that reaches a feasible schedule",
            f"first feasible at k={chosen['improvements'][0]['k']}, tardiness={chosen['improvements'][0]['tardiness']}",
            f"best {chosen['best_tardiness']} at k={found['k']}",
            f"schedule=[{schedule}]",
        ])
    return "\n".join(lines) + "\n"


def run_section_3_3(rejection_curve, edd):
    """Penalty from x0 and from EDD. Writes the tables and the SVG."""

    results = []
    curves = [("rejection", rejection_curve)]
    for lam in LAMBDAS:
        item = run_case(
            method="penalty",
            K=1000,
            L=20,
            gamma=10,
            lam=lam,
            x0=X0,
            filename=f"3.3/penalty_lambda{lam}_K1000.txt",
        )
        item["lambda"] = lam
        if lam in PLOT_LAMBDAS:
            curves.append((f"penalty lambda={lam}", item["curve"]))
        item.pop("curve")
        results.append(item)
    table_path = os.path.join(OUTPUT, "3.3", "table_penalty_lambda.txt")
    os.makedirs(os.path.dirname(table_path), exist_ok=True)
    text = penalty_table(results)
    with open(table_path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(text, end="")

    edd_runs = []
    for lam in LAMBDAS:
        item = run_case(
            method="penalty",
            K=1000,
            L=20,
            gamma=10,
            lam=lam,
            x0=edd,
            filename=f"3.3/edd_lambda{lam}_K1000.txt",
        )
        item["lambda"] = lam
        item.pop("curve")
        edd_runs.append(item)
    edd_path = os.path.join(OUTPUT, "3.3", "table_edd_lambda.txt")
    edd_text = edd_table(edd_runs)
    with open(edd_path, "w", encoding="utf-8") as handle:
        handle.write(edd_text)
    print(edd_text, end="")

    svg_path = os.path.join(OUTPUT, "3.3", "best_feasible.svg")
    os.makedirs(os.path.dirname(svg_path), exist_ok=True)
    write_svg(curves, svg_path)
    return results, edd_runs


def write_svg(series, path):
    """Best feasible tardiness against iteration. Dashed series are drawn underneath."""

    width, height = 880, 544
    left, right, top, bottom = 68, 24, 22, 142
    plot_w = width - left - right
    plot_h = height - top - bottom
    longest = max(len(values) for _, values in series)
    finite = [value for _, values in series for value in values if value is not None]
    y_min = min(finite)
    y_max = max(finite)
    pad = (y_max - y_min) * 0.08 or 1
    y_lo, y_hi = y_min - pad, y_max + pad

    def x_of(index):
        # one iteration scale for every curve, including a run that stops early
        if longest <= 1:
            return left
        return left + plot_w * index / (longest - 1)

    def y_of(value):
        return top + plot_h * (y_hi - value) / (y_hi - y_lo)

    def ticks(lo, hi):
        span = hi - lo
        raw = span / 4
        mag = 10 ** int(f"{raw:.0e}".split("e")[1])
        step = min((1, 2, 5, 10), key=lambda s: abs(s * mag - raw) if s * mag >= raw * 0.6 else 1e9)
        step *= mag
        start = int(lo / step) * step
        if start < lo:
            start += step
        values = []
        value = start
        while value <= hi + 1e-6:
            values.append(value)
            value += step
        return values

    colours = ["#222222", "#c45c26", "#1d6a8a", "#9b2fae"]
    dashes = ["", "", "", "7 4"]
    font = "Arial, sans-serif"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
    ]
    for value in ticks(y_lo, y_hi):
        y = y_of(value)
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#eeeeee"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="12" fill="#333" font-family="{font}">{value:.0f}</text>'
        )
    for step in range(6):
        index = round((longest - 1) * step / 5)
        x = x_of(index)
        parts.append(
            f'<text x="{x:.1f}" y="{top + plot_h + 20}" text-anchor="middle" font-size="12" fill="#333" font-family="{font}">{index}</text>'
        )
    def polyline(colour, dash, values, stroke):
        points = []
        for index, value in enumerate(values):
            if value is None:
                continue
            points.append(f"{x_of(index):.1f},{y_of(value):.1f}")
        style = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<polyline fill="none" stroke="{colour}" stroke-width="{stroke}" '
            f'stroke-linejoin="round" stroke-linecap="butt"{style} '
            f'points="{" ".join(points)}"/>'
        )

    # the dashed copy is identical to rejection; draw it first and thicker,
    # then the solid line on top, so the dash does not hide rejection
    styled = list(zip(colours, dashes, series))
    for colour, dash, (_, values) in styled:
        if dash:
            polyline(colour, dash, values, 6)
    for colour, dash, (_, values) in styled:
        if not dash:
            polyline(colour, dash, values, 2.4)
    box = f"{left},{top} {left + plot_w},{top} {left + plot_w},{top + plot_h} {left},{top + plot_h}"
    parts.append(f'<polygon fill="none" stroke="#333" points="{box}"/>')
    parts.append(
        f'<text x="{left + plot_w / 2}" y="{top + plot_h + 36}" text-anchor="middle" font-size="13" fill="#222" font-family="{font}">iteration</text>'
    )
    parts.append(
        f'<text x="16" y="{top + plot_h / 2}" text-anchor="middle" font-size="13" fill="#222" font-family="{font}" transform="rotate(-90 16 {top + plot_h / 2})">best feasible total tardiness</text>'
    )
    # one row under the axis, so the key does not sit on the curves
    labels = []
    for name, _ in series:
        if name.startswith("penalty lambda="):
            labels.append("lambda = " + name.split("=", 1)[1])
        else:
            labels.append(name)
    gap = 28
    widths = [22 + 8 + len(label) * 6.4 for label in labels]
    legend_x = left + (plot_w - sum(widths) - gap * (len(labels) - 1)) / 2
    legend_y = top + plot_h + 58
    for colour, dash, label, item_w in zip(colours, dashes, labels, widths):
        style = f' stroke-dasharray="{dash}"' if dash else ""
        parts.append(
            f'<line x1="{legend_x:.1f}" y1="{legend_y}" x2="{legend_x + 22:.1f}" y2="{legend_y}" stroke="{colour}" stroke-width="2"{style}/>'
        )
        parts.append(
            f'<text x="{legend_x + 28:.1f}" y="{legend_y + 4}" font-size="12" fill="#222" font-family="{font}">{label}</text>'
        )
        legend_x += item_w + gap
    # only claim the overlap when this run's curves actually match
    by_name = {name: values for name, values in series}
    same_curve = by_name.get("rejection") == by_name.get("penalty lambda=1000")
    if same_curve:
        note_x = left + plot_w / 2
        note_y = legend_y + 28
        parts.append(
            f'<text x="{note_x}" y="{note_y}" text-anchor="middle" font-size="12" fill="#333" font-family="{font}">rejection and lambda = 1000 are identical at every iteration.</text>'
        )
        parts.append(
            f'<text x="{note_x}" y="{note_y + 16}" text-anchor="middle" font-size="12" fill="#333" font-family="{font}">An infeasible swap adds 1000 and is never accepted, so the penalty search copies rejection.</text>'
        )
        parts.append(
            f'<text x="{note_x}" y="{note_y + 32}" text-anchor="middle" font-size="12" fill="#333" font-family="{font}">The purple dash is drawn under the black line, so rejection stays visible.</text>'
        )
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(parts))


def main():
    """Run 3.1 to 3.3 on the lists in instance.py."""
    os.makedirs(OUTPUT, exist_ok=True)
    # rejection can't start from a broken schedule
    if not is_feasible(X0, EDGES):
        raise SystemExit("forced x0 violates a precedence")
    # a feasible start we build ourselves (3.1 still uses the given x0)
    generated = topological_schedule(len(P), EDGES)
    if not is_feasible(generated, EDGES):
        raise SystemExit("topological initial schedule is infeasible")
    # 3.3 also starts from EDD; that one can break precedences
    edd = earliest_due_date_schedule(D)
    x0_cost = total_cost(X0, P, D)

    summary = {
        "x0_tardiness": x0_cost,
        "topological_initial": generated,
        "topological_tardiness": total_cost(generated, P, D),
        "edd_initial": edd,
        "edd_feasible": is_feasible(edd, EDGES),
        "edd_tardiness": total_cost(edd, P, D),
        "section_3_1": run_section_3_1(),
        "section_3_2": run_section_3_2(),
    }
    # the plot also needs the K=1000 rejection curve, so 3.3 runs after 3.1
    summary["section_3_3"], summary["edd_runs"] = run_section_3_3(
        summary["section_3_1"]["1000"]["curve"], edd
    )
    with open(os.path.join(OUTPUT, "summary.json"), "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(f"x0 tardiness {x0_cost}")
    print(f"topological tardiness {summary['topological_tardiness']}")
    print("EDD feasible" if summary["edd_feasible"] else "EDD infeasible", summary["edd_tardiness"])
    best = min(summary["section_3_2"], key=lambda item: item["best_tardiness"])
    print(f"3.2 best {best['best_tardiness']} at L={best['L']} gamma={best['gamma']} stop={best['stopped']} k={best['last_k']}")
    for item in summary["section_3_3"]:
        print(
            f"3.3 lambda={item['lambda']} best={item['best_tardiness']} infeasible={item['infeasible_fraction']:.3f} stop={item['stopped']} k={item['last_k']}"
        )
    for item in summary["edd_runs"]:
        print(
            f"EDD lambda={item['lambda']} best={item['best_tardiness']} infeasible={item['infeasible_fraction']:.3f} stop={item['stopped']} k={item['last_k']}"
        )


if __name__ == "__main__":
    main()
