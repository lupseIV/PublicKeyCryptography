"""Owners: A + B. Each writes tests for their own functions. Run: python -m unittest"""

import json
import os
import secrets
import tempfile
import unittest

from alphabet import (blocks_to_text, block_size, decode_from_group, encode_to_group,
                      text_to_blocks, validate_plaintext)
from keygen import generate_keys, load_private_key, load_public_key, save_keys, validate_public_key
from number_theory import generate_safe_prime, is_in_subgroup, is_probable_prime, random_generator

# Test group from contract section 3.5 (k = 13)
TEST_P = 14170049107003622843
TEST_Q = 7085024553501811421
TEST_G1 = 9
TEST_G2 = 25


# ---------------------------------------------------------------- A: alphabet.py
class TestAlphabet(unittest.TestCase):
    def test_validate_normalises(self):
        self.assertEqual(validate_plaintext("hello world"), "HELLO WORLD")
        self.assertEqual(validate_plaintext("attack at dawn   "), "ATTACK AT DAWN")   # T2

    def test_validate_rejects(self):                                                   # T4
        for bad in ["abc1", "hi!", "ţară", "", " ", "a\tb", "ß"]:
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate_plaintext(bad)

    def test_error_names_char_and_position(self):
        with self.assertRaisesRegex(ValueError, r"'1' at position 3"):
            validate_plaintext("abc1")

    def test_block_size(self):
        self.assertEqual(block_size(TEST_Q), 13)
        self.assertEqual(block_size(27), 1)
        with self.assertRaises(ValueError):
            block_size(26)

    def test_generators_in_group(self):
        for g in (TEST_G1, TEST_G2):
            self.assertEqual(pow(g, TEST_Q, TEST_P), 1)

    def test_encode_decode_random(self):
        for _ in range(200):
            m = secrets.randbelow(TEST_Q)
            M = encode_to_group(m, TEST_P, TEST_Q)
            self.assertTrue(is_in_subgroup(M, TEST_P, TEST_Q))
            self.assertEqual(decode_from_group(M, TEST_P, TEST_Q), m)
        for m in (0, TEST_Q - 1):                        # edges of the range
            self.assertEqual(decode_from_group(encode_to_group(m, TEST_P, TEST_Q), TEST_P, TEST_Q), m)
        with self.assertRaises(ValueError):
            encode_to_group(TEST_Q, TEST_P, TEST_Q)

    def test_round_trip_lengths(self):                                                 # T3
        k = block_size(TEST_Q)
        for n in (1, k - 1, k, k + 1, 3 * k, 3 * k + 5):
            text = "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ ") for _ in range(n - 1)) + "Z"
            blocks = text_to_blocks(text, TEST_P, TEST_Q)
            self.assertEqual(len(blocks), -(-n // k))
            self.assertEqual(blocks_to_text(blocks, TEST_P, TEST_Q), text)

    def test_leading_and_inner_blanks_kept(self):
        blocks = text_to_blocks("  a  b", TEST_P, TEST_Q)
        self.assertEqual(blocks_to_text(blocks, TEST_P, TEST_Q), "  A  B")

    def test_blocks_to_text_rejects_non_text(self):
        M = encode_to_group(27 ** 13, TEST_P, TEST_Q)    # valid group element, too big for 13 chars
        with self.assertRaises(ValueError):
            blocks_to_text([M], TEST_P, TEST_Q)


# ---------------------------------------------------------------- A: number_theory.py
class TestNumberTheory(unittest.TestCase):
    def test_miller_rabin(self):                                                       # T10
        self.assertFalse(is_probable_prime(561))
        self.assertFalse(is_probable_prime(1105))
        self.assertTrue(is_probable_prime(2 ** 61 - 1))
        self.assertTrue(is_probable_prime(2 ** 89 - 1))
        self.assertFalse(is_probable_prime(2 ** 67 - 1))  # composite Mersenne number
        for n, expected in [(0, False), (1, False), (2, True), (3, True), (4, False), (1999, True)]:
            self.assertEqual(is_probable_prime(n), expected, n)
        self.assertTrue(is_probable_prime(TEST_P) and is_probable_prime(TEST_Q))

    def test_safe_prime(self):
        for bits in (32, 64, 128):
            p, q = generate_safe_prime(bits)
            self.assertEqual(p.bit_length(), bits)
            self.assertEqual(p, 2 * q + 1)
            self.assertTrue(is_probable_prime(p) and is_probable_prime(q))

    def test_subgroup_and_generator(self):
        for _ in range(20):
            g = random_generator(TEST_P, TEST_Q)
            self.assertNotEqual(g, 1)
            self.assertTrue(is_in_subgroup(g, TEST_P, TEST_Q))
        self.assertFalse(is_in_subgroup(0, TEST_P, TEST_Q))
        self.assertFalse(is_in_subgroup(TEST_P, TEST_P, TEST_Q))
        self.assertFalse(is_in_subgroup(TEST_P - 1, TEST_P, TEST_Q))   # -1 is a non-residue
        self.assertFalse(is_in_subgroup(True, TEST_P, TEST_Q))


# ---------------------------------------------------------------- A: keygen.py
class TestKeygen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pk, cls.sk = generate_keys(64)

    def test_key_relations(self):
        pk, sk = self.pk, self.sk
        p, q = pk["p"], pk["q"]
        self.assertNotEqual(pk["g1"], pk["g2"])
        self.assertEqual(pk["c"], pow(pk["g1"], sk["x1"], p) * pow(pk["g2"], sk["x2"], p) % p)
        self.assertEqual(pk["d"], pow(pk["g1"], sk["y1"], p) * pow(pk["g2"], sk["y2"], p) % p)
        self.assertEqual(pk["h"], pow(pk["g1"], sk["z"], p))
        for f in ("x1", "x2", "y1", "y2", "z"):
            self.assertTrue(0 <= sk[f] < q)
        validate_public_key(pk)

    def test_256_bits(self):
        pk, _ = generate_keys()
        self.assertEqual(pk["p"].bit_length(), 256)
        self.assertEqual(block_size(pk["q"]), 53)

    def test_too_small(self):
        with self.assertRaises(ValueError):
            generate_keys(16)

    def test_save_load(self):
        with tempfile.TemporaryDirectory() as folder:
            save_keys(self.pk, self.sk, folder)
            self.assertEqual(load_public_key(os.path.join(folder, "public_key.json")), self.pk)
            self.assertEqual(load_private_key(os.path.join(folder, "private_key.json")), self.sk)

    def test_bad_public_keys(self):                                                    # T9
        pk = self.pk
        bad_keys = [
            {k: v for k, v in pk.items() if k != "h"},       # missing field
            {**pk, "c": "123"},                              # not an integer
            {**pk, "p": pk["p"] + 2},                        # p != 2q + 1
            {**pk, "g1": pk["p"] - pk["g1"]},                # non-residue, not in G
            {**pk, "h": 0},                                  # out of range
            {**pk, "g2": pk["g1"]},                          # g1 == g2
            {**pk, "g1": 1},                                 # not a generator
            [1, 2, 3],                                       # not an object
        ]
        for bad in bad_keys:
            with self.assertRaises(ValueError, msg=repr(bad)):
                validate_public_key(bad)

    def test_corrupt_files(self):                                                      # T9
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "public_key.json")
            for content in ['{"p": 23, "q": ', "not json", json.dumps({**self.pk, "d": 2})]:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                with self.assertRaises(ValueError):
                    load_public_key(path)
            with self.assertRaises(ValueError):
                load_public_key(os.path.join(folder, "missing.json"))
            sk_path = os.path.join(folder, "private_key.json")
            with open(sk_path, "w", encoding="utf-8") as f:
                json.dump({**self.sk, "z": self.sk["q"]}, f)  # secret outside [0, q-1]
            with self.assertRaises(ValueError):
                load_private_key(sk_path)


# TODO (B): tests for cramer_shoup.py (encrypt/decrypt round trip, tampered ciphertext rejected)


if __name__ == "__main__":
    unittest.main()
