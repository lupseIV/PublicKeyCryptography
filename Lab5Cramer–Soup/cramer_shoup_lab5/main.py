"""
main.py  -  Member B
Command-line menu for the Cramer-Shoup project (Lab 5).

    1) Generate keys   -> keys/public_key.json, keys/private_key.json
    2) Encrypt         -> asks for a plaintext, writes ciphertext.json
    3) Decrypt         -> reads ciphertext.json, prints the plaintext
    4) Demo            -> round trip + tampering example
    0) Exit

All validation errors are ValueError; they are caught here and printed.
"""

import os

from keygen import generate_keys, save_keys, load_public_key, load_private_key
from cramer_shoup import (encrypt, decrypt, save_ciphertext, load_ciphertext)

# paths are relative to this file, so the program works from any folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEYS_DIR = os.path.join(BASE_DIR, "keys")
PUBLIC_KEY_PATH = os.path.join(KEYS_DIR, "public_key.json")
PRIVATE_KEY_PATH = os.path.join(KEYS_DIR, "private_key.json")
CIPHERTEXT_PATH = os.path.join(BASE_DIR, "ciphertext.json")

DEFAULT_BITS = 256
MIN_BITS = 32


def ask_bits() -> int:
    """Ask for the size of p in bits (Enter = default)."""
    answer = input(f"Size of p in bits [{DEFAULT_BITS}]: ").strip()
    if answer == "":
        return DEFAULT_BITS
    if not answer.isdigit() or int(answer) < MIN_BITS:
        raise ValueError(f"The size must be an integer >= {MIN_BITS}.")
    return int(answer)


def short(x: int, width: int = 20) -> str:
    """Shorten a big number for printing."""
    s = str(x)
    return s if len(s) <= width else s[:8] + "..." + s[-8:]


def print_ciphertext(ct) -> None:
    for i, (u1, u2, e, v) in enumerate(ct, start=1):
        print(f"  block {i}: u1={short(u1)}  u2={short(u2)}  e={short(e)}  v={short(v)}")


def menu_generate() -> None:
    bits = ask_bits()
    print(f"Generating a {bits}-bit safe prime and keys...")
    pk, sk = generate_keys(bits)
    save_keys(pk, sk, KEYS_DIR)
    print(f"Keys saved in {KEYS_DIR}")
    print(f"  p  = {pk['p']}")
    print(f"  g1 = {pk['g1']}\n  g2 = {pk['g2']}")


def menu_encrypt() -> None:
    pk = load_public_key(PUBLIC_KEY_PATH)
    text = input("Plaintext (blank and letters A-Z only): ")
    ct = encrypt(pk, text)                      # validates the plaintext
    save_ciphertext(ct, CIPHERTEXT_PATH)
    print(f"Ciphertext ({len(ct)} block(s)) saved in {CIPHERTEXT_PATH}:")
    print_ciphertext(ct)


def menu_decrypt() -> None:
    pk = load_public_key(PUBLIC_KEY_PATH)
    sk = load_private_key(PRIVATE_KEY_PATH)
    path = input(f"Ciphertext file [{CIPHERTEXT_PATH}]: ").strip() or CIPHERTEXT_PATH
    ct = load_ciphertext(path)
    text = decrypt(sk, pk, ct)                  # validates the ciphertext
    print(f"Plaintext: \"{text}\"")


def menu_demo() -> None:
    """Round trip with fresh small keys, then show that tampering is detected."""
    print("Generating 64-bit demo keys...")
    pk, sk = generate_keys(64)
    text = "HELLO FROM CRAMER SHOUP"
    ct = encrypt(pk, text)
    print(f"Plaintext : \"{text}\"")
    print("Ciphertext:")
    print_ciphertext(ct)
    print(f"Decrypted : \"{decrypt(sk, pk, ct)}\"")

    # change e of the first block by multiplying it with g1 (stays in G),
    # so only the integrity check with v can catch it
    u1, u2, e, v = ct[0]
    tampered = [(u1, u2, (e * pk["g1"]) % pk["p"], v)] + ct[1:]
    print("\nTampering: e of block 1 multiplied by g1 ...")
    try:
        decrypt(sk, pk, tampered)
        print("  !! tampering was NOT detected")
    except ValueError as err:
        print(f"  Rejected: {err}")

    print("\nInvalid plaintext \"HELLO 123\" ...")
    try:
        encrypt(pk, "HELLO 123")
    except ValueError as err:
        print(f"  Rejected: {err}")


def main() -> None:
    actions = {"1": menu_generate, "2": menu_encrypt, "3": menu_decrypt, "4": menu_demo}
    while True:
        print("\n=== Cramer-Shoup cryptosystem ===")
        print("1) Generate keys\n2) Encrypt\n3) Decrypt\n4) Demo (round trip + tampering)\n0) Exit")
        choice = input("> ").strip()
        if choice == "0":
            break
        action = actions.get(choice)
        if action is None:
            print("Unknown option.")
            continue
        try:
            action()
        except ValueError as err:
            print(f"Error: {err}")
        except FileNotFoundError as err:
            print(f"Error: file not found ({err.filename}). Generate the keys first (option 1).")


if __name__ == "__main__":
    main()
