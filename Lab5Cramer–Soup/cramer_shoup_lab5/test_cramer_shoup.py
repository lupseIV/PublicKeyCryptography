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


"""
test_part_b.py  -  Member B's tests (B1-B8, test cases T1, T5-T8 of the plan).
Run with:   python -m unittest test_part_b -v
"""

import json
import os
import tempfile
import unittest

from cramer_shoup import (H, encrypt, encrypt_block, decrypt, decrypt_block,
                          validate_ciphertext, save_ciphertext, load_ciphertext)
from keygen import generate_keys

# Test group from the team plan, section 3.5
TEST_P = 14170049107003622843
TEST_Q = 7085024553501811421
TEST_G1 = 9
TEST_G2 = 25


def make_test_keys(x1=11, x2=22, y1=33, y2=44, z=55):
    """Build a key pair in the fixed test group (no prime generation needed)."""
    p = TEST_P
    pk = {"p": p, "q": TEST_Q, "g1": TEST_G1, "g2": TEST_G2,
          "c": (pow(TEST_G1, x1, p) * pow(TEST_G2, x2, p)) % p,
          "d": (pow(TEST_G1, y1, p) * pow(TEST_G2, y2, p)) % p,
          "h": pow(TEST_G1, z, p)}
    sk = {"p": p, "q": TEST_Q, "x1": x1, "x2": x2, "y1": y1, "y2": y2, "z": z}
    return pk, sk


class TestHash(unittest.TestCase):              # B1
    def test_deterministic_and_in_range(self):
        a = H(1, 2, 3, TEST_Q)
        self.assertEqual(a, H(1, 2, 3, TEST_Q))
        self.assertTrue(0 <= a < TEST_Q)
        self.assertNotEqual(H(1, 2, 3, TEST_Q), H(1, 2, 4, TEST_Q))


class TestEncryptDecrypt(unittest.TestCase):    # B2, B4, B5
    def setUp(self):
        self.pk, self.sk = make_test_keys()

    def test_round_trip(self):
        for text in ["HELLO WORLD", "A", "Z", "ATTACK AT DAWN",
                     "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG"]:
            self.assertEqual(decrypt(self.sk, self.pk, encrypt(self.pk, text)), text)

    def test_lowercase_is_normalised(self):
        self.assertEqual(decrypt(self.sk, self.pk, encrypt(self.pk, "attack at dawn")),
                         "ATTACK AT DAWN")

    def test_encryption_is_randomised(self):    # T5
        c1 = encrypt(self.pk, "HELLO")
        c2 = encrypt(self.pk, "HELLO")
        self.assertNotEqual(c1, c2)
        self.assertEqual(decrypt(self.sk, self.pk, c1), "HELLO")
        self.assertEqual(decrypt(self.sk, self.pk, c2), "HELLO")

    def test_invalid_plaintext(self):
        for bad in ["abc1", "hi!", "țară", "", "   "]:
            with self.assertRaises(ValueError):
                encrypt(self.pk, bad)

    def test_block_level(self):
        M = 4                                   # 2^2, a quadratic residue
        block = encrypt_block(self.pk, M)
        self.assertEqual(decrypt_block(self.sk, self.pk, block), M)


class TestTampering(unittest.TestCase):         # B4, T6, T8
    def setUp(self):
        self.pk, self.sk = make_test_keys()
        self.ct = encrypt(self.pk, "SECRET MESSAGE")

    def test_each_component_changed(self):
        p = self.pk["p"]
        for idx in range(4):
            for change in (lambda x: x + 1, lambda x: (x * TEST_G1) % p):
                block = list(self.ct[0])
                block[idx] = change(block[idx])
                with self.assertRaises(ValueError):
                    decrypt(self.sk, self.pk, [block] + self.ct[1:])

    def test_wrong_private_key(self):
        _, other_sk = make_test_keys(x1=1, x2=2, y1=3, y2=4, z=5)
        with self.assertRaises(ValueError):
            decrypt(other_sk, self.pk, self.ct)


class TestCiphertextValidation(unittest.TestCase):   # B3, T7
    def setUp(self):
        self.pk, _ = make_test_keys()
        self.good = list(encrypt(self.pk, "HI")[0])

    def assertRejected(self, ct):
        with self.assertRaises(ValueError):
            validate_ciphertext(self.pk, ct)

    def test_valid(self):
        self.assertEqual(validate_ciphertext(self.pk, [self.good]), [tuple(self.good)])

    def test_bad_structure(self):
        self.assertRejected([])
        self.assertRejected("not a list")
        self.assertRejected(None)
        self.assertRejected([self.good[:3]])
        self.assertRejected([self.good + [1]])
        self.assertRejected({"no_blocks": []})

    def test_bad_values(self):
        p = self.pk["p"]
        for bad in ["123", 0, -5, p, p + 10, True, 1.5, p - 1]:   # p-1 is not a QR
            block = list(self.good)
            block[0] = bad
            self.assertRejected([block])


class TestFiles(unittest.TestCase):             # B6
    def setUp(self):
        self.pk, self.sk = make_test_keys()
        self.tmp = tempfile.mkdtemp()

    def test_save_load_round_trip(self):
        path = os.path.join(self.tmp, "ct.json")
        save_ciphertext(encrypt(self.pk, "FILE TEST"), path)
        self.assertEqual(decrypt(self.sk, self.pk, load_ciphertext(path)), "FILE TEST")

    def test_corrupt_files(self):
        path = os.path.join(self.tmp, "bad.json")
        for content in ["{not json", "[1, 2, 3]", json.dumps({"blocks": 5})]:
            with open(path, "w") as f:
                f.write(content)
            with self.assertRaises(ValueError):
                load_ciphertext(path)
        with self.assertRaises(ValueError):
            load_ciphertext(os.path.join(self.tmp, "missing.json"))


class TestIntegrationWithKeygen(unittest.TestCase):    # T1 with Member A's keys
    def test_generated_keys(self):
        pk, sk = generate_keys(64)
        self.assertEqual(decrypt(sk, pk, encrypt(pk, "HELLO WORLD")), "HELLO WORLD")

    def test_256_bit_keys(self):
        pk, sk = generate_keys(256)
        text = "A LONGER MESSAGE THAT NEEDS MORE THAN ONE BLOCK AT ALL KEY SIZES " * 2
        self.assertEqual(decrypt(sk, pk, encrypt(pk, text)), text.rstrip())


if __name__ == "__main__":
    unittest.main(verbosity=2)



if __name__ == "__main__":
    unittest.main()
