# Project Map

## Purpose
Course labs for Public Key Cryptography. Lab 1: compute gcd of two natural numbers.

## Status
- Lab 1: done (per learner, 2026-10-27).
- Lab 2 (current): sieve of Eratosthenes, all primes less than a given bound; lives in `Lab2/sieve.py` (implemented, verified).

## Lab 1 Requirements (done)
- C or Python, with commented code.
- Implement 3 different gcd algorithms for 2 natural numbers.
- At least one algorithm must work for numbers of arbitrary size.
- Comparative running-time analysis on at least 10 inputs, in time units that differentiate the algorithms.

## Components
- `Lab1/main.c` — currently Hello World template (verified).
- `Lab1/CMakeLists.txt` — CMake, C23, single target `Lab1` from main.c (verified).

## Main Flow
Not designed yet.

## Data and Trust Boundaries
None (local console program).

## Build and Deployment
Python (run `python gcd.py` once it exists). C/CMake template unused.

## Unknowns
- Timing method and units; choice of test inputs; output format of the analysis.
