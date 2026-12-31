"""Bounded counterexample searches with CP-SAT and independent witness checks."""

import argparse
import concurrent.futures
import itertools as it
import json
import pathlib
import time

from ortools.sat.python import cp_model
from .ef1 import allocations, literal_ef1


def search(n, m, cap, no_chores, limit, expanded_binary=False):
    start = time.perf_counter()
    model = cp_model.CpModel()
    pairs = list(it.permutations(range(n), 2))
    tensor = None
    if no_chores:
        d = {(i, j, x): model.new_int_var(0, cap, f"d_{i}_{j}_{x}")
             for i, j in pairs for x in range(m)}
        item_scores = [sum(d[i, j, x] for i, j in pairs) for x in range(m)]
        agent_scores = [sum(d[i, j, x] for j in range(n) if i != j for x in range(m))
                        for i in range(n)]
    else:
        tensor = [[[model.new_int_var(0, cap, f"v_{i}_{j}_{x}") for x in range(m)]
                   for j in range(n)] for i in range(n)]
        for row in tensor:
            for x in range(m):
                model.add_min_equality(0, [entry[x] for entry in row])
        d = {(i, j, x): tensor[i][i][x] - tensor[i][j][x]
             for i, j in pairs for x in range(m)}
        item_scores = [sum(tensor[i][j][x] for i in range(n) for j in range(n))
                       for x in range(m)]
        agent_scores = [sum(tensor[i][i]) for i in range(n)]
    for scores in (item_scores, agent_scores):
        for left, right in zip(scores, scores[1:]):
            model.add(left <= right)

    blockers = {}
    for allocation in allocations(n, m):
        bundles = [tuple(x for x, holder in enumerate(allocation) if holder == i)
                   for i in range(n)]
        options = []
        for i, j in pairs:
            own, other = bundles[i], bundles[j]
            if (len(other) if no_chores else len(own) + len(other)) < 2:
                continue
            key = i, j, own, other
            if key not in blockers:
                fail = model.new_bool_var(f"fail_{len(blockers)}")
                terms = [d[i, j, x] for x in other] + [-d[i, j, x] for x in own]
                total = sum(terms)
                if cap == 1 and not expanded_binary:
                    # Any positive integer gain has a +1 contributor, and
                    # the best deletion can reduce the gain by exactly one.
                    model.add(total >= 2).only_enforce_if(fail)
                else:
                    for term in terms:
                        model.add(total - term >= 1).only_enforce_if(fail)
                # If all single deletions leave positive gains, so does no deletion.
                blockers[key] = fail
            options.append(blockers[key])
        model.add_bool_or(options)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = limit
    solver.parameters.num_search_workers = 2
    solver.parameters.random_seed = 20270101
    status = solver.solve(model)
    record = {
        "agents": n, "items": m, "cap": cap, "no_chores": no_chores,
        "solver": solver.status_name(status), "time_limit_s": limit,
        "workers": 2, "elapsed_s": round(time.perf_counter() - start, 3),
        "blockers": len(blockers),
    }
    if status in (cp_model.FEASIBLE, cp_model.OPTIMAL):
        if tensor is None:
            values = [[[cap if i == j else cap - solver.value(d[i, j, x])
                        for x in range(m)] for j in range(n)] for i in range(n)]
        else:
            values = [[[solver.value(v) for v in entry] for entry in row] for row in tensor]
        assert all(not literal_ef1(values, a) for a in allocations(n, m))
        record["witness"] = values
        record["literal_ef1_allocations"] = 0
    return record


BASELINE = [
    (3, 3, 3, False), (3, 3, 4, False), (4, 3, 2, False), (3, 4, 2, False),
    *((3, m, 1, False) for m in range(3, 7)),
    (3, 3, 8, True), (3, 4, 8, True), (3, 5, 6, True), (3, 6, 4, True),
    (4, 4, 6, True), (4, 5, 4, True), (5, 5, 4, True),
]

EXTENDED = [
    (3, 4, 3, False), (3, 5, 2, False), (4, 6, 4, True),
    (3, 7, 1, False), (3, 7, 4, True),
]


RETRY = [
    (3, 5, 1, False), (3, 6, 1, False),
    (3, 7, 1, False), (3, 6, 4, True),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--group", choices=("baseline", "extended", "retry"), default="baseline")
    parser.add_argument("--seconds", type=int, default=90)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument('--expanded-binary', action='store_true')
    args = parser.parse_args()
    cells = {"baseline": BASELINE, "extended": EXTENDED, "retry": RETRY}[args.group]
    with args.output.open("w", encoding="utf-8") as log:
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs) as pool:
            tasks = [pool.submit(search, *cell, args.seconds, args.expanded_binary) for cell in cells]
            for task in concurrent.futures.as_completed(tasks):
                record = json.dumps(task.result())
                print(record, file=log, flush=True)


if __name__ == "__main__":
    main()
