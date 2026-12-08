"""Owner: A. Number theory helpers for Cramer-Shoup.

Miller-Rabin primality test, safe prime generation (p = 2q + 1),
membership in the quadratic-residue subgroup G of order q, generators of G.
Randomness comes only from the `secrets` module.
"""

import secrets


def _small_primes(limit: int) -> list[int]:
    """Sieve of Eratosthenes: all primes < limit."""
    sieve = bytearray([1]) * limit
    sieve[0:2] = b"\x00\x00"
    for i in range(2, int(limit ** 0.5) + 1):
        if sieve[i]:
            sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
    return [i for i in range(limit) if sieve[i]]


SMALL_PRIMES = _small_primes(2000)


def _has_small_factor(n: int) -> bool:
    """True if n is divisible by a small prime other than itself (cheap filter)."""
    return any(n % sp == 0 and n != sp for sp in SMALL_PRIMES)


def is_probable_prime(n: int, rounds: int = 40) -> bool:
    """Miller-Rabin test: trial division by small primes, then `rounds` random bases.

    A composite passes with probability at most 4^(-rounds).
    """
    if n < 2:
        return False
    for sp in SMALL_PRIMES:
        if n % sp == 0:
            return n == sp
    # n - 1 = 2^s * d with d odd
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2          # a in [2, n-2]
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False                          # a is a witness: n is composite
    return True


def generate_safe_prime(bits: int) -> tuple[int, int]:
    """Return (p, q) with p = 2q + 1, both prime, and p exactly `bits` bits long."""
    if bits < 8:
        raise ValueError("safe prime needs at least 8 bits")
    while True:
        # q has bits-1 bits (top bit set) and is odd, so p = 2q+1 has exactly `bits` bits
        q = secrets.randbits(bits - 1) | (1 << (bits - 2)) | 1
        p = 2 * q + 1
        # cheap filter first: most candidates die here, before any pow()
        if _has_small_factor(q) or _has_small_factor(p):
            continue
        # one round on both before the full test, so composites are rejected fast
        if (is_probable_prime(q, 1) and is_probable_prime(p, 1)
                and is_probable_prime(q) and is_probable_prime(p)):
            return p, q


def is_in_subgroup(x: int, p: int, q: int) -> bool:
    """x is in G (quadratic residues mod p)  <=>  1 <= x <= p-1 and x^q = 1 (mod p)."""
    return (isinstance(x, int) and not isinstance(x, bool)
            and 1 <= x <= p - 1 and pow(x, q, p) == 1)


def random_generator(p: int, q: int) -> int:
    """Random generator of G: g = a^2 mod p for random a in [2, p-2], g != 1.

    G has prime order q, so every element other than 1 generates it.
    """
    while True:
        a = secrets.randbelow(p - 3) + 2
        g = pow(a, 2, p)
        if g != 1:
            return g
