"""Owner: A. Key generation, save/load to keys/, public key validation.

Public key : (p, q, g1, g2, c, d, h)   with c = g1^x1 g2^x2, d = g1^y1 g2^y2, h = g1^z
Private key: (p, q, x1, x2, y1, y2, z) with each secret uniform in [0, q-1]
"""

import json
import os
import secrets

from alphabet import block_size
from number_theory import generate_safe_prime, is_in_subgroup, is_probable_prime, random_generator

DEFAULT_BITS = 256
MIN_BITS = 32

PUBLIC_FIELDS = ("p", "q", "g1", "g2", "c", "d", "h")
PRIVATE_FIELDS = ("p", "q", "x1", "x2", "y1", "y2", "z")


def generate_keys(bits: int = DEFAULT_BITS) -> tuple[dict, dict]:
    """Return (public_key, private_key) for a fresh safe-prime group of `bits` bits."""
    if not isinstance(bits, int) or bits < MIN_BITS:
        raise ValueError(f"key size must be an integer of at least {MIN_BITS} bits")
    p, q = generate_safe_prime(bits)
    g1 = random_generator(p, q)
    g2 = random_generator(p, q)
    while g2 == g1:
        g2 = random_generator(p, q)

    # "randomly generated in the required interval": uniform in [0, q-1]
    x1, x2, y1, y2, z = (secrets.randbelow(q) for _ in range(5))

    c = pow(g1, x1, p) * pow(g2, x2, p) % p
    d = pow(g1, y1, p) * pow(g2, y2, p) % p
    h = pow(g1, z, p)

    public_key = {"p": p, "q": q, "g1": g1, "g2": g2, "c": c, "d": d, "h": h}
    private_key = {"p": p, "q": q, "x1": x1, "x2": x2, "y1": y1, "y2": y2, "z": z}
    return public_key, private_key


def save_keys(public_key: dict, private_key: dict, folder: str = "keys") -> None:
    """Write public_key.json and private_key.json into `folder`."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "public_key.json"), "w", encoding="utf-8") as f:
        json.dump(public_key, f, indent=2)
    with open(os.path.join(folder, "private_key.json"), "w", encoding="utf-8") as f:
        json.dump(private_key, f, indent=2)


def _check_fields(key, fields: tuple, name: str) -> None:
    """Key must be a dict with every field present and an integer."""
    if not isinstance(key, dict):
        raise ValueError(f"{name} must be a JSON object")
    missing = [f for f in fields if f not in key]
    if missing:
        raise ValueError(f"{name} is missing: {', '.join(missing)}")
    for f in fields:
        if not isinstance(key[f], int) or isinstance(key[f], bool):
            raise ValueError(f"{name} field '{f}' must be an integer")


def _check_group(key: dict, name: str) -> None:
    """p = 2q + 1 with p, q prime and big enough to hold one character."""
    p, q = key["p"], key["q"]
    if p != 2 * q + 1:
        raise ValueError(f"{name}: p != 2q + 1")
    if not (is_probable_prime(q) and is_probable_prime(p)):
        raise ValueError(f"{name}: p and q must both be prime")
    block_size(q)                                  # raises if the group is too small


def validate_public_key(pk: dict) -> None:
    """Raise ValueError if keys are missing, p != 2q+1, or g1, g2, c, d, h are not in G."""
    _check_fields(pk, PUBLIC_FIELDS, "public key")
    _check_group(pk, "public key")
    p, q = pk["p"], pk["q"]
    for f in ("g1", "g2", "c", "d", "h"):
        if not is_in_subgroup(pk[f], p, q):
            raise ValueError(f"public key: {f} is not in the subgroup G")
    for f in ("g1", "g2"):
        if pk[f] == 1:
            raise ValueError(f"public key: {f} = 1 is not a generator")
    if pk["g1"] == pk["g2"]:
        raise ValueError("public key: g1 and g2 must be different")


def _load_json(path: str):
    """Read a JSON file; any I/O or parse error becomes ValueError."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ValueError(f"cannot read key file '{path}': {e}") from None


def load_public_key(path: str) -> dict:
    """Load and validate a public key."""
    pk = _load_json(path)
    validate_public_key(pk)
    return {f: pk[f] for f in PUBLIC_FIELDS}


def load_private_key(path: str) -> dict:
    """Load a private key: all fields integers, valid group, secrets in [0, q-1]."""
    sk = _load_json(path)
    _check_fields(sk, PRIVATE_FIELDS, "private key")
    _check_group(sk, "private key")
    for f in ("x1", "x2", "y1", "y2", "z"):
        if not 0 <= sk[f] < sk["q"]:
            raise ValueError(f"private key: {f} is outside [0, q-1]")
    return {f: sk[f] for f in PRIVATE_FIELDS}
