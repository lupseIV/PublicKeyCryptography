# Learning Progress

## GCD algorithm choice
- Introduced (AI): five candidate algorithms (trial, Euclid subtraction, Euclid remainder, binary/Stein, prime factorization).
- Demonstrated reasoning: excluded trial division and subtraction Euclid for large inputs (subtraction degrades with a large gap between a and b); noted factoring large numbers is hard.
- Needs reinforcement: "hard" vs "unsolved" (no known efficient classical algorithm); difference between an algorithm being slow on big numbers vs. a C program being able to *represent* big numbers.
- Decided: switched to Python; Euclid-remainder chosen for arbitrary size (no hand-written bignum needed). Trio confirmed: Euclid remainder, binary GCD, factorization.

## Python basics / Euclid implementation
- Learner wrote iterative Euclid in `Lab1/main.py` (chose loop over recursion; chose function form for reuse in timing).
- Fixed `input()` str-to-int bug after AI explained `%` string formatting; verified on (5,10),(10,5),(48,18),(7,0),(0,0),(17,13).
- Needs reinforcement: comments still missing (lab requirement).

## Binary GCD
- Learner wrote recursive `binary_gcd` in `Lab1/binary_gcd.py` (option c: `<< 1` on return when both even). Correct on small/medium inputs.
- Learner converted to loop (chose option a: counter k, `<< k` at end). First had inverted loop condition (`while b == 0 or a == 0`); fixed to `while b != 0 and a != 0` after AI explained loop condition = negated base case. 300-digit case now runs. Comments still missing.
- Introduced (AI): why binary GCD is slower in Python: ~1 bit removed per step (2083 vs 579 steps at 300 digits) + interpreter overhead per step; `%` on big ints runs in C.
- Learner set RUNS = 1 in main.py; AI flagged that single-call timings are noisy.

## Benchmark
- AI implemented benchmark in `Lab1/main.py` at learner's explicit request (5 cases, perf_counter_ns, 1000 runs, avg, ns/µs, correctness check vs math.gcd). Learner has not yet reasoned about timing design.

## Factorization GCD
- Learner wrote `Lab1/factor_gcd.py`: dict prime->exponent (chose Q1 b), trial division without sqrt bound (Q2 not answered), min-exponent combine. Self-fixed float `/=` -> `//=`, missing `d += 1`, and min-exponent logic while AI was testing.
- Learner then fixed KeyError (`b_factors.get(p, 0)`), the 0-input hang, and added the sqrt bound after AI hints.

- Learner added sqrt stop + leftover prime. Leftover-overwrite bug explained by AI (trace of 1_000_000); AI applied fix `factors.get(a,0)+1` at learner's request. Zero case fixed (`return max(a,b)`).
- Learner chose timeout option (c) with 1 s, then separate-process option (a); AI implemented `probe()` in main.py at learner's request (Concept explained: no signal.alarm on Windows, threads can't be killed, process start overhead excluded from timing).

