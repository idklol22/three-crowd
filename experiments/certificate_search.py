"""Search for a pairwise probability majorant for the binary no-chores bound."""

import json
import math
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from scipy.special import gammaln, logsumexp

from .certificate_verify import pair_number

N, M = 96, 337
DENOMINATOR = 10**10


def coefficient_bound(phi, delta):
    sizes = np.arange(M + 1)
    log_a = (N - 1) * phi - delta * N * sizes**2 - gammaln(sizes + 1)
    lo, hi = -1000.0, 1000.0
    for _ in range(55):
        tilt = (lo + hi) / 2
        weights = np.exp(log_a + tilt * sizes - logsumexp(log_a + tilt * sizes))
        if weights @ sizes < M / N:
            lo = tilt
        else:
            hi = tilt
    shift = -max(log_a + tilt * sizes)
    a = np.exp(log_a + tilt * sizes + shift)
    coeff = np.array([1.0])
    power = N
    while power:
        if power & 1:
            coeff = np.convolve(coeff, a)[:M + 1]
        power //= 2
        if power:
            a = np.convolve(a, a)[:M + 1]
    result = math.lgamma(M + 1) + delta * M**2 - tilt * M - shift * N + math.log(coeff[M])
    return result, tilt, shift, weights


def search(destination):
    pairs = [(s, t) for s in range(M + 1) for t in range(s, M + 1)]
    rows = np.repeat(np.arange(len(pairs)), 2)
    a = coo_matrix((-np.ones(len(rows)), (rows, np.array(pairs).ravel())),
                   shape=(len(pairs), M + 1)).tocsc()
    g = np.array([math.log(pair_number(s, t)) - (s + t) * math.log(2) for s, t in pairs])
    squared = np.array([(s - t)**2 for s, t in pairs])
    sizes = np.arange(M + 1)
    best = math.inf
    for delta in [0.04715, 0.047, 0.0473, 0.0475, 0.0465, 0.048, 0.049, 0.05]:
        weights = np.exp(-0.75 * (sizes - M / N)**2) + 1e-8
        # Iterate the LP with progressively updated weights at the saddle point.
        for step in range(5):
            fit = linprog(weights, A_ub=a, b_ub=-g - delta * squared,
                          bounds=[(None, None)] * (M + 1), method="highs",
                          options={"primal_feasibility_tolerance": 1e-9})
            if not fit.success:
                raise RuntimeError(fit.message)
            phi = fit.x
            estimate, tilt, shift, stationary = coefficient_bound(phi, delta)
            if estimate < best:
                best = estimate
                record = {
                    "agents": N, "items": M, "denominator": DENOMINATOR,
                    "phi": np.ceil((phi + 3e-9) * DENOMINATOR).astype(np.int64).tolist(),
                    "delta": round(delta * DENOMINATOR), "tilt": round(tilt),
                    "shift": math.floor(shift),
                }
                destination.write_text(json.dumps(record, indent=2) + "\n")
                print(f"delta={delta:.5f}, iteration={step}, bound={math.exp(best):.12g}", flush=True)
            if estimate < math.log(0.95):
                return
            weights = 0.7 * weights + 0.3 * (stationary + 1e-8)


if __name__ == "__main__":
    search(Path(sys.argv[1]))
