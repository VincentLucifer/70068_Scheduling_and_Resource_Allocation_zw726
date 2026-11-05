"""Sheet 3, problems 9-11. Just to check the search. Not part of the write-up."""

from tabu import tabu_search


def _run(p, d, w, x0, gamma, L, K):
    """Tutorial 9-11: four jobs, no precedences, weighted tardiness."""
    return tabu_search(
        p, d, edges=[], x0=x0, L=L, gamma=gamma, K=K, method="rejection", weights=w
    )


def _accepted(result):
    """Schedules actually held, including the start."""
    return [row.schedule for row in result.iterations]


def check_problem_9():
    result = _run(
        p=[10, 10, 13, 4],
        d=[4, 2, 1, 12],
        w=[14, 12, 1, 12],
        x0=[2, 1, 4, 3],
        gamma=100,
        L=2,
        K=3,
    )
    assert _accepted(result) == [
        (2, 1, 4, 3),
        (1, 2, 4, 3),
        (1, 4, 2, 3),
        (4, 1, 2, 3),
    ], _accepted(result)
    assert [row.tardiness for row in result.iterations] == [500, 480, 408, 440]
    assert result.best_schedule == (1, 4, 2, 3)
    assert result.best_tardiness == 408
    assert result.stopped == "iteration_limit"
    # The worsening neighbour of solution 2 is examined and rejected before (4,1,2,3).
    rejected = result.iterations[2].candidates[0]
    assert rejected.schedule == (1, 4, 3, 2)
    assert rejected.tardiness == 554
    assert rejected.decision == "reject_threshold"


def check_problem_10():
    result = _run(
        p=[16, 11, 4, 8],
        d=[1, 2, 7, 9],
        w=[3, 4, 5, 7],
        x0=[4, 2, 1, 3],
        gamma=20,
        L=2,
        K=4,
    )
    assert _accepted(result) == [
        (4, 2, 1, 3),
        (4, 2, 3, 1),
        (4, 3, 2, 1),
        (3, 4, 2, 1),
    ], _accepted(result)
    assert [row.tardiness for row in result.iterations] == [330, 262, 223, 219]
    assert result.best_schedule == (3, 4, 2, 1)
    assert result.best_tardiness == 219
    assert result.stopped == "neighbourhood_exhausted"
    # At solution 0 the first two neighbours fail the threshold; the third is accepted.
    first = result.iterations[0].candidates
    assert [cand.tardiness for cand in first] == [368, 361, 262]
    assert [cand.decision for cand in first] == [
        "reject_threshold",
        "reject_threshold",
        "accept",
    ]


def check_problem_11():
    result = _run(
        p=[3, 13, 10, 12],
        d=[13, 2, 8, 6],
        w=[7, 1, 5, 9],
        x0=[4, 1, 2, 3],
        gamma=20,
        L=2,
        K=4,
    )
    assert _accepted(result) == [
        (4, 1, 2, 3),
        (1, 4, 2, 3),
        (1, 4, 3, 2),
        (4, 1, 3, 2),
    ], _accepted(result)
    assert [row.tardiness for row in result.iterations] == [244, 257, 202, 189]
    assert result.best_schedule == (4, 1, 3, 2)
    assert result.best_tardiness == 189
    assert result.stopped == "neighbourhood_exhausted"
    # Solution 1 to solution 2 improves, so the later neighbours of solution 1 are not built.
    assert len(result.iterations[0].candidates) == 1
    assert result.iterations[0].candidates[0].decision == "accept"
    # Moving from (1,4,3,2) back across jobs 1 and 4 is tabu, but 189 improves on 202.
    move = result.iterations[2].candidates[-1]
    assert move.schedule == (4, 1, 3, 2)
    assert move.is_tabu
    assert move.decision == "accept_aspiration"
    # After that tenure is refreshed, every neighbour of (4,1,3,2) is rejected.
    assert [cand.decision for cand in result.iterations[3].candidates] == [
        "reject_threshold",
        "reject_tabu",
        "reject_tabu",
    ]


def check_precedence_handlers():
    """Two jobs, one precedence. Checks rejection against the penalty."""
    processing = [5, 5]
    due = [0, 0]
    edges = [(1, 2)]
    rejected = tabu_search(
        processing, due, edges, [1, 2], L=2, gamma=10, K=5, method="rejection"
    )
    assert rejected.stopped == "neighbourhood_exhausted"
    assert rejected.iterations[0].candidates[0].decision == "skip_precedence"
    assert rejected.best_schedule == (1, 2)

    # delta = -lambda. lambda = 1 still passes gamma = 10, so the infeasible swap is taken.
    penalised = tabu_search(
        processing, due, edges, [1, 2], L=2, gamma=10, K=1, method="penalty", lam=1
    )
    assert penalised.iterations[1].schedule == (2, 1)
    assert penalised.iterations[1].search_cost == 16
    assert penalised.best_schedule == (1, 2)
    assert penalised.best_tardiness == 15

    # A large penalty fails the threshold and does not beat gbest, so the search stops.
    blocked = tabu_search(
        processing, due, edges, [1, 2], L=2, gamma=10, K=5, method="penalty", lam=100
    )
    assert blocked.stopped == "neighbourhood_exhausted"
    assert blocked.iterations[0].candidates[0].decision == "reject_threshold"
    assert blocked.best_schedule == (1, 2)


if __name__ == "__main__":
    check_problem_9()
    check_problem_10()
    check_problem_11()
    check_precedence_handlers()
    print("tutorial checks passed")
