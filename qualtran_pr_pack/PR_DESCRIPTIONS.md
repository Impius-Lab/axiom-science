# Upstream `quantumlib/Qualtran` PR Package

This package contains two ready-to-submit PR candidates targeting `quantumlib/Qualtran` (verified live against `qualtran==0.7.0`, `cirq==1.7.0`, Python `3.12.10`, and unmodified `axiom==10.0.0`):

1. **PR Candidate 1 (`bug_fixes/`)**: Minimal bug fixes + regression tests for two live `qualtran==0.7.0` defects discovered during our full programmatic stub census (`56/125 = 44.8%` uncompiled stubs across `qualtran.bloqs.chemistry` and `qualtran.bloqs.arithmetic`).
2. **PR Candidate 2 (`certified_bloqs/`)**: Idiomatic, native `qualtran==0.7.0` `Bloq` implementations replacing flagship uncompiled chemistry & arithmetic stubs (`build_composite=False`) with **AXIOM v10.0.0 `BV-LRAT`-certified strict unitary Bennett `{X, CX, CCX}`** reversible gate decompositions (`0` ancilla garbage, $U_f^2 = I$).

---

## PR Candidate 1 — Fix Negative/Non-Monotonic `ScaleIntByReal` Costing & `ToContiguousIndex.on_classical_vals` Crash

### Summary
Fixes two verified defects in `qualtran==0.7.0`:

1. **`ScaleIntByReal` (`qualtran/bloqs/arithmetic/multiplication.py:358-408`) & `NewtonRaphsonApproxInverseSquareRoot` (`qualtran/bloqs/chemistry/trotter/grid_ham/inverse_sqrt.py:180-187`)**:
   - `ScaleIntByReal.build_call_graph()` evaluates Eq. D8 of Sanders et al. (`arXiv:2007.07391`, p. 70): `r_bitsize * (2 * i_bitsize - 1) - i_bitsize**2` without validating `r_bitsize >= i_bitsize`.
   - When `i_bitsize > r_bitsize`, `signature` silently constructs `QFxp(r_bitsize, r_bitsize - i_bitsize)` with a negative `num_frac`, and the Toffoli formula becomes non-monotonic (decreasing with larger `i_bitsize`) and strictly **negative** when `i_bitsize >= 2 * r_bitsize`:
     - `ScaleIntByReal(r_bitsize=12, i_bitsize=24)` returns **`-12` Toffolis**!
   - `NewtonRaphsonApproxInverseSquareRoot(x_sq_bitsize, poly_bitsize, target_bitsize)` passes `(self.poly_bitsize, self.x_sq_bitsize)` directly into `ScaleIntByReal`, causing non-monotonic chemistry Toffoli estimates across `n_p in {4, 6, 8, 10}` (`x_sq_bitsize = 2*n_p + 2`, `poly_bitsize=12`, `target_bitsize=24`):

     | `x_sq_bitsize` | Upstream `ScaleIntByReal(12, x_sq)` Toffolis | Upstream `NewtonRaphson` Toffolis | Patched `FixedScaleIntByReal` Guard | Patched `NewtonRaphson` Toffolis |
     |---:|---:|---:|:---:|---:|
     | `10` (`n_p=4`) | `128` | `1,298` | valid (`r >= i`) | `1,298` |
     | `12` | `132` | `1,302` | valid (`r >= i`) | `1,302` |
     | `14` (`n_p=6`) | `128` (drops) | `1,298` | raises `ValueError` | `1,352` |
     | `18` (`n_p=8`) | `96` (drops) | `1,266` | raises `ValueError` | `1,476` |
     | `22` (`n_p=10`) | `32` (drops) | `1,202` | raises `ValueError` | `1,632` |
     | `24` | **`-12` (negative!)** | `1,158` | raises `ValueError` | `1,722` |

   - **Patch (`bug_fixes/patch_scale_int_by_real.diff`):** Adds `__attrs_post_init__` on `ScaleIntByReal` requiring concrete `r_bitsize >= i_bitsize > 0`, and updates `NewtonRaphsonApproxInverseSquareRoot.build_call_graph()` to widen `scale_r_bitsize = smax(self.poly_bitsize, self.x_sq_bitsize)` (preserving symbolic `sympy` support and addressing the existing `# TODO` referencing `quantumlib/Qualtran#655`). Existing tests (`_nr_inv_sqrt(7, 8, 12)` and `test_newton_raphson_inverse_sqrt_bloq_counts(5, 15, 22)`) are 100% unchanged.

