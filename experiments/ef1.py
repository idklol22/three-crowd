"""Allocation representation, swap checks, and exact dynamic programming."""

import itertools as it


def allocations(n, m):
    return it.product(range(n), repeat=m)


def differences(values):
    """Convert observer-holder-item utilities to ordered-pair differences."""
    return [[tuple(own - other for own, other in zip(row[i], candidate))
             for candidate in row] for i, row in enumerate(values)]


def signed_terms(allocation, i, j, diff):
    return [value if holder == j else -value
            for holder, value in zip(allocation, diff[i][j])
            if holder == i or holder == j]


def ef(diff, allocation, deletions=1):
    """Check each ordered swap after its best allowed deletions."""
    for i, j in it.permutations(range(len(diff)), 2):
        terms = signed_terms(allocation, i, j, diff)
        largest = sorted((d for d in terms if d > 0), reverse=True)
        if sum(terms) > sum(largest[:deletions]):
            return False
    return True


def literal_ef1(values, allocation):
    """Check by recomputing actual utilities before and after each swap."""
    for i, j in it.permutations(range(len(values)), 2):
        swapped = [j if k == i else i if k == j else k for k in allocation]
        if not any(
            sum(values[i][k][x] for x, k in enumerate(allocation) if x != drop)
            >= sum(values[i][k][x] for x, k in enumerate(swapped) if x != drop)
            for drop in range(-1, len(allocation))
        ):
            return False
    return True


def dp_ef1(diff, m):
    """Search allocations through their gain and deletion states."""
    n = len(diff)
    pairs = list(it.permutations(range(n), 2))
    states = {((0, 0),) * len(pairs)}
    for x in range(m):
        increments = [
            [diff[i][j][x] if holder == j else -diff[i][j][x] if holder == i else 0
             for i, j in pairs]
            for holder in range(n)
        ]
        states = {
            tuple((gain + d, max(best, d)) for (gain, best), d in zip(state, inc))
            for state in states for inc in increments
        }
    return any(all(gain <= best for gain, best in state) for state in states)
