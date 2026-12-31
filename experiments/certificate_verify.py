"""Verify the rational majorant and coefficient bound using integer arithmetic."""

import argparse
from decimal import Decimal, ROUND_CEILING, localcontext
import json
import math
from pathlib import Path

BITS = 1024
SCALE = 1 << BITS


def ceil_div(a, b):
    return -(-a // b)


def exp_interval(numerator, denominator, bits=BITS):
    """Return integer endpoints for exp(numerator / denominator) times scale."""
    scale = 1 << bits
    arg = abs(numerator)
    halvings = (2 * arg // denominator).bit_length()
    base = denominator << halvings
    lower = upper = term_lo = term_hi = scale
    for k in range(1, bits + 1):
        term_lo = term_lo * arg // (base * k)
        term_hi = ceil_div(term_hi * arg, base * k)
        lower += term_lo
        upper += term_hi
        if term_hi <= 1:
            # The reduced argument is at most one half. The omitted terms
            # sum to at most the last term by comparison to a geometric series.
            upper += term_hi
            break
    else:
        raise ArithmeticError("exponential series did not converge")
    for _ in range(halvings):
        lower = lower**2 // scale
        upper = ceil_div(upper**2, scale)
    if numerator < 0:
        return scale**2 // upper, ceil_div(scale**2, lower)
    return lower, upper


def pair_number(s, t):
    return sum(math.comb(s + t, k) for k in range(max(0, t - 1), min(s + t, t + 1) + 1))


def verify_pairs(phi, delta, denominator):
    if delta < 0 or denominator <= 0:
        raise ValueError("invalid parameter domain")
    checked = 0
    for s, p in enumerate(phi):
        for t in range(s, len(phi)):
            exponent = p + phi[t] - delta * (s - t)**2
            lower, _ = exp_interval(exponent, denominator)
            if (lower << (s + t)) < pair_number(s, t) * SCALE:
                raise ValueError(f"pair inequality not certified at ({s}, {t})")
            checked += 1
    return checked


def upper_product(a, b, degree):
    output = [0] * min(degree + 1, len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        for j, bj in enumerate(b[:len(output)-i]):
            output[i + j] += ai * bj
    return [ceil_div(value, SCALE) for value in output]


def verify(data):
    n, m, denominator = (data[key] for key in ("agents", "items", "denominator"))
    phi, delta, tilt, shift = (data[key] for key in ("phi", "delta", "tilt", "shift"))
    if len(phi) != m + 1:
        raise ValueError("wrong number of majorant terms")
    pair_count = verify_pairs(phi, delta, denominator)

    # Multiply each coefficient by exp(tilt*s + shift). The compensating
    # factor outside the coefficient is exp(-tilt*m - shift*n).
    coefficients = []
    for s, p in enumerate(phi):
        exponent = (n - 1) * p - delta * n * s**2 + (tilt * s + shift) * denominator
        _, upper = exp_interval(exponent, denominator)
        coefficients.append(ceil_div(upper, math.factorial(s)))
    powered = [SCALE]
    power = n
    while power:
        if power & 1:
            powered = upper_product(powered, coefficients, m)
        power //= 2
        if power:
            coefficients = upper_product(coefficients, coefficients, m)
    exponent = delta * m**2 - (tilt * m + shift * n) * denominator
    prefactor_bits = 4096
    _, upper_factor = exp_interval(exponent, denominator, prefactor_bits)
    numerator = upper_factor * powered[m] * math.factorial(m)
    divisor = SCALE << prefactor_bits
    verified = numerator < divisor
    with localcontext() as ctx:
        ctx.prec = 20
        ctx.rounding = ROUND_CEILING
        bound = str(Decimal(numerator) / Decimal(divisor))
    damaged = phi.copy()
    damaged[0] -= 10 * denominator
    try:
        verify_pairs(damaged, delta, denominator)
    except ValueError:
        damaged_rejected = True
    else:
        damaged_rejected = False
    return {
        "agents": n, "items": m, "pair_inequalities_checked": pair_count,
        "fixed_point_bits": BITS, "prefactor_bits": prefactor_bits, "upper_bound": bound, "bound_below_one": verified,
        "damaged_certificate_rejected": damaged_rejected,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("certificate", type=Path)
    args = parser.parse_args()
    result = verify(json.loads(args.certificate.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))
    if not (result["bound_below_one"] and result["damaged_certificate_rejected"]):
        raise SystemExit(1)