2. **`ToContiguousIndex.on_classical_vals` (`qualtran/bloqs/arithmetic/conversions/contiguous_index.py:65-85`)**:
   - Register `s` is declared `Side.THRU` (used as `Side.THRU` in `qualtran/bloqs/chemistry/thc/prepare.py:447` and `contiguous_index_test.py:31`), yet `on_classical_vals(self, mu, nu)` omits `s`, causing `ToContiguousIndex(4, 8).call_classically(mu=1, nu=2, s=0)` to crash with `TypeError: ToContiguousIndex.on_classical_vals() got an unexpected keyword argument 's'`.
   - **Patch (`bug_fixes/patch_to_contiguous_index.diff`):** Accepts `s`, validates `nu * (nu + 1) // 2 + mu < 2**s_bitsize` via `np.any(...)` (preserving both scalar `int` and `NDArray` `ClassicalValT` support), returns reversible XOR accumulation `s ^ (nu * (nu + 1) // 2 + mu)` (satisfying involution $U^2 = I$), and fixes the matching sign typo in `wire_symbol` (`⊕ν(ν-1)/2+μ` → `⊕ν(ν+1)/2+μ`).

### Reproduction & Verification
```powershell
.venv\Scripts\python.exe qualtran_pr_pack\bug_fixes\repro_bugs.py
.venv\Scripts\python.exe -m pytest -v qualtran_pr_pack\tests\test_pr_pack.py -k "bug1 or bug2 or repro"
```
Both diffs have been verified cleanly against verbatim `qualtran==0.7.0` sources via `git apply --check` (exit `0`).

---

## PR Candidate 2 — Native `qualtran==0.7.0` `BV-LRAT`-Certified Reversible Bloq Implementations

### Motivation
Our programmatic census of live `qualtran==0.7.0` (`docs/qualtran_stub_census.md`) found that **`56/125` (`44.8%`)** of concrete Bloqs in `qualtran.bloqs.chemistry` and `qualtran.bloqs.arithmetic`—and **`57/70` (`81.4%`)** of chemistry Bloqs when counting transitive stub dependencies—cannot decompose to elementary gates (`DecomposeNotImplementedError`).

`qualtran_pr_pack/certified_bloqs/axiom_certified_bloqs.py` wraps **8 flagship zero-trust `BV-LRAT`-certified oracle families** into native `qualtran==0.7.0` `Bloq` classes (`QBit()` / `QUInt(n)` `Signature`, `build_composite_bloq`, `on_classical_vals`, `QECGatesCost()`, `call_graph()`, and `.provenance` metadata bound to verbatim AXIOM `.axiom` + `.lrat.json` receipts) with **zero runtime shim needed for downstream callers**.

### Strict Unitary Bennett vs. MBU Honesty Framing
> **Important:** Every circuit in `certified_bloqs/` is compiled by unmodified AXIOM `v10.0.0` to **strict unitary Bennett `{X, CX, CCX}`** reversible gates (`U_f^2 = I`, `4` T-gates per Toffoli, **`0` mid-circuit measurements**, **`0` ancilla garbage**).
> Qualtran's built-in cost-formula stubs often assume **measurement-based uncomputation (MBU)** via Gidney's `And(uncompute=True)` (`4` T-gates forward, `0` T-gates on uncompute). The `MBU Proj*` column below is a **theoretical, unexecuted** estimate (`Phase-1 + Phase-2` Toffolis only) provided strictly for apples-to-apples context; all executed `QECGatesCost()` numbers are strict unitary Bennett `{X, CX, CCX}`.

### Flagship Certified Bloqs & Live `qualtran==0.7.0` Gate Comparison

