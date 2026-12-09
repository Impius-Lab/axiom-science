# `axiom-science` — Formally Verified Fault-Tolerant Quantum Oracles for Google Qualtran

[![Qualtran: 0.7.0](https://img.shields.io/badge/Qualtran-0.7.0-blue.svg)]()
[![AXIOM: v12.2.0](https://img.shields.io/badge/AXIOM-v12.2.0-brightgreen.svg)]()
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)]()
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25019824.svg)](https://doi.org/10.5281/zenodo.25019824)

Formally verified reversible quantum chemistry, fixed-point, and `(2+1)D` $\mathbb{Z}_d$ lattice gauge theory (LGT) oracles compiled by **AXIOM** ([`Impius-Lab/axiom`](https://github.com/Impius-Lab/axiom)) to **Google Qualtran `0.7.0`** and **OpenQASM 3.0**, certified with standalone zero-trust **`BV-LRAT`** proof receipts (`0` Z3 / `0` CaDiCaL at verification time), plus a live programmatic stub census and `10`-bug fuzz-escape soundness benchmark.

---

## Headline Results

1. **Live `qualtran==0.7.0` Uncompiled-Stub Census ([`docs/qualtran_stub_census.md`](docs/qualtran_stub_census.md)):**
   - Walking all `82` non-test modules (`125` concrete `Bloq` subclasses across `qualtran.bloqs.chemistry` and `qualtran.bloqs.arithmetic`) reveals **`56/125` (`44.8%`)** direct uncompiled cost-formula stubs (`37/70 = 52.9%` chemistry, `19/55 = 34.5%` arithmetic, including `8/8` multiplication & `2/2` trigonometric Bloqs) and **`20`** transitively blocked chemistry Bloqs -> **`57/70` (`81.4%`)** of chemistry Bloqs cannot be flattened to elementary gates.
   - Concrete sweeps exposed **3 live upstream `qualtran==0.7.0` defects** (verified still present on `quantumlib/Qualtran` `HEAD`):
     - **`ScaleIntByReal(12, 24)` returns `-12` Toffolis** (`total_t_count = -48`) and causes non-monotonic Toffoli drops in `NewtonRaphsonApproxInverseSquareRoot` as `x_sq_bitsize` increases.
     - **`ToContiguousIndex.call_classically(mu=1, nu=2, s=0)` crashes with `TypeError`** (`s` declared `Side.THRU` in `signature` but missing from `on_classical_vals`).
     - **`ArcTan(8, 8)` returns symbolic `512*_c0`** even at concrete integer widths.
2. **68 Compiled Strict Unitary Bennett Bloqs + Zero-Trust `BV-LRAT` Receipts ([`track_a_qualtran_chem/`](track_a_qualtran_chem/)):**
   - `44` first-quantized chemistry oracles (`FlagZeroAsFailure`, `TestNuLessThanMu`, `SumOfSquares`, fused `TestNuInequality`, `alias_compare_swap`) + `24` fixed-point (`1/sqrt(x)`, `1/x`, `arcsin(x)`), `(2+1)D Z_d` LGT, and $\mathbb{F}_2$-bilinear oracles up to $2^{64}$ inputs.
   - Up to **`57.1%`** cross-bloq fusion Toffoli reductions, **`4.88x`–`7.06x`** savings over Qualtran's `ArcSin` stub, **`31.2%`** below Qualtran's MBU `InvertRealNumber(12, 6)` stub even under strict unitary Bennett (`0` mid-circuit measurements, $U_f^2 = I$, `0` ancilla garbage), and **`3.76x`** on $2^{64}$-input $\mathbb{F}_{2^{32}}$ Wiedemann tower multiplication.
   - All `.lrat.json` receipts in this public release are certified for live offline zero-solver replay with **`AXIOM v12.2.0`** ([`Impius-Lab/axiom`](https://github.com/Impius-Lab/axiom)); the archival December 7, 2026 `v10.0.0` manuscript snapshot is preserved intact under [`paper/`](paper/).
3. **10-Bug `kickmix` Fuzz-Escape Soundness Benchmark ([`track_a_qualtran_chem/fuzz_escape/`](track_a_qualtran_chem/fuzz_escape/)):**
   - Uniform random fuzzing misses **`95.0%`** ($10^4$ shots), **`82.0%`** ($10^5$ shots), and **`61.0%`** ($10^6$ shots) of defects across `10` realistic arithmetic, uncomputation, and receipt-integrity bugs, whereas AXIOM catches **`10/10`** deterministically in `1.1–138.7 ms`.
4. **Upstream Qualtran Reproducers & Native Certified Bloq Wrappers ([`qualtran_pr_pack/`](qualtran_pr_pack/)):**
   - Standalone reproducers for `ScaleIntByReal` and `ToContiguousIndex` (`qualtran_pr_pack/bug_fixes/repro_bugs.py`) plus `8` native `qualtran==0.7.0` certified `Bloq` families (`QBit`/`QUInt` signatures, zero runtime shim, verified against live `QECGatesCost()` and `decompose_bloq().call_classically()`).

---

## Quick Reproduction

Requires Python `3.12+` (`uv`), plus the `axiom` CLI binary built from [`Impius-Lab/axiom`](https://github.com/Impius-Lab/axiom) (`v12.2.0`) on `PATH` (or via `AXIOM_BIN`):

```bash
# 1. Sync isolated Python 3.12 environment (qualtran==0.7.0, cirq==1.7.0, pytest)
uv sync

# 2. Re-run the live Qualtran 0.7.0 uncompiled-stub census
uv run python docs/run_qualtran_stub_census.py

# 3. Reproduce the live Qualtran 0.7.0 ScaleIntByReal (-12 Toffolis) & ToContiguousIndex crashes
uv run python qualtran_pr_pack/bug_fixes/repro_bugs.py

# 4. Run the full pytest verification suite (242 tests: Qualtran interop, Cirq statevector,
#    fuzz-escape benchmark, native certified Bloqs, and zero-trust BV-LRAT replay)
#    Set AXIOM_BIN=/path/to/axiom (and AXIOM_Z3_PATH=/path/to/z3 for SMT fuzz-escape checks)
uv run pytest -v track_a_qualtran_chem/tests qualtran_pr_pack/tests
```

---

## Repository Layout

| Path | Contents |
| :--- | :--- |
| [`docs/run_qualtran_stub_census.py`](docs/run_qualtran_stub_census.py) | Programmatic census script walking `qualtran.bloqs.chemistry` and `qualtran.bloqs.arithmetic`. |
| [`docs/qualtran_stub_census.md`](docs/qualtran_stub_census.md) | Machine-generated census report + concrete width sweeps + live upstream stub pathologies. |
| [`docs/baseline_literature_tables.md`](docs/baseline_literature_tables.md) | Primary-source LaTeX-verified baseline tables for recent FTQC/chemistry/LGT/zero-trust literature. |
| [`track_a_qualtran_chem/`](track_a_qualtran_chem/) | `68` compiled oracles (`chem_oracles/`, `fixedpt_lgt/`), `fuzz_escape/` benchmark, `harness/`, and `tests/`. |
| [`qualtran_pr_pack/`](qualtran_pr_pack/) | Live `qualtran==0.7.0` bug reproducers, native certified `Bloq` wrappers, and standalone `pytest` suite. |
| [`paper/`](paper/) | Archival 13-page LaTeX preprint (`main.pdf`, `main.tex`, `refs.bib`, `tables/`, `arxiv_axiom_qualtran_v1.tar.gz`), archived at CERN Zenodo ([`10.5281/zenodo.25019824`](https://doi.org/10.5281/zenodo.25019824)). |

---

## Companion Public Repositories

- **[`Impius-Lab/axiom`](https://github.com/Impius-Lab/axiom):** AXIOM `v12.2.0` Safe-Rust compiler, zero-trust `BV-LRAT` TCB crates, and 14-tool MCP compiler server.
- **[`Impius-Lab/certiqec`](https://github.com/Impius-Lab/certiqec):** Formally verified numerical soundness suite (`CertiTesseract`, `CertiMWPF`, `CertiQEC-FP`) for QEC decoders.
- **[`Impius-Lab/omega-2-preprints`](https://github.com/Impius-Lab/omega-2-preprints):** Six self-contained mathematical & algorithmic complexity preprints with permanent Zenodo DOIs.

## Preprint & Citation

- **CERN Zenodo Preprint (v1, Open Access CC-BY-4.0):** H. Aguentil, *Closing the Compilation and Verification Gap in Fault-Tolerant Quantum Oracles: Live Qualtran Stub Census, Zero-Trust BV-LRAT Certification, and Fuzz-Escape Analysis* (2026), DOI: [`10.5281/zenodo.25019824`](https://doi.org/10.5281/zenodo.25019824) (concept DOI: `10.5281/zenodo.25019823`).

## License

Apache License 2.0 ([`LICENSE`](LICENSE)).