- AI added 10 more test cases (15 total) and docstrings/comments to gcd.py, binary_gcd.py, factor_gcd.py at learner's request. All 15 rows correct or "> 1 s".
- Dead second loop in factor_gcd kept (learner hasn't decided); commented as never changing gcd.

## Lab 1 status
Learner marked all of Lab 1 as done (2026-10-27). The dead-second-loop decision and the written running-time analysis are closed, not pending. The dead loop was left in place (commented).

## Sieve of Eratosthenes (Lab2)
- New task: generate all primes less than a bound, in `Lab2/`. Learner will not write code; AI implements after the learner's design is agreed.
- Learner design: boolean list (all true initially), walk up from 2, for each prime p cross out multiples starting at p*p (learner revised from 2p after reasoning that smaller multiples are already crossed), stop marking when p*p reaches bound, print indexes still true. Learner initially proposed a redundant trial-division check (and "square" instead of square root); AI explained that an unmarked number is prime by construction.
- AI-proposed details (confirmed with Implement): Python, `Lab2/sieve.py`, indices 0/1 false, list size n (primes < n), `sieve(n)` function plus input/print block, comments.
- Implemented `Lab2/sieve.py`; verified against trial division for n=0..59, 100, 101, 1000, 10007, 50000. Stage: implemented.

## Pending decision
None.

## Pollard p-1 (Lab3)
- Learner wrote `Lab3-Pollard/main.py` themselves: `pollard(N, b=100, a=-1)`, K = product of largest prime powers <= b, D = gcd(a^K - 1, N). Prime-power loop correct (fixed earlier `i =+ 1` bug and the off-by-one).
- Explained 3-arg `pow` (modular exponentiation).
- AI review (2026-11-07): random base can be 1 (always fails), -1 sentinel vs None, no gcd(a, N) pre-check, main() doesn't ask for base, random base not printed. Tested N=1403: (b=13,a=2) FAILURE because both 22 and 60 are 13-smooth (D=N); (b=5,a=2) SUCCESS 61.
- Learner asked why randint(2, N-2): explained N-1 = -1 mod N and K is even so (-1)^K = 1. AI applied fixes 1-4 (2026-11-07), tested.
- Learner chose A (empty input = random base); implemented and tested 2026-11-07. No pending decision.
- Learner rejected separate tests.py; AI put TEST_NS list + run_tests() in main.py (empty N input runs them, checks N % D == 0). pollard() returns D or None. Teaching point: K uses prime powers <= b (p-1 must be b-powersmooth).

## ElGamal team project (Lab4-Echipa-ElGamal)
- 2026-11-24: Learner explicitly skipped the learning loop for this step ("just make folders"). AI created the skeleton: step1_key_generation/, step2_encryption/, step3_decryption/, main.py, README.md. The stub signatures and the (p, g, h) / (c1, c2) formats were chosen by the AI and not reasoned through by the learner.
- Split (AI assumption, needs confirming): learner does steps 1+2, colleague does step 3 + main.
- 2026-11-24: Split corrected: learner owns steps 1 + 3, colleague owns step 2 + main. Learner asked AI to implement steps 1 and 3 now (learner busy) and walk through them step by step later.
- Implemented: step1 (Miller-Rabin, safe prime p = 2q+1, generator test g^2 != 1 and g^q != 1, x in [1, p-2], h = g^x); step3 (s = c1^x, s^-1 via pow(s, -1, p), m = c2*s^-1). Tested round trip at 16/64/256/512 bits. 512-bit keygen ~29 s.
- PENDING: walkthrough of step 1 and step 3 with the learner (not yet done).
- 2026-11-24: Learner said "it has to be the ElGamal basic version"; AI explained steps 1+3 already are textbook ElGamal (only p/g selection uses safe prime + Miller-Rabin). Learner chose "Keep as is".
- 2026-11-24: Learner pasted course spec (1.1-1.4, 3.1). AI aligned code: private key a in [2, p-2] (was [1, p-2]), names a / ga / (alpha, beta), decryption written literally as pow(alpha, -a, p) * beta mod p. README, step2 docstring and main comments updated to the same names. Retested OK. Walkthrough still pending.
- 2026-11-24: AI explained step 1 walkthrough (Miller-Rabin, safe prime bit tricks, generator test via divisors of 2q with p=23 example, a range and secrets, pow, discrete log). Explained only; learner understanding not yet demonstrated. Step 3 walkthrough pending.
- 2026-11-24: AI explained step 3 walkthrough (alpha^a = shared secret, inverse via pow(alpha, -a, p), Fermat alternative alpha^(p-1-a), range check, worked example p=23 g=5 a=6 m=10 k=3 -> (10,14) -> 10). Explained only; understanding not yet demonstrated.
- 2026-11-24: AI flagged beta = 0 leak (blank encoded as m = 0). Learner's fix: placeholder "%" at index 0 so blank = 1. AI flagged "%" still accepted as input; learner chose to reject it. AI added ALLOWED_CHARS = ALPHABET[1:] used in validate_plaintext and fixed the comment. Tested: % rejected, no beta = 0, round trip OK.
