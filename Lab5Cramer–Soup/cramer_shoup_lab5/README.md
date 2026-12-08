# Cramer-Shoup - Lab 5

## Structure
| File | Owner | Purpose |
|------|-------|---------|
| `alphabet.py` | A | alphabet constants, plaintext validation, text <-> blocks |
| `number_theory.py` | A | Miller-Rabin, safe prime generation, generators, QR helpers |
| `keygen.py` | A | key generation, key save/load, public key validation |
| `cramer_shoup.py` | B | hash H, encrypt, validate_ciphertext, decrypt |
| `main.py` | B | command-line menu (generate / encrypt / decrypt) |
| `test_cramer_shoup.py` | A + B | tests for each owner's functions |
| `keys/` | - | generated `public_key.json`, `private_key.json` (git-ignored) |
| `documentation.pdf` | A + B | documentation (to be added) |

## Run
```
python main.py
python -m unittest test_cramer_shoup
```
