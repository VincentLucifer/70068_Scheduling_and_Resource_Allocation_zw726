"""Tabu search for 1|prec|sum Tj, following sheet 3.

Adjacent swaps, left to right. Take the first move that is allowed, then
the next iteration starts at the next position.

Allowed when delta > -gamma and the pair is not tabu, or when it beats
gbest (aspiration). The pair still goes on the tabu list; if it was already
there, it moves to the end so the tenure restarts.

k = 0 is the start. Stop when k reaches K, or when one full pass has nothing
to take. Problem 9 with K = 3 stops on schedule 3 and does not search from
it, so this is k == K, not the slide's "until k > K" (that would be one extra pass).
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field


def total_cost(schedule, processing, due, weights=None):
    """Sum of weighted tardiness. No weights means w_j = 1 (the coursework)."""
    # One machine and no idle time, so a job finishes when every job before it
    # in this order has finished. Only the part past the due date counts.
    time = 0
    cost = 0
    for job in schedule:
        time += processing[job - 1]
        tardiness = time - due[job - 1]
        if tardiness > 0:
            weight = 1 if weights is None else weights[job - 1]
            cost += weight * tardiness
    return cost


def positions_of(schedule):
    """Job number to 0-based index in the permutation."""
    pos = [0] * (len(schedule) + 1)
    for index, job in enumerate(schedule):
        pos[job] = index
    return pos


def violation_amounts(schedule, edges):
    """h_k = pos(i) - pos(j). Negative when i is already before j, so the penalty is 0."""
    pos = positions_of(schedule)
    return [pos[i] - pos[j] for i, j in edges]


def penalty(schedule, edges):
    """Sum of positive position gaps. Zero when the schedule is feasible."""
    return sum(max(0, value) for value in violation_amounts(schedule, edges))


def is_feasible(schedule, edges):
    """True if every predecessor appears before its successor."""
    pos = positions_of(schedule)
    return all(pos[i] < pos[j] for i, j in edges)


def topological_schedule(n, edges):
    """Feasible start: Kahn, and if several jobs are ready take the smallest index."""
    # Keep taking a job whose predecessors are already placed. pop(0) is the
    # smallest ready index; insort puts a newly ready job back in index order.
    children = [[] for _ in range(n + 1)]
    indegree = [0] * (n + 1)
    for i, j in edges:
        children[i].append(j)
        indegree[j] += 1
    ready = [job for job in range(1, n + 1) if indegree[job] == 0]
    order = []
    while ready:
        job = ready.pop(0)
        order.append(job)
        for nxt in children[job]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                bisect.insort(ready, nxt)
    if len(order) != n:
        raise ValueError("precedences are not a DAG")
    return order


def earliest_due_date_schedule(due):
    """Earliest due date. Tie goes to the smaller index. Can break precedences."""
    jobs = list(range(1, len(due) + 1))
    jobs.sort(key=lambda job: (due[job - 1], job))
    return jobs


@dataclass
class Candidate:
    """One adjacent neighbour examined at this iteration."""
    iteration: int
    slot: int
    pair: tuple
    schedule: tuple
    tardiness: int
    search_cost: int | float | None
    delta: int | float | None
    tabu_before: tuple
    is_tabu: bool
    decision: str


@dataclass
class Iteration:
    """The schedule held at k, and the neighbours looked at from it."""
    k: int
    schedule: tuple
    tardiness: int
    search_cost: int | float
    feasible: bool
    gbest_search: int | float
    best_feasible: int | None
    tabu: tuple
    candidates: list = field(default_factory=list)
    accepted_pair: tuple | None = None


@dataclass
class SearchResult:
    """Whole run. best_* is the search record; returned_* is handed back."""
    method: str
    best_schedule: tuple | None
    best_tardiness: int | None
    iterations: list
    stopped: str
    infeasible_iterations: int
    # What the algorithm hands back. Equals best_schedule when the search saw a
    # feasible schedule. Otherwise a Kahn order, and used_fallback is true.
    # best_schedule stays None in that case so the search record is unchanged.
    returned_schedule: tuple
    returned_tardiness: int
    used_fallback: bool

    @property
    def n_iterations(self):
        return len(self.iterations)

    @property
    def infeasible_fraction(self):
        if not self.iterations:
            return 0.0
        return self.infeasible_iterations / len(self.iterations)


def _whole_number(name, value):
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer")
    if value < 0:
        raise ValueError(f"{name} must be non-negative")


def _check_arguments(processing, due, x0, L, K, method, lam, weights):
    """x0 must be 1..n. Penalty needs lambda > 0."""
    if method not in ("rejection", "penalty"):
        raise ValueError("method must be 'rejection' or 'penalty'")
    if len(processing) != len(due):
        raise ValueError("processing times and due dates have different lengths")
    n = len(processing)
    schedule = list(x0)
    if len(schedule) != n or sorted(schedule) != list(range(1, n + 1)):
        raise ValueError("x0 must be a permutation of 1..n")
    _whole_number("L", L)
    _whole_number("K", K)
    if method == "penalty" and (isinstance(lam, bool) or not isinstance(lam, (int, float)) or lam <= 0):
        raise ValueError("penalty method requires lambda > 0")
    if weights is not None and len(weights) != n:
        raise ValueError("weights must have one entry per job")


def tabu_search(
    processing,          # processing times
    due,                 # due dates
    edges,               # precedences, i before j
    x0,                  # initial schedule
    L,                   # tabu list length
    gamma,               # accept a worsening only if it is smaller than this
    K,                   # stop when the iteration index reaches K
    method="rejection",  # "rejection" or "penalty"
    lam=0.0,             # penalty weight; rejection ignores it
    weights=None,        # w_j; None means every weight is 1
):
    """Rejection skips illegal neighbours. Penalty searches g' = sum T + lambda * penalty.

    Threshold, aspiration and gbest all use that search cost. The schedule we
    keep is still the best feasible sum T, which is not always the best g'.
    """
    _check_arguments(processing, due, x0, L, K, method, lam, weights)
    schedule = list(x0)
    n = len(schedule)
    if method == "rejection" and not is_feasible(schedule, edges):
        raise ValueError("rejection method requires a feasible initial schedule")

    def search_cost(seq):
        # What the threshold and the tabu test actually compare.
        # Rejection uses the tardiness itself. Penalty adds lambda for every
        # position a predecessor is still behind its successor.
        base = total_cost(seq, processing, due, weights)
        if method == "penalty":
            return base + lam * penalty(seq, edges)
        return base

    tabu = []
    cursor = 0
    # gbest is the search cost. best_* is feasible sum T, which can lag g'
    gbest = search_cost(schedule)
    best_schedule = list(schedule) if is_feasible(schedule, edges) else None
    best_tardiness = total_cost(schedule, processing, due, weights) if best_schedule else None
    iterations = []
    stopped = "iteration_limit"
    n_slots = n - 1

    # k=0 is x0. The loop records x0..xK, then stops (Tutorial Problem 9).
    for k in range(K + 1):
        current_cost = search_cost(schedule)
        tardiness = total_cost(schedule, processing, due, weights)
        feasible = is_feasible(schedule, edges)
        record = Iteration(
            k=k,
            schedule=tuple(schedule),
            tardiness=tardiness,
            search_cost=current_cost,
            feasible=feasible,
            gbest_search=gbest,
            best_feasible=best_tardiness,
            tabu=tuple(tabu),
        )
        iterations.append(record)
        if k == K:
            break
        if n_slots <= 0:
            stopped = "neighbourhood_exhausted"
            break

        accepted = None
        # first admissible adjacent swap wins; scan wraps from the last accepted slot
        for offset in range(n_slots):
            slot = (cursor + offset) % n_slots
            left = schedule[slot]
            right = schedule[slot + 1]
            pair = (left, right) if left < right else (right, left)
            neighbour = schedule[:]
            neighbour[slot], neighbour[slot + 1] = right, left
            # Rejection does not step onto a broken order. The sweep just
            # moves on to the next adjacent pair.
            if method == "rejection" and not is_feasible(neighbour, edges):
                record.candidates.append(
                    Candidate(
                        iteration=k,
                        slot=slot,
                        pair=pair,
                        schedule=tuple(neighbour),
                        tardiness=total_cost(neighbour, processing, due, weights),
                        search_cost=None,
                        delta=None,
                        tabu_before=tuple(tabu),
                        is_tabu=pair in tabu,
                        decision="skip_precedence",
                    )
                )
                continue
            neighbour_cost = search_cost(neighbour)
            delta = current_cost - neighbour_cost
            is_tabu = pair in tabu
            improves = neighbour_cost < gbest
            # A positive delta means the neighbour is cheaper. The threshold
            # still allows a worsening smaller than gamma, unless the pair is
            # tabu. Aspiration ignores that ban when the neighbour is the
            # cheapest search cost seen on the whole run.
            passes_threshold = delta > -gamma and not is_tabu
            if passes_threshold or improves:
                decision = "accept_aspiration" if is_tabu else "accept"
                record.candidates.append(
                    Candidate(
                        iteration=k,
                        slot=slot,
                        pair=pair,
                        schedule=tuple(neighbour),
                        tardiness=total_cost(neighbour, processing, due, weights),
                        search_cost=neighbour_cost,
                        delta=delta,
                        tabu_before=tuple(tabu),
                        is_tabu=is_tabu,
                        decision=decision,
                    )
                )
                accepted = (slot, pair, neighbour, neighbour_cost)
                break
            if is_tabu:
                decision = "reject_tabu"
            else:
                decision = "reject_threshold"
            record.candidates.append(
                Candidate(
                    iteration=k,
                    slot=slot,
                    pair=pair,
                    schedule=tuple(neighbour),
                    tardiness=total_cost(neighbour, processing, due, weights),
                    search_cost=neighbour_cost,
                    delta=delta,
                    tabu_before=tuple(tabu),
                    is_tabu=is_tabu,
                    decision=decision,
                )
            )

        if accepted is None:
            stopped = "neighbourhood_exhausted"
            break

        slot, pair, neighbour, neighbour_cost = accepted
        schedule = neighbour
        # Next sweep starts just to the right of the swap we took, and wraps
        # after the last adjacent pair. Tutorial 3 does not restart at the left.
        cursor = (slot + 1) % n_slots
        # unordered pair; drop the old copy first so tenure restarts (Problem 11)
        if pair in tabu:
            tabu.remove(pair)
        tabu.append(pair)
        if len(tabu) > L:
            del tabu[0]
        if neighbour_cost < gbest:
            gbest = neighbour_cost
        # gbest follows the search cost. The schedule we keep is separate:
        # only a feasible order can win it, and it is ranked by true tardiness.
        neighbour_tardiness = total_cost(schedule, processing, due, weights)
        if is_feasible(schedule, edges) and (
            best_tardiness is None or neighbour_tardiness < best_tardiness
        ):
            best_tardiness = neighbour_tardiness
            best_schedule = list(schedule)
        record.accepted_pair = pair

    infeasible_iterations = sum(1 for row in iterations if not row.feasible)
    # The caller always receives a legal schedule. If the search never stood
    # on one, this Kahn order is only a marked fallback, not a discovery.
    if best_schedule is None:
        returned = tuple(topological_schedule(n, edges))
        returned_tardiness = total_cost(returned, processing, due, weights)
        used_fallback = True
    else:
        returned = tuple(best_schedule)
        returned_tardiness = best_tardiness
        used_fallback = False
    return SearchResult(
        method=method,
        best_schedule=None if best_schedule is None else tuple(best_schedule),
        best_tardiness=best_tardiness,
        iterations=iterations,
        stopped=stopped,
        infeasible_iterations=infeasible_iterations,
        returned_schedule=returned,
        returned_tardiness=returned_tardiness,
        used_fallback=used_fallback,
    )


def format_schedule(schedule):
    """Jobs as a space-separated string."""
    return " ".join(str(job) for job in schedule)


def format_tabu(tabu):
    if not tabu:
        return "-"
    return " ".join(f"({a},{b})" for a, b in tabu)


def format_number(value):
    if value is None:
        return "-"
    if isinstance(value, float):
        if abs(value - round(value)) < 1e-9:
            return str(int(round(value)))
        return f"{value:.4g}"
    return str(value)


def decision_text(decision):
    # spell out why the neighbour was turned down
    if decision == "skip_precedence":
        return "Reject_breaks_precedence"
    if decision == "reject_tabu":
        return "Reject_tabu_not_better"
    if decision == "reject_threshold":
        return "Reject_worsens_by_gamma"
    return decision.replace("accept", "Accept")


def format_iteration(row, method):
    """One log line for the schedule held at k."""

    schedule = format_schedule(row.schedule)
    tabu = format_tabu(row.tabu)
    tardiness = format_number(row.tardiness)
    gbest = format_number(row.gbest_search)
    if method == "rejection":
        return (
            f"k={row.k} schedule=[{schedule}] tardiness={tardiness} "
            f"gbest={gbest} tabu_list=[{tabu}]"
        )
    feasible = "yes" if row.feasible else "no"
    return (
        f"k={row.k} schedule=[{schedule}] tardiness={tardiness} "
        f"search_cost={format_number(row.search_cost)} feasible={feasible} "
        f"gbest={gbest} best_feasible={format_number(row.best_feasible)} "
        f"tabu_list=[{tabu}]"
    )


def format_candidate(cand, method):
    """One log line for a neighbour that was examined."""

    schedule = format_schedule(cand.schedule)
    listed = "in_list" if cand.is_tabu else "not_in_list"
    shown = decision_text(cand.decision)
    delta = format_number(cand.delta)
    head = (
        f"    slot={cand.slot + 1} pair=({cand.pair[0]},{cand.pair[1]}) "
        f"schedule=[{schedule}] tardiness={cand.tardiness}"
    )
    if method == "rejection":
        return f"{head} delta={delta} in_tabu_list={listed} decision={shown}"
    cost = format_number(cand.search_cost)
    return (
        f"{head} search_cost={cost} delta={delta} "
        f"in_tabu_list={listed} decision={shown}"
    )


def write_trace(result, path, candidates=True):
    """Write the iteration log; candidates controls whether neighbour details are included."""
    # One line for the schedule held at k, then the neighbours looked at
    # from it. The footer is what the search itself found. The fallback line
    # is extra, and only appears when that record is empty.
    lines = []
    for row in result.iterations:
        lines.append(format_iteration(row, result.method))
        if not candidates:
            continue
        for cand in row.candidates:
            lines.append(format_candidate(cand, result.method))
        if row.accepted_pair is not None:
            lines.append(
                f"    Accepted=({row.accepted_pair[0]},{row.accepted_pair[1]})"
            )
    lines.append("")
    lines.append(
        f"stopped={result.stopped} best_tardiness={format_number(result.best_tardiness)} "
        f"best_schedule=[{format_schedule(result.best_schedule) if result.best_schedule else '-'}]"
    )
    if result.used_fallback:
        lines.append(
            "fallback=yes "
            f"schedule=[{format_schedule(result.returned_schedule)}] "
            f"tardiness={format_number(result.returned_tardiness)}"
        )
    text = "\n".join(lines) + "\n"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return text
