"""The slot constructions and explicit allocations used in the proofs."""

from .ef1 import differences, ef


def holder_values(n, credits, slot):
    return [[tuple(credits if i == j else (0,) * len(credits)) + (slot(i, j),)
             for j in range(n)] for i in range(n)]


def rival_values(rivals, credits=(1, 2), slot_value=2):
    """Give each observer a self, rival, or other value for the slot."""
    return holder_values(
        len(rivals), credits,
        lambda i, j: slot_value if i == j else 0 if j == rivals[i] else 2 * slot_value,
    )


def ring(n):
    return tuple((i - 1) % n for i in range(n))


def two_item_construct(diff):
    n = len(diff)
    if ef(diff, (0, 0)):
        return (0, 0)
    for i in range(1, n):
        if all(v > 0 for v in diff[i][0]) or all(v < 0 for v in diff[0][i]):
            return next(a for a in ((0, i), (i, 0)) if ef(diff, a))
    raise AssertionError("Missing failed pair")


def rivalry_witness(rivals):
    n = len(rivals)
    if len(set(rivals)) < n:
        holder = next(i for i in range(n) if i not in rivals)
        return (rivals[holder], holder, holder)
    for holder, rival in enumerate(rivals):
        if rivals[rival] == holder:
            return (holder, rival, holder)
    return None


def reduction(n, numbers):
    """Return differences for the fixed-agent PARTITION construction."""
    total = sum(numbers)
    if total % 2:
        return differences(rival_values(ring(n)))
    target = total // 2
    large = [20 * target * 2**j for j in range(n - 2)]
    credits = [2 * value for value in numbers] + [2 * target - 1] + large
    cap = large[-1]
    return differences(holder_values(
        n, credits, lambda i, j: cap if i == j else 2 * cap if j == (i + 1) % n else 0,
    ))
