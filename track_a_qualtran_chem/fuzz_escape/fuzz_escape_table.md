# `kickmix` Fuzz-Escape Soundness Benchmark Results

- **AXIOM Engine:** `axiom-mcp-compiler v10.0.0`
- **Fuzz Protocol:** Uniform random sampling, `20` seeded trials per budget (`N in {10^4, 10^5, 10^6}`, base seed `20261207`)
- **AXIOM Deterministic Catch Rate:** **`10/10` (100.0%)** (`10/10` clean positive controls passed)

| ID | Bug Description | Trigger Prob `p` | Miss @ `10^4` (Emp / Exact) | Miss @ `10^5` (Emp / Exact) | Miss @ `10^6` (Emp / Exact) | AXIOM v10 Catch | AXIOM Time (ms) | Witness / Error |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| (a) | Coulomb 1/sqrt(x) x=0 singularity priority-encoder fallthrough | `1.53e-05` | 75% / 85.8% | 10% / 21.7% | 0% / 0.0% | **100%** | `10.4` | `x=0 (0b0000000000000000)` |
| (b) | 3D SumOfSquares 18-bit carry-wrap overflow at (255,255,255) | `5.96e-08` | 100% / 99.9% | 100% / 99.4% | 90% / 94.2% | **100%** | `33.0` | `nu_x=255 (0b11111111), nu_y=255 (0b11111111), nu_z=255 ...` |
| (c) | TestNuInequality strict `<` vs `<=` boundary slip on m = ||nu||^2 | `9.54e-07` | 95% / 99.1% | 90% / 90.9% | 35% / 38.5% | **100%** | `12.3` | `nu_x=165 (0b10100101), nu_y=186 (0b10111010), nu_z=213 ...` |
| (d) | FlagZeroAsFailure signed-magnitude -0 alias omission | `4.17e-07` | 100% / 99.6% | 100% / 95.9% | 65% / 65.9% | **100%** | `1.1` | `nu_x=128 (0b10000000), nu_y=128 (0b10000000), nu_z=128 ...` |
| (e) | InvertRealNumber Q0.20 single-ULP saturation-edge wrap at x=1 | `9.54e-07` | 100% / 99.1% | 80% / 90.9% | 20% / 38.5% | **100%** | `6.0` | `x=1 (0b00000000000000000001)` |
| (f) | TestNuLessThanMu off-by-one shift boundary at mu=2 | `6.81e-08` | 100% / 99.9% | 100% / 99.3% | 100% / 93.4% | **100%** | `2.3` | `nu_x=0 (0b0000000), nu_y=0 (0b0000000), nu_z=0 (0b00000...` |
| (g) | Z_7 LGT 8-link Wilson loop modular subtraction underflow wrap | `7.81e-06` | 80% / 92.5% | 40% / 45.8% | 0% / 0.0% | **100%** | `138.7` | `u1=0 (0b000), u2=0 (0b000), u3=0 (0b000), u4=0 (0b000),...` |
| (h) | Compressed 30-bit state-index carry-drop overflow (2^-30) | `9.31e-10` | 100% / 100.0% | 100% / 100.0% | 100% / 99.9% | **100%** | `3.6` | `a=1023 (0b1111111111), b=1023 (0b1111111111), c=1023 (0...` |
| (i) | Corrupted Phase-3 Bennett ancilla uncompute (omitted Toffoli, U_f^2 != I) | `0` (non-I/O) | 100% / 100.0% | 100% / 100.0% | 100% / 100.0% | **100%** | `61.6` | `inp=0 (0b0000), dirty ancilla q[10]=|1>` |
| (j) | 1-byte tampered BV-LRAT proof receipt (BLAKE3 digest flip) | `0` (non-I/O) | 100% / 100.0% | 100% / 100.0% | 100% / 100.0% | **100%** | `19.8` | `E0331_LRAT_HASH_MISMATCH (1-byte flip in receipt_blake3...` |

## Aggregate Miss Rates (Across All 10 Bugs)

| Budget `N` | Trial-0 Missed | Mean Empirical Miss Rate (20 trials) | Mean Analytical Miss Prob | AXIOM v10 Miss Rate |
|:---:|:---:|:---:|:---:|:---:|
| `10,000` | `9/10` | `95.0%` | `97.6%` | **`0.0%` (`0/10`)** |
| `100,000` | `8/10` | `82.0%` | `84.4%` | **`0.0%` (`0/10`)** |
| `1,000,000` | `8/10` | `61.0%` | `63.1%` | **`0.0%` (`0/10`)** |
