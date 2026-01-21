"""
nd-probe: Integer factorization utilities.
"""

from typing import Dict, List, Tuple


def factorize(n: int) -> List[Tuple[int, int]]:
    """
    Return prime factorization as list of (prime, exponent) tuples.
    Example: factorize(12) -> [(2, 2), (3, 1)]
    """
    if n <= 1:
        return []

    factors = []
    d = 2
    while d * d <= n:
        exp = 0
        while n % d == 0:
            n //= d
            exp += 1
        if exp > 0:
            factors.append((d, exp))
        d += 1
    if n > 1:
        factors.append((n, 1))
    return factors


def is_power_of_2(n: int) -> bool:
    """Check if n is a power of 2."""
    if n <= 0:
        return False
    return (n & (n - 1)) == 0


def factorization_string(n: int) -> str:
    """
    Return human-readable factorization string.
    Example: factorization_string(12) -> "2^2 * 3"
    """
    if n <= 1:
        return str(n)

    factors = factorize(n)
    parts = []
    for prime, exp in factors:
        if exp == 1:
            parts.append(str(prime))
        else:
            parts.append(f"{prime}^{exp}")
    return " * ".join(parts)


def analyze_dimension(value: int) -> Dict:
    """
    Analyze a single dimension value.
    Returns dict with factorization info.
    """
    return {
        "value": value,
        "factorization": factorization_string(value),
        "is_power_of_2": is_power_of_2(value),
        "factors": factorize(value)
    }
