"""Owner: A. Alphabet constants, plaintext validation, text <-> group elements.

Conventions (contract section 3.2):
  * 27 symbols: blank = 0, A = 1, ..., Z = 26 (base 27).
  * A block holds k characters, k = largest integer with 27**k <= q.
  * Block -> number: big-endian base 27, last block padded with blanks.
  * Number m -> group element M: t = m + 1; M = t if t is a quadratic
    residue mod p, otherwise M = p - t (works because p = 3 mod 4, so -1
    is a non-residue and exactly one of t, p - t lies in G).
"""

ALPHABET = " ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # 27 symbols, blank = 0
BASE = len(ALPHABET)
_ALLOWED = set(ALPHABET)                 # set, so "AB" is not accepted as a "character"


def validate_plaintext(text: str) -> str:
    """Return the normalised text (uppercase, trailing blanks removed).

    Raise ValueError if text is empty / only blanks or has a character
    outside ALPHABET (digits, punctuation, diacritics, tabs, ...).
    """
    if not isinstance(text, str):
        raise ValueError("plaintext must be a string")
    for i, ch in enumerate(text):
        # check each original character, so the reported position is the user's
        if ch.upper() not in _ALLOWED:
            raise ValueError(f"invalid character {ch!r} at position {i}: "
                             f"only blank and letters A-Z are allowed")
    text = text.upper().rstrip(" ")      # trailing blanks look exactly like padding
    if not text:
        raise ValueError("plaintext is empty: it must contain at least one letter")
    return text


def block_size(q: int) -> int:
    """Largest k with 27**k <= q. Raise ValueError if k < 1."""
    k = 0
    while BASE ** (k + 1) <= q:
        k += 1
    if k < 1:
        raise ValueError(f"group too small: q = {q} cannot hold one character")
    return k


def encode_to_group(m: int, p: int, q: int) -> int:
    """Map a number 0 <= m < q to an element M of the QR subgroup G."""
    if not 0 <= m < q:
        raise ValueError(f"block value {m} out of range [0, q-1]")
    t = m + 1                            # t in [1, q], never 0
    # Euler's criterion: t is a QR mod p  <=>  t^q = 1 (mod p), since q = (p-1)/2
    return t if pow(t, q, p) == 1 else p - t


def decode_from_group(M: int, p: int, q: int) -> int:
    """Inverse of encode_to_group."""
    if not 1 <= M <= p - 1:
        raise ValueError(f"group element {M} out of range [1, p-1]")
    t = M if M <= q else p - M
    return t - 1


def _chunk_to_number(chunk: str) -> int:
    """Big-endian base 27: m = sum(index(ch_i) * 27^(k-1-i))."""
    m = 0
    for ch in chunk:
        m = m * BASE + ALPHABET.index(ch)
    return m


def _number_to_chunk(m: int, k: int) -> str:
    """Inverse of _chunk_to_number, always exactly k characters."""
    chars = []
    for _ in range(k):
        m, r = divmod(m, BASE)
        chars.append(ALPHABET[r])
    return "".join(reversed(chars))


def text_to_blocks(text: str, p: int, q: int) -> list[int]:
    """Validated text -> list of group elements M (calls validate_plaintext first)."""
    text = validate_plaintext(text)
    k = block_size(q)
    blocks = []
    for start in range(0, len(text), k):
        chunk = text[start:start + k].ljust(k, " ")   # pad last block with blanks
        blocks.append(encode_to_group(_chunk_to_number(chunk), p, q))
    return blocks


def blocks_to_text(blocks: list[int], p: int, q: int) -> str:
    """List of group elements -> text, trailing blanks removed.

    Raise ValueError if a decoded number is >= 27**k (not valid text).
    """
    k = block_size(q)
    limit = BASE ** k
    parts = []
    for M in blocks:
        m = decode_from_group(M, p, q)
        if not 0 <= m < limit:
            raise ValueError(f"decoded block {m} is not valid text (must be < 27^{k})")
        parts.append(_number_to_chunk(m, k))
    return "".join(parts).rstrip(" ")
