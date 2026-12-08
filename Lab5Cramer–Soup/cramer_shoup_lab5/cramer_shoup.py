"""
cramer_shoup.py  -  Member B
Encryption, decryption, ciphertext validation and the hash H
for the Cramer-Shoup cryptosystem (Lab 5).

Notation (see the team plan, section 2):
    public key  pk = {p, q, g1, g2, c, d, h}
    private key sk = {p, q, x1, x2, y1, y2, z}
    one ciphertext block = (u1, u2, e, v)

All group values are taken mod p, all exponents mod q.
Every validation error raises ValueError with a readable message.
"""

import hashlib
import json
import secrets

# Member A's modules (contract, section 3.4)
from alphabet import text_to_blocks, blocks_to_text
from number_theory import is_in_subgroup


def H(u1: int, u2: int, e: int, q: int) -> int:
    """Hash (u1, u2, e) to an integer in [0, q-1].

    Contract 3.2: SHA-256 of the UTF-8 string "u1,u2,e" (decimal numbers
    joined by commas), read as a big-endian integer, reduced mod q.
    """
    data = f"{u1},{u2},{e}".encode("utf-8")
    digest = hashlib.sha256(data).digest()
    return int.from_bytes(digest, "big") % q


# --------------------------------------------------------------------------
# Encryption  (requirement iii)
# --------------------------------------------------------------------------
def encrypt_block(pk: dict, M: int) -> tuple:
    """Encrypt one group element M (M must be in the QR subgroup G).

    Returns the ciphertext block (u1, u2, e, v).
    """
    p, q = pk["p"], pk["q"]
    g1, g2, c, d, h = pk["g1"], pk["g2"], pk["c"], pk["d"], pk["h"]

    # Fresh random exponent k in [1, q-1] for EVERY block.
    # Reusing k would leak the ratio of two messages.
    k = secrets.randbelow(q - 1) + 1

    u1 = pow(g1, k, p)                 # u1 = g1^k
    u2 = pow(g2, k, p)                 # u2 = g2^k
    e = (pow(h, k, p) * M) % p         # e  = h^k * M   (ElGamal part)

    alpha = H(u1, u2, e, q)            # alpha = H(u1, u2, e)

    # v = c^k * d^(k*alpha): the check value that makes the scheme CCA2-secure
    v = (pow(c, k, p) * pow(d, (k * alpha) % q, p)) % p

    return (u1, u2, e, v)


def encrypt(pk: dict, plaintext: str) -> list:
    """Encrypt a plaintext with the public key.

    Plaintext validation is done by Member A's text_to_blocks
    (it calls validate_plaintext and raises ValueError on bad input).
    Returns a list of ciphertext blocks (u1, u2, e, v).
    """
    blocks = text_to_blocks(plaintext, pk["p"], pk["q"])
    return [encrypt_block(pk, M) for M in blocks]


# --------------------------------------------------------------------------
# Ciphertext validation  (requirement iv, structural part)
# --------------------------------------------------------------------------
def _is_int(x) -> bool:
    """True for real integers only (bool is a subclass of int, so exclude it)."""
    return isinstance(x, int) and not isinstance(x, bool)


def validate_ciphertext(pk: dict, ciphertext) -> list:
    """Check the structure of a ciphertext before decrypting it.

    Accepts a list of blocks or a dict {"blocks": [...]} (the file format).
    Every block must have exactly 4 integers, each in [1, p-1] and in the
    subgroup G (x^q = 1 mod p). Returns the cleaned list of tuples.
    Raises ValueError otherwise.
    """
    p, q = pk["p"], pk["q"]

    # allow the JSON file format {"blocks": [...]} as well
    if isinstance(ciphertext, dict):
        if "blocks" not in ciphertext:
            raise ValueError("Invalid ciphertext: missing 'blocks' field.")
        ciphertext = ciphertext["blocks"]

    if not isinstance(ciphertext, (list, tuple)):
        raise ValueError("Invalid ciphertext: it must be a list of blocks.")
    if len(ciphertext) == 0:
        raise ValueError("Invalid ciphertext: it contains no blocks.")

    names = ("u1", "u2", "e", "v")
    cleaned = []
    for i, block in enumerate(ciphertext, start=1):
        if not isinstance(block, (list, tuple)) or len(block) != 4:
            raise ValueError(f"Invalid ciphertext: block {i} must have exactly 4 values (u1, u2, e, v).")
        for name, x in zip(names, block):
            if not _is_int(x):
                raise ValueError(f"Invalid ciphertext: block {i}, {name} is not an integer.")
            if not (1 <= x <= p - 1):
                raise ValueError(f"Invalid ciphertext: block {i}, {name} is outside [1, p-1].")
            if not is_in_subgroup(x, p, q):
                raise ValueError(f"Invalid ciphertext: block {i}, {name} is not in the subgroup G.")
        cleaned.append(tuple(block))
    return cleaned



def decrypt_block(sk: dict, pk: dict, block) -> int:
    """Decrypt one (already structurally valid) block and return M.

    First the Cramer-Shoup integrity check:
        u1^(x1 + y1*alpha) * u2^(x2 + y2*alpha) == v  (mod p)
    If it fails, the ciphertext was modified (or the wrong key is used)
    and the block is rejected.
    """
    p, q = pk["p"], pk["q"]
    u1, u2, e, v = block

    alpha = H(u1, u2, e, q)

    exp1 = (sk["x1"] + sk["y1"] * alpha) % q
    exp2 = (sk["x2"] + sk["y2"] * alpha) % q
    check = (pow(u1, exp1, p) * pow(u2, exp2, p)) % p
    if check != v:
        raise ValueError("Invalid ciphertext: integrity check failed "
                         "(the ciphertext was modified or the key is wrong).")

    # M = e / u1^z = e * (u1^z)^(-1) mod p     (since u1^z = g1^(kz) = h^k)
    s = pow(u1, sk["z"], p)
    return (e * pow(s, -1, p)) % p


def decrypt(sk: dict, pk: dict, ciphertext) -> str:
    """Validate the ciphertext, decrypt every block and convert back to text."""
    if sk.get("p") != pk["p"] or sk.get("q") != pk["q"]:
        raise ValueError("The private key does not belong to this public key (p, q differ).")

    blocks = validate_ciphertext(pk, ciphertext)
    messages = [decrypt_block(sk, pk, b) for b in blocks]
    # Member A's function; raises ValueError if a block is not valid text
    return blocks_to_text(messages, pk["p"], pk["q"])


# --------------------------------------------------------------------------
# Ciphertext files  (format: {"blocks": [[u1, u2, e, v], ...]})
# --------------------------------------------------------------------------
def save_ciphertext(ct, path: str) -> None:
    """Save a ciphertext (list of blocks) as JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"blocks": [list(b) for b in ct]}, f, indent=2)


def load_ciphertext(path: str) -> list:
    """Load a ciphertext JSON file. Any read/format problem becomes ValueError.

    Only the file format is checked here; call validate_ciphertext for the
    mathematical checks (decrypt does that automatically).
    """
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise ValueError(f"Ciphertext file not found: {path}")
    except (json.JSONDecodeError, UnicodeDecodeError) as err:
        raise ValueError(f"Ciphertext file is not valid JSON: {err}")

    if not isinstance(data, dict) or "blocks" not in data:
        raise ValueError("Ciphertext file must contain an object with a 'blocks' list.")
    if not isinstance(data["blocks"], list):
        raise ValueError("'blocks' in the ciphertext file must be a list.")
    return data["blocks"]
