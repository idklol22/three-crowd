"""Reproduce the randomized and exhaustive checks reported in the paper."""

import itertools as it
import json
import math
import random
from collections import Counter

from .constructions import reduction, ring, rival_values, rivalry_witness, two_item_construct
from .ef1 import allocations, differences, dp_ef1, ef, literal_ef1

SEED = 20270101


def run():
    rng = random.Random(SEED)
    report = {"seed": SEED}

    def random_values(n, m):
        return [[[rng.randint(-4, 4) for _ in range(m)] for _ in range(n)]
                for _ in range(n)]

    for _ in range(6000):
        n, m = rng.randint(2, 6), rng.randint(0, 9)
        values = random_values(n, m)
        allocation = tuple(rng.randrange(n) for _ in range(m))
        assert literal_ef1(values, allocation) == ef(differences(values), allocation)
    report["literal_vs_deletion"] = 6000

    for n in range(3, 13):
        values = rival_values(ring(n))
        diff = differences(values)
        for allocation in allocations(n, 3):
            assert not ef(diff, allocation)
            if n <= 8:
                assert not literal_ef1(values, allocation)
    report["ring"] = {
        "allocations_deletion": sum(n**3 for n in range(3, 13)),
        "allocations_literal": sum(n**3 for n in range(3, 9)),
    }

    # Exhaust every two-item sign pattern for three agents.
    for signs in it.product((-1, 0, 1), repeat=12):
        row = iter(signs)
        diff = [[(0, 0) if i == j else (next(row), next(row))
                 for j in range(3)] for i in range(3)]
        assert ef(diff, two_item_construct(diff))
    report["two_items_three_agents_exhaustive_sign_patterns"] = 3**12
    for _ in range(20000):
        diff = differences(random_values(rng.randint(1, 9), 2))
        assert ef(diff, two_item_construct(diff))
    report["two_item_random"] = 20000

    for _ in range(4000):
        m = rng.randint(0, 10)
        diff = differences(random_values(2, m))
        assert any(ef(diff, a) for a in allocations(2, m))
    report["two_agent_random"] = 4000

    for run_id in range(4000):
        n = 3 + run_id % 10
        base = rival_values(ring(n))
        # Scale by 1000 so that the perturbation test uses integer arithmetic.
        values = [[[1000 * v + rng.randint(-166, 166) for v in entry] for entry in row]
                  for row in base]
        diff = differences(values)
        assert not any(ef(diff, a) for a in allocations(n, 3))
    report["perturbed_ring"] = 4000

    counts = {}
    for n in range(3, 6):
        per_size = Counter()
        for rivals in it.product(*(tuple(k for k in range(n) if k != i) for i in range(n))):
            witness = rivalry_witness(rivals)
            diff = differences(rival_values(rivals))
            exists = any(ef(diff, a) for a in allocations(n, 3))
            assert exists == (witness is not None)
            if witness is not None:
                assert ef(diff, witness)
            per_size["ef1" if exists else "no_ef1"] += 1
        counts[n] = dict(per_size)
    report["rivalry_exhaustive"] = counts
    checked = 0
    while checked < 13883:
        n = rng.randint(3, 8)
        rivals = tuple((i + rng.randint(1, n - 1)) % n for i in range(n))
        witness = rivalry_witness(rivals)
        if witness is not None:
            assert ef(differences(rival_values(rivals)), witness)
            checked += 1
    report["rivalry_witness_samples"] = checked

    counts = Counter()
    while sum(counts[key] for key in ("partition", "no_partition")) < 119:
        n = rng.randint(3, 5)
        numbers = [rng.randint(1, 10) for _ in range(rng.randint(2, {3: 5, 4: 3, 5: 2}[n]))]
        beta = sum(2 * sum(a for a, bit in zip(numbers, mask) if bit) == sum(numbers)
                   for mask in it.product((0, 1), repeat=len(numbers)))
        kind = "partition" if beta else "no_partition"
        if counts[kind] >= (59 if beta else 60):
            continue
        diff = reduction(n, numbers)
        m = len(diff[0][1])
        observed = sum(ef(diff, a) for a in allocations(n, m))
        assert observed == n * math.factorial(n - 2) * (n - 2) * beta
        counts[kind] += 1
        counts["allocations"] += n**m
        counts["odd_total" if sum(numbers) % 2 else "even_total"] += 1
    report["reduction"] = dict(counts)

    outcomes = Counter()
    for run_id in range(400):
        if run_id % 4 == 0:
            n = rng.randint(3, 4)
            diff = differences(rival_values(ring(n)))
            m = 3
        else:
            n, m = rng.randint(2, 4), rng.randint(0, 6)
            diff = differences(random_values(n, m))
        expected = any(ef(diff, a) for a in allocations(n, m))
        assert dp_ef1(diff, m) == expected
        outcomes["ef1" if expected else "no_ef1"] += 1
    report["dynamic_program"] = dict(outcomes)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