| Certified Bloq (`certified_bloqs`) | Params | Qubits (`in/out/anc/tot`) | Executed Strict Bennett (`Toff / Cliff / T`) | Theoretical `MBU Proj*` (`Toff* / T*`) | Qualtran `0.7.0` Stub Counterpart (`QECGatesCost`) | `BV-LRAT` Receipt (`RUP / RAT`) |
|:---|:---|:---:|:---:|:---:|:---|:---:|
| `CertifiedFlagZeroAsFailure` | `n_p=4, fused` | `24/1/33/58` | `31 / 73 / 124` | `16* / 64*` | `FlagZeroAsFailure(4)` **STUB**: `Toff=14, T_eq=56` | `35 / 0` |
| `CertifiedFlagZeroAsFailure` | `n_p=8, fused` | `48/1/57/106` | `55 / 121 / 220` | `28* / 112*` | `FlagZeroAsFailure(8)` **STUB**: `Toff=26, T_eq=104` | `63 / 0` |
| `CertifiedTestNuLessThanMu` | `n_p=4, box` | `32/1/24/57` | `20 / 65 / 80` | `12* / 48*` | `TestNuLessThanMu(4)` **STUB**: `Toff=12, T_eq=48` | `264 / 0` |
| `CertifiedTestNuLessThanMu` | `n_p=8, box` | `64/1/48/113` | `40 / 129 / 160` | `24* / 96*` | `TestNuLessThanMu(8)` **STUB**: `Toff=24, T_eq=96` | `618 / 0` |
| `CertifiedSumOfSquares3D` | `n_p=4, fused` | `48/16/128/192` | `96 / 342 / 384` | `49* / 196*` | `SumOfSquares(4, k=3)` **STUB**: `Toff=43, T_eq=172` | `15,419 / 0` |
| `CertifiedSumOfSquares3D` | `n_p=6, fused` | `48/16/312/376` | `226 / 827 / 904` | `114* / 456*` | `SumOfSquares(6, k=3)` **STUB**: `Toff=101, T_eq=404` | `550,556 / 0` |
| `CertifiedTestNuInequalityFused` | `p=3, m=6, fused` | `163/1/329/493` | `241 / 836 / 964` | `121* / 484*` | `TestNuInequality(3, 6)` **STUB**: `Toff=114, And=13, T_eq=508` | `22,201 / 0` |
| `CertifiedTestNuInequalityFused` | `p=6, m=12, fused` | `163/1/1352/1516` | `951 / 3508 / 3804` | `476* / 1904*` | `TestNuInequality(6, 12)` **STUB**: `Toff=426, And=25, T_eq=1804` | `271,288 / 0` |
| `CertifiedInvertRealFixed` | `b=8` | `16/16/429/461` | `326 / 1106 / 1304` | `171* / 684*` | `InvertRealNumber(8, 4)` **STUB**: `Toff=312, And=24, T_eq=1344` | `15,203 / 0` |
| `CertifiedInvertRealFixed` | `b=12` | `16/16/920/952` | **`670 / 2386 / 2680`** | `343* / 1372*` | `InvertRealNumber(12, 6)` **STUB**: `Toff=929, And=49, T_eq=3912` | `29,052 / 0` |
| `CertifiedInvSqrtCoulombFixed` | `b=8` | `16/16/521/553` | `386 / 1356 / 1544` | `201* / 804*` | `NewtonRaphsonApproxInverseSquareRoot(8,8,8)` **STUB**: `Toff=194, And=7, T_eq=804` | `51,157 / 0` |
| `CertifiedInvSqrtCoulombFixed` | `b=16` | `16/16/946/978` | **`698 / 2434 / 2792`** | `357* / 1428*` | `NewtonRaphsonApproxInverseSquareRoot(16,16,16)` **STUB**: `Toff=842, And=15, T_eq=3428` | `113,472 / 0` |
| `CertifiedArcSinPolyFixed` | `b=8` | `16/16/1418/1450` | **`1091 / 3524 / 4364`** | `552* / 2208*` | `ArcSin(8, 7)` **STUB**: `Toff=7702, T_eq=30808` | `27,121 / 0` |
| `CertifiedArcSinPolyFixed` | `b=12` | `16/16/3324/3356` | **`3182 / 6976 / 12728`** | `1599* / 6396*` | `ArcSin(12, 11)` **STUB**: `Toff=15524, T_eq=62096` | `130,101 / 0` |
| `CertifiedZdLgtPlaquetteMod` | `d=3, plaquette` | `8/8/25/41` | `16 / 78 / 64` | `9* / 36*` | None in Qualtran `0.7.0` | `1,899 / 0` |
| `CertifiedZdLgtPlaquetteMod` | `d=7, plaquette` | `16/16/70/102` | `42 / 204 / 168` | `23* / 92*` | None in Qualtran `0.7.0` | `2,653 / 0` |
| `CertifiedZdLgtPlaquetteMod` | `d=16, plaquette` | `16/16/36/68` | `15 / 136 / 60` | `9* / 36*` | None in Qualtran `0.7.0` | `981 / 0` |

*Notable strict-Bennett wins even before MBU:* `CertifiedArcSinPolyFixed` reduces Toffoli/T-count by **`7.06x`** (`b=8`) and **`4.88x`** (`b=12`) over `ArcSin` stubs; `CertifiedInvertRealFixed(12)` reduces T-count by **`31.5%`** over `InvertRealNumber(12, 6)` (`2,680` vs `3,912`); `CertifiedInvSqrtCoulombFixed(16)` reduces T-count by **`18.6%`** over `NewtonRaphsonApproxInverseSquareRoot(16, 16, 16)` (`2,792` vs `3,428`) while formally proving the `x = 0` singularity clamp across all $65,536$ inputs.

### Independent Offline Zero-Trust `BV-LRAT` Verification
Every certified Bloq exposes `bloq.provenance.verify_lrat_command`, allowing any reviewer to independently re-verify the proof receipt against the verbatim `.axiom` specification using the `<1,600`-LoC `#![forbid(unsafe_code)]` TCB kernel (`0` Z3 in TCB):
```powershell
# Example: independently verify CertifiedInvertRealFixed(bitsize=12)
axiom verify-lrat track_a_qualtran_chem/fixedpt_lgt/specs/invert_real_fixed_b12.axiom `
  --function invert_real_fixed_b12 `
  --receipt track_a_qualtran_chem/fixedpt_lgt/receipts/invert_real_fixed_b12.lrat.json `
  --timeout-ms 60000 --json
```
Expected verdict: `"status": "VERIFIED_LRAT"`, `"hash_verified": true`, `"receipt_checked": true`, exit code `0` (1-byte receipt or source tamper fails closed with `E0331_LRAT_HASH_MISMATCH`).

### Test Plan
```powershell
.venv\Scripts\python.exe -m pytest -v qualtran_pr_pack\tests\test_pr_pack.py
```
