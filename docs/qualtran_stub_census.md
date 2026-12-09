# Live Qualtran Uncompiled Cost-Formula Stub Census

**Environment Provenance:** `qualtran==0.7.0`, `cirq==1.7.0`, Python `3.12.10` (generated programmatically by [`docs/run_qualtran_stub_census.py`](./run_qualtran_stub_census.py); raw machine-verified dataset in [`docs/qualtran_stub_census.json`](./qualtran_stub_census.json)).

## 1. Executive Summary

A programmatic walk of every non-test submodule under `qualtran.bloqs.chemistry` and `qualtran.bloqs.arithmetic` in live `qualtran 0.7.0` reveals that a large fraction of chemistry and arithmetic Bloqs are **uncompiled cost-formula stubs**: they define register signatures and analytical `build_call_graph` / `QECGatesCost()` formulas, yet omit both `build_composite_bloq` and Cirq `decompose_from_registers`, raising `DecomposeNotImplementedError` upon calling `decompose_bloq()`.

| Package Root | Non-test Modules | Concrete `Bloq`s | `build_composite_bloq` Not Overridden | Decomposable via Cirq / Custom `decompose_bloq` | **Uncompiled Stubs (`DecomposeNotImplementedError`)** | Public Stubs / `_shims` | Stubs with Working `on_classical_vals` | Transitively Blocked (All-Qualtran / Same-Scope) | Fully Flattenable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `qualtran.bloqs.chemistry` | 59 | 70 | 39 | 2 | **37** | 37 / 0 | 0 | 20 / 19 | 13 |
| `qualtran.bloqs.arithmetic` | 23 | 55 | 26 | 7 | **19** | 15 / 4 | 3 | 0 / 0 | 36 |
| **Combined Total** | 82 | 125 | 65 | 9 | **56** | 52 / 4 | 3 | 20 / 19 | 49 |

> **Key Findings:**
> 1. **`37/70` (`52.9%`)** of all concrete `qualtran.bloqs.chemistry` Bloqs are direct uncompiled cost-formula stubs (`0` have working `on_classical_vals`).
> 2. **`19/55` (`34.5%`)** of all concrete `qualtran.bloqs.arithmetic` Bloqs (`15` public + `4` in `_shims`; excluding `1` effectively-abstract base class `_HalfComparisonBase` whose `@cached_property @abstractmethod` evades `inspect.isabstract`) are direct uncompiled stubs — including **8/8 (`100%`)** of `qualtran.bloqs.arithmetic.multiplication` (`InvertRealNumber`, `MultiplyTwoReals`, `PlusEqualProduct`, `Product`, `ScaleIntByReal`, `Square`, `SquareRealNumber`, `SumOfSquares`) and **2/2 (`100%`)** of `qualtran.bloqs.arithmetic.trigonometric` (`ArcSin`, `ArcTan`). Combined: **`56/125` (`44.8%`)**.
> 3. Another **`20`** decomposable chemistry Bloqs (`19` via `chemistry`/`arithmetic` stubs + `1` (`PrepareHubbard`) via cross-package `mod_arithmetic.mod_addition.ModAddK`) transitively terminate in uncompiled stubs — meaning **`57/70` (`81.4%`)** of all concrete `qualtran.bloqs.chemistry` Bloqs cannot be flattened to elementary gates in `qualtran 0.7.0`.
> 4. Across all `56` uncompiled stubs, only **`3`** (`ArcSin`, `PlusEqualProduct`, `Square`) execute cleanly under live `call_classically()`; additionally, 1 stub overrides `on_classical_vals` but fails live execution (`ToContiguousIndex` (`ERROR(TypeError)`: `ToContiguousIndex.on_classical_vals() got an unexpected keyword argument 's'`)); the remaining **`52`** raise `NotImplementedError`.

## 2. Track A Target Stubs: Concrete Width `QECGatesCost()` Baselines

The table below records live `get_cost_value(bloq, QECGatesCost())` outputs from `qualtran 0.7.0` for every uncompiled stub directly targeted by the `axiom-science` Track A verified reversible oracle suites, evaluated across `n_p in {4, 6, 8, 10}`, `n_m in {8, 12}`, and `bitsize in {8, 12, 16}`.

| Bloq (`qualtran.bloqs.*`) | Parameters | Sig Qubits | Toffoli | `And` | `T` | Rot | Clifford | Meas | `total_t_count` | `on_classical_vals` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `FlagZeroAsFailure` | `n_p=4` | 16 | 14 | 0 | 0 | 0 | 0 | 0 | 56 | `NotImplementedError` |
| `FlagZeroAsFailure` | `n_p=6` | 22 | 20 | 0 | 0 | 0 | 0 | 0 | 80 | `NotImplementedError` |
| `FlagZeroAsFailure` | `n_p=8` | 28 | 26 | 0 | 0 | 0 | 0 | 0 | 104 | `NotImplementedError` |
| `FlagZeroAsFailure` | `n_p=10` | 34 | 32 | 0 | 0 | 0 | 0 | 0 | 128 | `NotImplementedError` |
| `TestNuLessThanMu` | `n_p=4` | 20 | 12 | 0 | 0 | 0 | 0 | 0 | 48 | `NotImplementedError` |
| `TestNuLessThanMu` | `n_p=6` | 28 | 18 | 0 | 0 | 0 | 0 | 0 | 72 | `NotImplementedError` |
| `TestNuLessThanMu` | `n_p=8` | 36 | 24 | 0 | 0 | 0 | 0 | 0 | 96 | `NotImplementedError` |
| `TestNuLessThanMu` | `n_p=10` | 44 | 30 | 0 | 0 | 0 | 0 | 0 | 120 | `NotImplementedError` |
| `TestNuInequality` | `n_p=4, n_m=8` | 31 | 196 | 17 | 0 | 0 | 171 | 17 | 852 | `NotImplementedError` |
| `TestNuInequality` | `n_p=4, n_m=12` | 35 | 274 | 21 | 0 | 0 | 213 | 21 | 1180 | `NotImplementedError` |
| `TestNuInequality` | `n_p=6, n_m=8` | 39 | 314 | 21 | 0 | 0 | 199 | 21 | 1340 | `NotImplementedError` |
| `TestNuInequality` | `n_p=6, n_m=12` | 43 | 426 | 25 | 0 | 0 | 259 | 25 | 1804 | `NotImplementedError` |
| `TestNuInequality` | `n_p=8, n_m=8` | 47 | 456 | 25 | 0 | 0 | 219 | 25 | 1924 | `NotImplementedError` |
| `TestNuInequality` | `n_p=8, n_m=12` | 51 | 600 | 29 | 0 | 0 | 287 | 29 | 2516 | `NotImplementedError` |
| `TestNuInequality` | `n_p=10, n_m=8` | 55 | 622 | 29 | 0 | 0 | 239 | 29 | 2604 | `NotImplementedError` |
| `TestNuInequality` | `n_p=10, n_m=12` | 59 | 798 | 33 | 0 | 0 | 307 | 33 | 3324 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `x_sq=8, poly=8, target=8` | 24 | 194 | 7 | 0 | 0 | 46 | 7 | 804 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `x_sq=12, poly=12, target=12` | 36 | 462 | 11 | 0 | 0 | 74 | 11 | 1892 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `x_sq=16, poly=16, target=16` | 48 | 842 | 15 | 0 | 0 | 102 | 15 | 3428 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `n_p=4 (x_sq=10, poly=12, target=24)` | 46 | 1298 | 23 | 0 | 0 | 158 | 23 | 5284 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `n_p=6 (x_sq=14, poly=12, target=24)` | 50 | 1298 | 23 | 0 | 0 | 158 | 23 | 5284 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `n_p=8 (x_sq=18, poly=12, target=24)` | 54 | 1266 | 23 | 0 | 0 | 158 | 23 | 5156 | `NotImplementedError` |
| `NewtonRaphsonApproxInverseSquareRoot` | `n_p=10 (x_sq=22, poly=12, target=24)` | 58 | 1202 | 23 | 0 | 0 | 158 | 23 | 4900 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `x_sq=8, poly=8, out=8` | 48 | 165 | 21 | 0 | 0 | 138 | 21 | 744 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `x_sq=12, poly=12, out=12` | 72 | 393 | 33 | 0 | 0 | 222 | 33 | 1704 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `x_sq=16, poly=16, out=16` | 96 | 717 | 45 | 0 | 0 | 306 | 45 | 3048 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `n_p=4 (x_sq=10, poly=12, out=12)` | 70 | 393 | 33 | 0 | 0 | 222 | 33 | 1704 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `n_p=6 (x_sq=14, poly=12, out=12)` | 74 | 393 | 33 | 0 | 0 | 222 | 33 | 1704 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `n_p=8 (x_sq=18, poly=12, out=12)` | 78 | 393 | 33 | 0 | 0 | 222 | 33 | 1704 | `NotImplementedError` |
| `PolynmomialEvaluationInverseSquareRoot` | `n_p=10 (x_sq=22, poly=12, out=12)` | 82 | 393 | 33 | 0 | 0 | 222 | 33 | 1704 | `NotImplementedError` |
| `SumOfSquares` | `bitsize=8, k=3` | 42 | 183 | 0 | 0 | 0 | 0 | 0 | 732 | `NotImplementedError` |
| `SumOfSquares` | `bitsize=12, k=3` | 62 | 419 | 0 | 0 | 0 | 0 | 0 | 1676 | `NotImplementedError` |
| `SumOfSquares` | `bitsize=16, k=3` | 82 | 751 | 0 | 0 | 0 | 0 | 0 | 3004 | `NotImplementedError` |
| `SumOfSquares` | `n_p=4, k=3` | 22 | 43 | 0 | 0 | 0 | 0 | 0 | 172 | `NotImplementedError` |
| `SumOfSquares` | `n_p=6, k=3` | 32 | 101 | 0 | 0 | 0 | 0 | 0 | 404 | `NotImplementedError` |
| `SumOfSquares` | `n_p=8, k=3` | 42 | 183 | 0 | 0 | 0 | 0 | 0 | 732 | `NotImplementedError` |
| `SumOfSquares` | `n_p=10, k=3` | 52 | 289 | 0 | 0 | 0 | 0 | 0 | 1156 | `NotImplementedError` |
| `Square` | `bitsize=8` | 24 | 56 | 0 | 0 | 0 | 0 | 0 | 224 | `WORKS` |
| `Square` | `bitsize=12` | 36 | 132 | 0 | 0 | 0 | 0 | 0 | 528 | `WORKS` |
| `Square` | `bitsize=16` | 48 | 240 | 0 | 0 | 0 | 0 | 0 | 960 | `WORKS` |
| `Square` | `n_p=4` | 12 | 12 | 0 | 0 | 0 | 0 | 0 | 48 | `WORKS` |
| `Square` | `n_p=6` | 18 | 30 | 0 | 0 | 0 | 0 | 0 | 120 | `WORKS` |
| `Square` | `n_p=8` | 24 | 56 | 0 | 0 | 0 | 0 | 0 | 224 | `WORKS` |
| `Square` | `n_p=10` | 30 | 90 | 0 | 0 | 0 | 0 | 0 | 360 | `WORKS` |
| `InvertRealNumber` | `bitsize=8, num_frac=4` | 16 | 312 | 24 | 0 | 0 | 220 | 24 | 1344 | `NotImplementedError` |
| `InvertRealNumber` | `bitsize=12, num_frac=6` | 24 | 929 | 49 | 0 | 0 | 454 | 49 | 3912 | `NotImplementedError` |
| `InvertRealNumber` | `bitsize=16, num_frac=8` | 32 | 1635 | 67 | 0 | 0 | 618 | 67 | 6808 | `NotImplementedError` |
| `ArcSin` | `bitsize=8, num_frac=7` | 16 | 7702 | 0 | 0 | 0 | 0 | 0 | 30808 | `WORKS` |
| `ArcSin` | `bitsize=12, num_frac=11` | 24 | 15524 | 0 | 0 | 0 | 0 | 0 | 62096 | `WORKS` |
| `ArcSin` | `bitsize=16, num_frac=15` | 32 | 25986 | 0 | 0 | 0 | 0 | 0 | 103944 | `WORKS` |

## 3. Complete `qualtran.bloqs.chemistry` Uncompiled Stub Catalog (37 Bloqs)

| # | Module & Class | `decompose_bloq()` | Signature (Registers & Total Qubits) | Default `QECGatesCost()` | `on_classical_vals` |
|---:|---|---|---|---|---|
| 1 | `black_boxes.QROAM` | `DecomposeNotImplementedError` | `sel:QAny(4)(THRU), trg:QAny(8)(THRU)` (12q) | Toff=16 (T_eq=64) | `NotImplementedError` |
| 2 | `black_boxes.QROAMTwoRegs` | `DecomposeNotImplementedError` | `sel:QAny(4)(THRU), trg:QAny(8)(THRU)` (12q) | Toff=136 (T_eq=544) | `NotImplementedError` |
| 3 | `df.prepare.InnerPrepareDoubleFactorization` | `DecomposeNotImplementedError` | `xi:QAny(6)(THRU), offset:QAny(14)(THRU), rot:QAny(7)(THRU), succ_p:QBit()(THRU), p:QAny(6)(THRU)` (34q) | Toff=1033, And=13, Cliff=88, Meas=13 (T_eq=4184) | `NotImplementedError` |
| 4 | `df.prepare.OuterPrepareDoubleFactorization` | `DecomposeNotImplementedError` | `l:QAny(6)(THRU), succ_l:QBit()(THRU)` (7q) | Toff=58, And=17, Rot=2, Cliff=111, Meas=17 (T_eq=322) | `NotImplementedError` |
| 5 | `df.prepare.OutputIndexedData` | `DecomposeNotImplementedError` | `l:QAny(6)(THRU), l_ne_zero:QBit()(THRU), xi:QAny(6)(THRU), rot_data:QAny(8)(THRU), offset:QAny(14)(THRU)` (35q) | Toff=51 (T_eq=204) | `NotImplementedError` |
| 6 | `df.select_bloq.ProgRotGateArray` | `DecomposeNotImplementedError` | `offset:QAny(14)(THRU), p:QAny(6)(THRU), rotations:QAny(432)(THRU), spin:QBit()(THRU), sys:QAny(54)[2](THRU)` (561q) | Toff=5229 (T_eq=20916) | `NotImplementedError` |
| 7 | `pbc.first_quantization.prepare.UniformSuperpostionIJFirstQuantization` | `DecomposeNotImplementedError` | `i:QAny(4)(THRU), j:QAny(4)(THRU)` (8q) | Toff=42 (T_eq=168) | `NotImplementedError` |
| 8 | `pbc.first_quantization.prepare_nu.FlagZeroAsFailure` | `DecomposeNotImplementedError` | `nu:QAny(7)[3](THRU), flag_minus_zero:QBit()(RIGHT)` (22q) | Toff=20 (T_eq=80) | `NotImplementedError` |
| 9 | `pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot` | `DecomposeNotImplementedError` | `mu:QAny(6)(THRU), flag:QBit()(RIGHT)` (7q) | Toff=5 (T_eq=20) | `NotImplementedError` |
| 10 | `pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState` | `DecomposeNotImplementedError` | `mu:QAny(6)(THRU), nu:QAny(7)[3](THRU)` (27q) | Toff=15 (T_eq=60) | `NotImplementedError` |
| 11 | `pbc.first_quantization.prepare_nu.TestNuInequality` | `DecomposeNotImplementedError` | `mu:QAny(6)(THRU), nu:QAny(7)[3](THRU), m:QAny(8)(THRU), flag_minus_zero:QBit()(LEFT), flag_mu_prep:QBit()(LEFT), flag_ineq:QBit()(LEFT), succ:QBit()(THRU)` (39q) | Toff=314, And=21, Cliff=199, Meas=21 (T_eq=1340) | `NotImplementedError` |
| 12 | `pbc.first_quantization.prepare_nu.TestNuLessThanMu` | `DecomposeNotImplementedError` | `mu:QAny(6)(THRU), nu:QAny(7)[3](THRU), flag_nu_lt_mu:QBit()(RIGHT)` (28q) | Toff=18 (T_eq=72) | `NotImplementedError` |
| 13 | `pbc.first_quantization.prepare_t.PreparePowerTwoState` | `DecomposeNotImplementedError` | `r:QAny(8)(THRU)` (8q) | Toff=6 (T_eq=24) | `NotImplementedError` |
| 14 | `pbc.first_quantization.prepare_zeta.PrepareZetaState` | `DecomposeNotImplementedError` | `l:QAny(4)(THRU)` (4q) | Toff=10 (T_eq=40) | `NotImplementedError` |
| 15 | `pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj` | `DecomposeNotImplementedError` | `mu:QAny(8)(THRU), flag:QBit()(RIGHT)` (9q) | Toff=9 (T_eq=36) | `NotImplementedError` |
| 16 | `pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj` | `DecomposeNotImplementedError` | `r:QAny(8)(THRU)` (8q) | Toff=8 (T_eq=32) | `NotImplementedError` |
| 17 | `pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj` | `DecomposeNotImplementedError` | `w:QAny(2)(THRU), w_mean:QAny(2)(THRU), r:QAny(8)(THRU), s:QAny(8)(THRU)` (20q) | Toff=47 (T_eq=188) | `NotImplementedError` |
| 18 | `pbc.first_quantization.projectile.select_and_prepare.PrepareTUVSuperpositions` | `DecomposeNotImplementedError` | `tuv:QBit()(THRU), tepm:QAny(2)(THRU), uv:QAny(2)(THRU), flags:QBit()[4](THRU)` (9q) | Toff=50 (T_eq=200) | `NotImplementedError` |
| 19 | `pbc.first_quantization.projectile.select_t.SelectTFirstQuantizationWithProj` | `DecomposeNotImplementedError` | `flag_T:QBit()(THRU), flag_mean:QBit()(THRU), plus:QBit()(THRU), w:QAny(3)(THRU), w_mean:QAny(3)(THRU), r:QAny(8)(THRU), s:QAny(8)(THRU), p:QAny(8)[3](THRU)` (49q) | Toff=38 (T_eq=152) | `NotImplementedError` |
| 20 | `pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj` | `DecomposeNotImplementedError` | `flag_tuv:QBit()(THRU), flag_uv:QBit()(THRU), l:QAny(4)(THRU), rl:QAny(8)(THRU), nu:QAny(9)[3](THRU), p:QAny(8)[3](THRU), q:QAny(6)[3](THRU)` (83q) | Toff=288, And=42, Cliff=276, Meas=42 (T_eq=1320) | `NotImplementedError` |
| 21 | `pbc.first_quantization.select_and_prepare.PrepareTUVSuperpositions` | `DecomposeNotImplementedError` | `tuv:QBit()(THRU), uv:QBit()(THRU)` (2q) | Toff=32 (T_eq=128) | `NotImplementedError` |
| 22 | `pbc.first_quantization.select_and_prepare.UniformSuperpostionIJFirstQuantization` | `DecomposeNotImplementedError` | `i:QAny(4)(THRU), j:QAny(4)(THRU)` (8q) | Toff=42 (T_eq=168) | `NotImplementedError` |
| 23 | `pbc.first_quantization.select_t.SelectTFirstQuantization` | `DecomposeNotImplementedError` | `flag_T:QBit()(THRU), plus:QBit()(THRU), w:QAny(3)(THRU), r:QAny(6)(THRU), s:QAny(6)(THRU), p:QAny(6)[3](THRU)` (35q) | Toff=27 (T_eq=108) | `NotImplementedError` |
| 24 | `pbc.first_quantization.select_uv.ApplyNuclearPhase` | `DecomposeNotImplementedError` | `l:QAny(8)(THRU), Rl:QAny(8)(THRU), nu:QAny(6)[3](THRU)` (34q) | Toff=159 (T_eq=636) | `NotImplementedError` |
| 25 | `pbc.first_quantization.select_uv.SelectUVFirstQuantization` | `DecomposeNotImplementedError` | `flag_tuv:QBit()(THRU), flag_uv:QBit()(THRU), l:QAny(4)(THRU), rl:QAny(8)(THRU), nu:QAny(7)[3](THRU), p:QAny(6)[3](THRU), q:QAny(6)[3](THRU)` (71q) | Toff=261, And=36, Cliff=234, Meas=36 (T_eq=1188) | `NotImplementedError` |
| 26 | `sf.prepare.InnerPrepareSingleFactorization` | `DecomposeNotImplementedError` | `l:QAny(6)(THRU), p:QAny(6)(THRU), q:QAny(6)(THRU), succ_pq:QBit()(THRU)` (19q) | Toff=75821, And=19, Cliff=211, Meas=19 (T_eq=303408) | `NotImplementedError` |
| 27 | `sf.prepare.OuterPrepareSingleFactorization` | `DecomposeNotImplementedError` | `l:QAny(6)(THRU), succ_l:QBit()(THRU), l_ne_zero:QBit()(THRU), rot_aa:QBit()(THRU)` (9q) | Toff=44, And=36, Rot=2, Cliff=322, Meas=36 (T_eq=370) | `NotImplementedError` |
| 28 | `sf.select_bloq.SelectSingleFactorization` | `DecomposeNotImplementedError` | `p:QAny(6)(THRU), q:QAny(6)(THRU), spin:QBit()(THRU), succ_pq:QBit()(THRU), succ_l:QBit()(THRU)` (15q) | Toff=212 (T_eq=848) | `NotImplementedError` |
| 29 | `thc.select_bloq.THCRotations` | `DecomposeNotImplementedError` | `nu_eq_mp1:QBit()(THRU), data:QAny(8)(THRU), sel:QAny(6)(THRU), trg:QAny(54)(THRU)` (69q) | Toff=750 (T_eq=3000) | `NotImplementedError` |
| 30 | `trotter.grid_ham.inverse_sqrt.NewtonRaphsonApproxInverseSquareRoot` | `DecomposeNotImplementedError` | `x_sq:QAny(12)(THRU), poly:QAny(8)(THRU), target:QAny(12)(THRU)` (32q) | Toff=330, And=11, Cliff=74, Meas=11 (T_eq=1364) | `NotImplementedError` |
| 31 | `trotter.grid_ham.inverse_sqrt.PolynmomialEvaluationInverseSquareRoot` | `DecomposeNotImplementedError` | `x_sq:QAny(12)(THRU), in_coeff:QAny(8)[4](THRU), out:QAny(12)(THRU)` (56q) | Toff=165, And=21, Cliff=138, Meas=21 (T_eq=744) | `NotImplementedError` |
| 32 | `trotter.grid_ham.qvr.QuantumVariableRotation` | `DecomposeNotImplementedError` | `phi:QAny(8)(THRU)` (8q) | Rot=8 (T_eq=88) | `NotImplementedError` |
| 33 | `trotter.hubbard.hopping.HoppingPlaquette` | `DecomposeNotImplementedError` | `qubits:QBit()[4](THRU)` (4q) | T=8, Rot=2, Cliff=52 (T_eq=30) | `NotImplementedError` |
| 34 | `trotter.hubbard.hopping.HoppingTile` | `DecomposeNotImplementedError` | `system:QAny(8)[2](THRU)` (16q) | T=256, Rot=64, Cliff=1664 (T_eq=960) | `NotImplementedError` |
| 35 | `trotter.hubbard.hopping.HoppingTileHWP` | `DecomposeNotImplementedError` | `system:QAny(8)[2](THRU)` (16q) | And=62, T=256, Rot=12, Cliff=2350, Meas=62 (T_eq=636) | `NotImplementedError` |
| 36 | `trotter.hubbard.interaction.Interaction` | `DecomposeNotImplementedError` | `system:QAny(8)[2](THRU)` (16q) | Rot=64 (T_eq=704) | `NotImplementedError` |
| 37 | `trotter.hubbard.interaction.InteractionHWP` | `DecomposeNotImplementedError` | `system:QAny(8)[2](THRU)` (16q) | And=62, Rot=12, Cliff=686, Meas=62 (T_eq=380) | `NotImplementedError` |

## 4. Complete `qualtran.bloqs.arithmetic` Uncompiled Stub Catalog (19 Bloqs)

| # | Module & Class | `decompose_bloq()` | Signature (Registers & Total Qubits) | Default `QECGatesCost()` | `on_classical_vals` |
|---:|---|---|---|---|---|
| 1 | `_shims.CHalf` | `DecomposeNotImplementedError` | `ctrl:QBit()(THRU), x:QUInt(8)(THRU)` (9q) | 0 gates | `NotImplementedError` |
| 2 | `_shims.CSub` | `DecomposeNotImplementedError` | `ctrl:QBit()(THRU), x:QUInt(8)(THRU), y:QUInt(8)(THRU)` (17q) | And=15, Cliff=78, Meas=15 (T_eq=60) | `NotImplementedError` |
| 3 | `_shims.Lt` | `DecomposeNotImplementedError` | `x:QUInt(8)(THRU), y:QUInt(8)(THRU), out:QBit()(THRU)` (17q) | Toff=8 (T_eq=32) | `NotImplementedError` |
| 4 | `_shims.MultiCToffoli` | `DecomposeNotImplementedError` | `ctrl:QBit()[8](THRU), target:QBit()(THRU)` (9q) | Toff=6 (T_eq=24) | `NotImplementedError` |
| 5 | `comparison.GreaterThanConstant` | `DecomposeNotImplementedError` | `x:QUInt(8)(THRU), target:QBit()(THRU)` (9q) | And=8, Cliff=32, Meas=8 (T_eq=32) | `NotImplementedError` |
| 6 | `conversions.contiguous_index.ToContiguousIndex` | `DecomposeNotImplementedError` | `mu:QUInt(8)(THRU), nu:QUInt(8)(THRU), s:QUInt(16)(THRU)` (32q) | Toff=71 (T_eq=284) | `ERROR(TypeError)` |
| 7 | `conversions.ones_complement_to_twos_complement.SignedIntegerToTwosComplement` | `DecomposeNotImplementedError` | `x:QIntOnesComp(8)(LEFT), y:QInt(8)(RIGHT)` (16q) | Toff=6 (T_eq=24) | `NotImplementedError` |
| 8 | `lists.sort_in_place.SortInPlace` | `DecomposeNotImplementedError` | `xs:QUInt(8)[4](THRU), pi:BQUInt(2, 4)[4](THRU)` (40q) | And=1440, Cliff=16512, Meas=1440 (T_eq=8832) | `NotImplementedError` |
| 9 | `lists.symmetric_difference.SymmetricDifference` | `DecomposeNotImplementedError` | `S:QUInt(8)[4](THRU), T:QUInt(8)[4](THRU), diff:QUInt(8)[4](THRU), flag:QBit()(THRU)` (97q) | And=466, Cliff=4921, Meas=466 (T_eq=2632) | `NotImplementedError` |
| 10 | `multiplication.InvertRealNumber` | `DecomposeNotImplementedError` | `a:QFxp(8, 4)(THRU), result:QFxp(8, 4)(THRU)` (16q) | Toff=312, And=24, Cliff=220, Meas=24 (T_eq=1344) | `NotImplementedError` |
| 11 | `multiplication.MultiplyTwoReals` | `DecomposeNotImplementedError` | `a:QFxp(8, 8)(THRU), b:QFxp(8, 8)(THRU), result:QFxp(8, 8)(RIGHT)` (24q) | Toff=55 (T_eq=220) | `NotImplementedError` |
| 12 | `multiplication.PlusEqualProduct` | `DecomposeNotImplementedError` | `a:QUInt(8)(THRU), b:QUInt(8)(THRU), result:QUInt(16)(THRU)` (32q) | T=512 (T_eq=512) | `WORKS` |
| 13 | `multiplication.Product` | `DecomposeNotImplementedError` | `a:QUInt(8)(THRU), b:QUInt(8)(THRU), result:QUInt(16)(RIGHT)` (32q) | Toff=120 (T_eq=480) | `NotImplementedError` |
| 14 | `multiplication.ScaleIntByReal` | `DecomposeNotImplementedError` | `real_in:QFxp(8, 8)(THRU), int_in:QUInt(8)(THRU), result:QFxp(8, 0)(RIGHT)` (24q) | Toff=56 (T_eq=224) | `NotImplementedError` |
| 15 | `multiplication.Square` | `DecomposeNotImplementedError` | `a:QUInt(8)(THRU), result:QUInt(16)(RIGHT)` (24q) | Toff=56 (T_eq=224) | `WORKS` |
| 16 | `multiplication.SquareRealNumber` | `DecomposeNotImplementedError` | `a:QFxp(8, 8)(THRU), b:QFxp(8, 8)(THRU), result:QFxp(8, 8)(RIGHT)` (24q) | Toff=28 (T_eq=112) | `NotImplementedError` |
| 17 | `multiplication.SumOfSquares` | `DecomposeNotImplementedError` | `input:QUInt(8)[3](THRU), result:QUInt(18)(RIGHT)` (42q) | Toff=183 (T_eq=732) | `NotImplementedError` |
| 18 | `trigonometric.arcsin.ArcSin` | `DecomposeNotImplementedError` | `x:QFxp(8, 7)(THRU), result:QFxp(8, 7)(THRU)` (16q) | Toff=7702 (T_eq=30808) | `WORKS` |
| 19 | `trigonometric.arctan.ArcTan` | `DecomposeNotImplementedError` | `select:QAny(8)(THRU), sign:QBit()(THRU), target:QAny(8)(THRU)` (17q) | Toff=0, And=0, T=512*_c0, Rot=0, Cliff=0, Meas=0 (T_eq=512*_c0) | `NotImplementedError` |

## 5. Concrete Width Sweeps Across All Other Uncompiled Stubs

Full machine-verified width sweeps (`n_p in {4, 6, 8, 10}`, `n_m in {8, 12}`, `bitsize in {8, 12, 16}`) for every remaining uncompiled stub (excluding the 9 Track A targets already expanded in Section 2).

| Bloq | Sweep Point | Sig Qubits | `QECGatesCost()` |
|---|---|---:|---|
| `chemistry.black_boxes.QROAM` | `target_bitsize=8, data_size=64` | 14 | Toff=40 (T_eq=160) |
| `chemistry.black_boxes.QROAM` | `target_bitsize=12, data_size=64` | 18 | Toff=44 (T_eq=176) |
| `chemistry.black_boxes.QROAM` | `target_bitsize=16, data_size=64` | 22 | Toff=48 (T_eq=192) |
| `chemistry.black_boxes.QROAMTwoRegs` | `target_bitsize=8, data_a=16, data_b=16` | 12 | Toff=136 (T_eq=544) |
| `chemistry.black_boxes.QROAMTwoRegs` | `target_bitsize=12, data_a=16, data_b=16` | 16 | Toff=196 (T_eq=784) |
| `chemistry.black_boxes.QROAMTwoRegs` | `target_bitsize=16, data_a=16, data_b=16` | 20 | Toff=256 (T_eq=1024) |
| `chemistry.df.prepare.InnerPrepareDoubleFactorization` | `num_bits_state_prep=8` | 34 | Toff=969, And=13, Cliff=88, Meas=13 (T_eq=3928) |
| `chemistry.df.prepare.InnerPrepareDoubleFactorization` | `num_bits_state_prep=12` | 34 | Toff=1097, And=13, Cliff=88, Meas=13 (T_eq=4440) |
| `chemistry.df.prepare.InnerPrepareDoubleFactorization` | `num_bits_state_prep=16` | 34 | Toff=1225, And=13, Cliff=88, Meas=13 (T_eq=4952) |
| `chemistry.df.prepare.OuterPrepareDoubleFactorization` | `num_bits_state_prep=8` | 7 | Toff=54, And=17, Rot=2, Cliff=111, Meas=17 (T_eq=306) |
| `chemistry.df.prepare.OuterPrepareDoubleFactorization` | `num_bits_state_prep=12` | 7 | Toff=62, And=17, Rot=2, Cliff=111, Meas=17 (T_eq=338) |
| `chemistry.df.prepare.OuterPrepareDoubleFactorization` | `num_bits_state_prep=16` | 7 | Toff=70, And=17, Rot=2, Cliff=111, Meas=17 (T_eq=370) |
| `chemistry.df.prepare.OutputIndexedData` | `num_bits_rot_aa=8` | 35 | Toff=51 (T_eq=204) |
| `chemistry.df.prepare.OutputIndexedData` | `num_bits_rot_aa=12` | 39 | Toff=51 (T_eq=204) |
| `chemistry.df.prepare.OutputIndexedData` | `num_bits_rot_aa=16` | 43 | Toff=51 (T_eq=204) |
| `chemistry.df.select_bloq.ProgRotGateArray` | `num_bits_rot=8` | 561 | Toff=5229 (T_eq=20916) |
| `chemistry.df.select_bloq.ProgRotGateArray` | `num_bits_rot=12` | 777 | Toff=6309 (T_eq=25236) |
| `chemistry.df.select_bloq.ProgRotGateArray` | `num_bits_rot=16` | 993 | Toff=7389 (T_eq=29556) |
| `chemistry.pbc.first_quantization.prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=8` | 8 | Toff=42 (T_eq=168) |
| `chemistry.pbc.first_quantization.prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=12` | 8 | Toff=58 (T_eq=232) |
| `chemistry.pbc.first_quantization.prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=16` | 8 | Toff=74 (T_eq=296) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot` | `n_p=4` | 5 | Toff=3 (T_eq=12) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot` | `n_p=6` | 7 | Toff=5 (T_eq=20) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot` | `n_p=8` | 9 | Toff=7 (T_eq=28) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot` | `n_p=10` | 11 | Toff=9 (T_eq=36) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState` | `n_p=4` | 19 | Toff=9 (T_eq=36) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState` | `n_p=6` | 27 | Toff=15 (T_eq=60) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState` | `n_p=8` | 35 | Toff=21 (T_eq=84) |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState` | `n_p=10` | 43 | Toff=27 (T_eq=108) |
| `chemistry.pbc.first_quantization.prepare_t.PreparePowerTwoState` | `bitsize=8` | 8 | Toff=6 (T_eq=24) |
| `chemistry.pbc.first_quantization.prepare_t.PreparePowerTwoState` | `bitsize=12` | 12 | Toff=10 (T_eq=40) |
| `chemistry.pbc.first_quantization.prepare_t.PreparePowerTwoState` | `bitsize=16` | 16 | Toff=14 (T_eq=56) |
| `chemistry.pbc.first_quantization.prepare_zeta.PrepareZetaState` | `num_bits_nuc_pos=8` | 4 | Toff=10 (T_eq=40) |
| `chemistry.pbc.first_quantization.prepare_zeta.PrepareZetaState` | `num_bits_nuc_pos=12` | 4 | Toff=10 (T_eq=40) |
| `chemistry.pbc.first_quantization.prepare_zeta.PrepareZetaState` | `num_bits_nuc_pos=16` | 4 | Toff=10 (T_eq=40) |
| `chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj` | `n_p=4, bitsize_n=6` | 7 | Toff=7 (T_eq=28) |
| `chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj` | `n_p=6, bitsize_n=8` | 9 | Toff=9 (T_eq=36) |
| `chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj` | `n_p=8, bitsize_n=10` | 11 | Toff=11 (T_eq=44) |
| `chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj` | `n_p=10, bitsize_n=12` | 13 | Toff=13 (T_eq=52) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj` | `n_p=4, bitsize_n=6` | 6 | Toff=6 (T_eq=24) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj` | `n_p=6, bitsize_n=8` | 8 | Toff=8 (T_eq=32) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj` | `n_p=8, bitsize_n=10` | 10 | Toff=10 (T_eq=40) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj` | `n_p=10, bitsize_n=12` | 12 | Toff=12 (T_eq=48) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj` | `n_p=4, n_n=6, eta=10` | 16 | Toff=43 (T_eq=172) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj` | `n_p=6, n_n=8, eta=10` | 20 | Toff=47 (T_eq=188) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj` | `n_p=8, n_n=10, eta=10` | 24 | Toff=51 (T_eq=204) |
| `chemistry.pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj` | `n_p=10, n_n=12, eta=10` | 28 | Toff=55 (T_eq=220) |
| `chemistry.pbc.first_quantization.projectile.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=8, eta=10` | 9 | Toff=50 (T_eq=200) |
| `chemistry.pbc.first_quantization.projectile.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=12, eta=10` | 9 | Toff=74 (T_eq=296) |
| `chemistry.pbc.first_quantization.projectile.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=16, eta=10` | 9 | Toff=98 (T_eq=392) |
| `chemistry.pbc.first_quantization.projectile.select_t.SelectTFirstQuantizationWithProj` | `num_bits_n=8, eta=10` | 49 | Toff=38 (T_eq=152) |
| `chemistry.pbc.first_quantization.projectile.select_t.SelectTFirstQuantizationWithProj` | `num_bits_n=12, eta=10` | 69 | Toff=58 (T_eq=232) |
| `chemistry.pbc.first_quantization.projectile.select_t.SelectTFirstQuantizationWithProj` | `num_bits_n=16, eta=10` | 89 | Toff=78 (T_eq=312) |
| `chemistry.pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj` | `n_p=4, n_n=6, eta=10` | 65 | Toff=243, And=30, Cliff=192, Meas=30 (T_eq=1092) |
| `chemistry.pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj` | `n_p=6, n_n=8, eta=10` | 83 | Toff=288, And=42, Cliff=276, Meas=42 (T_eq=1320) |
| `chemistry.pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj` | `n_p=8, n_n=10, eta=10` | 101 | Toff=324, And=54, Cliff=360, Meas=54 (T_eq=1512) |
| `chemistry.pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj` | `n_p=10, n_n=12, eta=10` | 119 | Toff=360, And=66, Cliff=444, Meas=66 (T_eq=1704) |
| `chemistry.pbc.first_quantization.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=8, eta=10` | 2 | Toff=32 (T_eq=128) |
| `chemistry.pbc.first_quantization.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=12, eta=10` | 2 | Toff=36 (T_eq=144) |
| `chemistry.pbc.first_quantization.select_and_prepare.PrepareTUVSuperpositions` | `num_bits_t=16, eta=10` | 2 | Toff=40 (T_eq=160) |
| `chemistry.pbc.first_quantization.select_and_prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=8` | 8 | Toff=42 (T_eq=168) |
| `chemistry.pbc.first_quantization.select_and_prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=12` | 8 | Toff=58 (T_eq=232) |
| `chemistry.pbc.first_quantization.select_and_prepare.UniformSuperpostionIJFirstQuantization` | `eta=10, num_bits_rot_aa=16` | 8 | Toff=74 (T_eq=296) |
| `chemistry.pbc.first_quantization.select_t.SelectTFirstQuantization` | `n_p=4, eta=10` | 25 | Toff=17 (T_eq=68) |
| `chemistry.pbc.first_quantization.select_t.SelectTFirstQuantization` | `n_p=6, eta=10` | 35 | Toff=27 (T_eq=108) |
| `chemistry.pbc.first_quantization.select_t.SelectTFirstQuantization` | `n_p=8, eta=10` | 45 | Toff=37 (T_eq=148) |
| `chemistry.pbc.first_quantization.select_t.SelectTFirstQuantization` | `n_p=10, eta=10` | 55 | Toff=47 (T_eq=188) |
| `chemistry.pbc.first_quantization.select_uv.ApplyNuclearPhase` | `n_p=4, num_bits_nuc=8` | 28 | Toff=129 (T_eq=516) |
| `chemistry.pbc.first_quantization.select_uv.ApplyNuclearPhase` | `n_p=6, num_bits_nuc=8` | 34 | Toff=159 (T_eq=636) |
| `chemistry.pbc.first_quantization.select_uv.ApplyNuclearPhase` | `n_p=8, num_bits_nuc=8` | 40 | Toff=168 (T_eq=672) |
| `chemistry.pbc.first_quantization.select_uv.ApplyNuclearPhase` | `n_p=10, num_bits_nuc=8` | 46 | Toff=168 (T_eq=672) |
| `chemistry.pbc.first_quantization.select_uv.SelectUVFirstQuantization` | `n_p=4, eta=10` | 53 | Toff=195, And=24, Cliff=150, Meas=24 (T_eq=876) |
| `chemistry.pbc.first_quantization.select_uv.SelectUVFirstQuantization` | `n_p=6, eta=10` | 71 | Toff=261, And=36, Cliff=234, Meas=36 (T_eq=1188) |
| `chemistry.pbc.first_quantization.select_uv.SelectUVFirstQuantization` | `n_p=8, eta=10` | 89 | Toff=306, And=48, Cliff=318, Meas=48 (T_eq=1416) |
| `chemistry.pbc.first_quantization.select_uv.SelectUVFirstQuantization` | `n_p=10, eta=10` | 107 | Toff=342, And=60, Cliff=402, Meas=60 (T_eq=1608) |
| `chemistry.sf.prepare.InnerPrepareSingleFactorization` | `num_bits_state_prep=8` | 19 | Toff=75821, And=15, Cliff=167, Meas=15 (T_eq=303392) |
| `chemistry.sf.prepare.InnerPrepareSingleFactorization` | `num_bits_state_prep=12` | 19 | Toff=75821, And=23, Cliff=255, Meas=23 (T_eq=303424) |
| `chemistry.sf.prepare.InnerPrepareSingleFactorization` | `num_bits_state_prep=16` | 19 | Toff=75821, And=31, Cliff=343, Meas=31 (T_eq=303456) |
| `chemistry.sf.prepare.OuterPrepareSingleFactorization` | `num_bits_state_prep=8` | 9 | Toff=42, And=32, Rot=2, Cliff=278, Meas=32 (T_eq=346) |
| `chemistry.sf.prepare.OuterPrepareSingleFactorization` | `num_bits_state_prep=12` | 9 | Toff=46, And=40, Rot=2, Cliff=366, Meas=40 (T_eq=394) |
| `chemistry.sf.prepare.OuterPrepareSingleFactorization` | `num_bits_state_prep=16` | 9 | Toff=50, And=48, Rot=2, Cliff=454, Meas=48 (T_eq=442) |
| `chemistry.sf.select_bloq.SelectSingleFactorization` | `num_spin_orb=16` | 9 | Toff=28 (T_eq=112) |
| `chemistry.sf.select_bloq.SelectSingleFactorization` | `num_spin_orb=64` | 13 | Toff=124 (T_eq=496) |
| `chemistry.sf.select_bloq.SelectSingleFactorization` | `num_spin_orb=108` | 15 | Toff=212 (T_eq=848) |
| `chemistry.thc.select_bloq.THCRotations` | `num_bits_theta=8` | 69 | Toff=750 (T_eq=3000) |
| `chemistry.thc.select_bloq.THCRotations` | `num_bits_theta=12` | 73 | Toff=1182 (T_eq=4728) |
| `chemistry.thc.select_bloq.THCRotations` | `num_bits_theta=16` | 77 | Toff=1614 (T_eq=6456) |
| `chemistry.trotter.grid_ham.qvr.QuantumVariableRotation` | `phi_bitsize=8` | 8 | Rot=8 (T_eq=88) |
| `chemistry.trotter.grid_ham.qvr.QuantumVariableRotation` | `phi_bitsize=12` | 12 | Rot=12 (T_eq=132) |
| `chemistry.trotter.grid_ham.qvr.QuantumVariableRotation` | `phi_bitsize=16` | 16 | Rot=16 (T_eq=176) |
| `chemistry.trotter.hubbard.hopping.HoppingPlaquette` | `eps=1e-6` | 4 | T=8, Rot=2, Cliff=52 (T_eq=30) |
| `chemistry.trotter.hubbard.hopping.HoppingPlaquette` | `eps=1e-9` | 4 | T=8, Rot=2, Cliff=52 (T_eq=30) |
| `chemistry.trotter.hubbard.hopping.HoppingTile` | `length=8` | 16 | T=256, Rot=64, Cliff=1664 (T_eq=960) |
| `chemistry.trotter.hubbard.hopping.HoppingTile` | `length=12` | 24 | T=576, Rot=144, Cliff=3744 (T_eq=2160) |
| `chemistry.trotter.hubbard.hopping.HoppingTile` | `length=16` | 32 | T=1024, Rot=256, Cliff=6656 (T_eq=3840) |
| `chemistry.trotter.hubbard.hopping.HoppingTileHWP` | `length=8` | 16 | And=62, T=256, Rot=12, Cliff=2350, Meas=62 (T_eq=636) |
| `chemistry.trotter.hubbard.hopping.HoppingTileHWP` | `length=12` | 24 | And=140, T=576, Rot=14, Cliff=5292, Meas=140 (T_eq=1290) |
| `chemistry.trotter.hubbard.hopping.HoppingTileHWP` | `length=16` | 32 | And=254, T=1024, Rot=16, Cliff=9454, Meas=254 (T_eq=2216) |
| `chemistry.trotter.hubbard.interaction.Interaction` | `length=8` | 16 | Rot=64 (T_eq=704) |
| `chemistry.trotter.hubbard.interaction.Interaction` | `length=12` | 24 | Rot=144 (T_eq=1584) |
| `chemistry.trotter.hubbard.interaction.Interaction` | `length=16` | 32 | Rot=256 (T_eq=2816) |
| `chemistry.trotter.hubbard.interaction.InteractionHWP` | `length=8` | 16 | And=62, Rot=12, Cliff=686, Meas=62 (T_eq=380) |
| `chemistry.trotter.hubbard.interaction.InteractionHWP` | `length=12` | 24 | And=140, Rot=14, Cliff=1548, Meas=140 (T_eq=714) |
| `chemistry.trotter.hubbard.interaction.InteractionHWP` | `length=16` | 32 | And=254, Rot=16, Cliff=2798, Meas=254 (T_eq=1192) |
| `arithmetic._shims.CHalf` | `n=8` | 9 | 0 gates |
| `arithmetic._shims.CHalf` | `n=12` | 13 | 0 gates |
| `arithmetic._shims.CHalf` | `n=16` | 17 | 0 gates |
| `arithmetic._shims.CSub` | `n=8` | 17 | And=15, Cliff=78, Meas=15 (T_eq=60) |
| `arithmetic._shims.CSub` | `n=12` | 25 | And=23, Cliff=122, Meas=23 (T_eq=92) |
| `arithmetic._shims.CSub` | `n=16` | 33 | And=31, Cliff=166, Meas=31 (T_eq=124) |
| `arithmetic._shims.Lt` | `n=8` | 17 | Toff=8 (T_eq=32) |
| `arithmetic._shims.Lt` | `n=12` | 25 | Toff=12 (T_eq=48) |
| `arithmetic._shims.Lt` | `n=16` | 33 | Toff=16 (T_eq=64) |
| `arithmetic._shims.MultiCToffoli` | `n=8` | 9 | Toff=6 (T_eq=24) |
| `arithmetic._shims.MultiCToffoli` | `n=12` | 13 | Toff=10 (T_eq=40) |
| `arithmetic._shims.MultiCToffoli` | `n=16` | 17 | Toff=14 (T_eq=56) |
| `arithmetic.comparison.GreaterThanConstant` | `bitsize=8, val=5` | 9 | And=8, Cliff=32, Meas=8 (T_eq=32) |
| `arithmetic.comparison.GreaterThanConstant` | `bitsize=12, val=5` | 13 | And=12, Cliff=44, Meas=12 (T_eq=48) |
| `arithmetic.comparison.GreaterThanConstant` | `bitsize=16, val=5` | 17 | And=16, Cliff=56, Meas=16 (T_eq=64) |
| `arithmetic.conversions.contiguous_index.ToContiguousIndex` | `bitsize=8, s_bitsize=16` | 32 | Toff=71 (T_eq=284) |
| `arithmetic.conversions.contiguous_index.ToContiguousIndex` | `bitsize=12, s_bitsize=24` | 48 | Toff=155 (T_eq=620) |
| `arithmetic.conversions.contiguous_index.ToContiguousIndex` | `bitsize=16, s_bitsize=32` | 64 | Toff=271 (T_eq=1084) |
| `arithmetic.conversions.ones_complement_to_twos_complement.SignedIntegerToTwosComplement` | `bitsize=8` | 16 | Toff=6 (T_eq=24) |
| `arithmetic.conversions.ones_complement_to_twos_complement.SignedIntegerToTwosComplement` | `bitsize=12` | 24 | Toff=10 (T_eq=40) |
| `arithmetic.conversions.ones_complement_to_twos_complement.SignedIntegerToTwosComplement` | `bitsize=16` | 32 | Toff=14 (T_eq=56) |
| `arithmetic.lists.sort_in_place.SortInPlace` | `l=4, bitsize=8` | 40 | And=1440, Cliff=16512, Meas=1440 (T_eq=8832) |
| `arithmetic.lists.sort_in_place.SortInPlace` | `l=4, bitsize=12` | 56 | And=2208, Cliff=25152, Meas=2208 (T_eq=13440) |
| `arithmetic.lists.sort_in_place.SortInPlace` | `l=4, bitsize=16` | 72 | And=2976, Cliff=33792, Meas=2976 (T_eq=18048) |
| `arithmetic.lists.symmetric_difference.SymmetricDifference` | `n=4, bitsize=8` | 97 | And=466, Cliff=4921, Meas=466 (T_eq=2632) |
| `arithmetic.lists.symmetric_difference.SymmetricDifference` | `n=4, bitsize=12` | 145 | And=714, Cliff=7441, Meas=714 (T_eq=4008) |
| `arithmetic.lists.symmetric_difference.SymmetricDifference` | `n=4, bitsize=16` | 193 | And=962, Cliff=9961, Meas=962 (T_eq=5384) |
| `arithmetic.multiplication.MultiplyTwoReals` | `bitsize=8` | 24 | Toff=55 (T_eq=220) |
| `arithmetic.multiplication.MultiplyTwoReals` | `bitsize=12` | 36 | Toff=131 (T_eq=524) |
| `arithmetic.multiplication.MultiplyTwoReals` | `bitsize=16` | 48 | Toff=239 (T_eq=956) |
| `arithmetic.multiplication.PlusEqualProduct` | `bitsize=8 (result=16)` | 32 | T=512 (T_eq=512) |
| `arithmetic.multiplication.PlusEqualProduct` | `bitsize=12 (result=24)` | 48 | T=1152 (T_eq=1152) |
| `arithmetic.multiplication.PlusEqualProduct` | `bitsize=16 (result=32)` | 64 | T=2048 (T_eq=2048) |
| `arithmetic.multiplication.Product` | `bitsize=8` | 32 | Toff=120 (T_eq=480) |
| `arithmetic.multiplication.Product` | `bitsize=12` | 48 | Toff=276 (T_eq=1104) |
| `arithmetic.multiplication.Product` | `bitsize=16` | 64 | Toff=496 (T_eq=1984) |
| `arithmetic.multiplication.ScaleIntByReal` | `bitsize=8` | 24 | Toff=56 (T_eq=224) |
| `arithmetic.multiplication.ScaleIntByReal` | `bitsize=12` | 36 | Toff=132 (T_eq=528) |
| `arithmetic.multiplication.ScaleIntByReal` | `bitsize=16` | 48 | Toff=240 (T_eq=960) |
| `arithmetic.multiplication.SquareRealNumber` | `bitsize=8` | 24 | Toff=28 (T_eq=112) |
| `arithmetic.multiplication.SquareRealNumber` | `bitsize=12` | 36 | Toff=68 (T_eq=272) |
| `arithmetic.multiplication.SquareRealNumber` | `bitsize=16` | 48 | Toff=124 (T_eq=496) |
| `arithmetic.trigonometric.arctan.ArcTan` | `bitsize=8` | 17 | Toff=0, And=0, T=512*_c0, Rot=0, Cliff=0, Meas=0 (T_eq=512*_c0) |
| `arithmetic.trigonometric.arctan.ArcTan` | `bitsize=12` | 25 | Toff=0, And=0, T=1152*_c0, Rot=0, Cliff=0, Meas=0 (T_eq=1152*_c0) |
| `arithmetic.trigonometric.arctan.ArcTan` | `bitsize=16` | 33 | Toff=0, And=0, T=2048*_c0, Rot=0, Cliff=0, Meas=0 (T_eq=2048*_c0) |

## 6. Decomposable Bloqs Transitively Blocked by Uncompiled Stubs (20 Bloqs)

These Bloqs succeed at a single-step `decompose_bloq()` call (via `build_composite_bloq` or `decompose_from_registers`), but recursive decomposition (unwrapping `Adjoint` and `Controlled`) hits non-atomic uncompiled stubs (`DecomposeNotImplementedError`) and therefore cannot be lowered to an executable gate-level circuit in `qualtran 0.7.0`.

| Bloq | Top-Level Sub-Bloqs | Decomposition Mechanism | Reachable Uncompiled Stubs |
|---|---:|---|---|
| `chemistry.df.double_factorization.DoubleFactorizationBlockEncoding` | 7 | `build_composite_bloq` | `InnerPrepareDoubleFactorization`, `OuterPrepareDoubleFactorization`, `OutputIndexedData`, `ProgRotGateArray` |
| `chemistry.df.double_factorization.DoubleFactorizationOneBody` | 9 | `build_composite_bloq` | `InnerPrepareDoubleFactorization`, `ProgRotGateArray` |
| `chemistry.hubbard_model.qubitization.prepare_hubbard.PrepareHubbard` | 43 | `decompose_from_registers` | `mod_arithmetic.mod_addition.ModAddK` |
| `chemistry.pbc.first_quantization.prepare_nu.PrepareNuState` | 6 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareMuUnaryEncodedOneHot`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu` |
| `chemistry.pbc.first_quantization.prepare_t.PrepareTFirstQuantization` | 3 | `build_composite_bloq` | `PreparePowerTwoState` |
| `chemistry.pbc.first_quantization.prepare_uv.PrepareUVFirstQuantization` | 2 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareMuUnaryEncodedOneHot`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu`, `PrepareZetaState` |
| `chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareNuStateWithProj` | 6 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu`, `PrepareMuUnaryEncodedOneHotWithProj` |
| `chemistry.pbc.first_quantization.projectile.prepare_uv.PrepareUVFirstQuantizationWithProj` | 2 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu`, `PrepareZetaState`, `PrepareMuUnaryEncodedOneHotWithProj` |
| `chemistry.pbc.first_quantization.projectile.select_and_prepare.PrepareFirstQuantizationWithProj` | 4 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu`, `PrepareZetaState`, `PrepareMuUnaryEncodedOneHotWithProj`, `PrepareTFirstQuantizationWithProj`, `PrepareTUVSuperpositions`, `UniformSuperpostionIJFirstQuantization` |
| `chemistry.pbc.first_quantization.projectile.select_and_prepare.SelectFirstQuantizationWithProj` | 26 | `build_composite_bloq` | `SelectTFirstQuantizationWithProj`, `SelectUVFirstQuantizationWithProj` |
| `chemistry.pbc.first_quantization.select_and_prepare.PrepareFirstQuantization` | 4 | `build_composite_bloq` | `FlagZeroAsFailure`, `PrepareMuUnaryEncodedOneHot`, `PrepareNuSuperPositionState`, `TestNuInequality`, `TestNuLessThanMu`, `PreparePowerTwoState`, `PrepareZetaState`, `PrepareTUVSuperpositions`, `UniformSuperpostionIJFirstQuantization` |
| `chemistry.pbc.first_quantization.select_and_prepare.SelectFirstQuantization` | 20 | `build_composite_bloq` | `SelectTFirstQuantization`, `SelectUVFirstQuantization` |
| `chemistry.sf.single_factorization.SingleFactorizationBlockEncoding` | 5 | `build_composite_bloq` | `InnerPrepareSingleFactorization`, `OuterPrepareSingleFactorization`, `SelectSingleFactorization` |
| `chemistry.sf.single_factorization.SingleFactorizationOneBody` | 9 | `build_composite_bloq` | `InnerPrepareSingleFactorization`, `SelectSingleFactorization` |
| `chemistry.thc.prepare.PrepareTHC` | 17 | `build_composite_bloq` | `GreaterThanConstant`, `ToContiguousIndex` |
| `chemistry.thc.prepare.UniformSuperpositionTHC` | 35 | `build_composite_bloq` | `GreaterThanConstant` |
| `chemistry.thc.select_bloq.SelectTHC` | 15 | `build_composite_bloq` | `THCRotations` |
| `chemistry.trotter.grid_ham.kinetic.KineticEnergy` | 36 | `build_composite_bloq` | `SumOfSquares`, `QuantumVariableRotation` |
| `chemistry.trotter.grid_ham.potential.PairPotential` | 26 | `build_composite_bloq` | `SumOfSquares`, `NewtonRaphsonApproxInverseSquareRoot`, `PolynmomialEvaluationInverseSquareRoot`, `QuantumVariableRotation` |
| `chemistry.trotter.grid_ham.potential.PotentialEnergy` | 66 | `build_composite_bloq` | `SumOfSquares`, `NewtonRaphsonApproxInverseSquareRoot`, `PolynmomialEvaluationInverseSquareRoot`, `QuantumVariableRotation` |

## 7. Methodological Audit Notes: Cirq-Decomposable Bloqs (9) & Abstract Base Exclusion (1)

1. **Cirq / Custom `decompose_bloq` Non-Stubs (9 Bloqs):** A naive static AST check for `build_composite_bloq` override alone would misclassify these 9 Bloqs as direct stubs. Live execution proves they decompose cleanly at top level via `GateWithRegisters.decompose_from_registers` or a custom `decompose_bloq` override (note: `PrepareHubbard` decomposes at top level yet is transitively blocked by cross-package `mod_arithmetic.mod_addition.ModAddK`, accounted for in Section 6).

| Bloq | `GateWithRegisters` | Override Mechanism | `decompose_bloq()` Sub-Bloqs | Transitive Status | `on_classical_vals` |
|---|---|---|---:|---|---|
| `chemistry.hubbard_model.qubitization.prepare_hubbard.PrepareHubbard` | True | `decompose_from_registers` | 43 | `BLOCKED (ModAddK)` | `NotImplementedError` |
| `chemistry.hubbard_model.qubitization.select_hubbard.SelectHubbard` | True | `decompose_from_registers`, `decompose_bloq` | 11 | `FULLY_FLATTENABLE` | `NotImplementedError` |
| `arithmetic.addition.Add` | False | `decompose_from_registers`, `decompose_bloq` | 25 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.addition.OutOfPlaceAdder` | True | `decompose_from_registers` | 30 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.comparison.BiQubitsMixer` | True | `decompose_from_registers` | 18 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.comparison.LessThanConstant` | True | `decompose_from_registers` | 44 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.comparison.LessThanEqual` | True | `decompose_from_registers` | 43 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.comparison.SingleQubitCompare` | True | `decompose_from_registers` | 7 | `FULLY_FLATTENABLE` | `WORKS` |
| `arithmetic.hamming_weight.HammingWeightCompute` | True | `decompose_from_registers` | 51 | `FULLY_FLATTENABLE` | `WORKS` |

2. **Excluded Effectively-Abstract Base Classes (1):** `qualtran.bloqs.arithmetic.comparison._HalfComparisonBase` (`inspect.isabstract=False` — hides `@abc.abstractmethod` inside `attrs`-slotted `@cached_property`).

## 8. Empirical Upstream `qualtran 0.7.0` Stub Pathologies Caught Live

Running concrete width sweeps and live classical probes over uncompiled stubs exposed three concrete defects in `qualtran 0.7.0` that are impossible when Bloqs are backed by compiled, formally verified gate-level circuits:

1. **Non-monotonic / Negative Toffoli Formula (`ScaleIntByReal` & `NewtonRaphsonApproxInverseSquareRoot`):** `ScaleIntByReal.build_call_graph` uses `r_bitsize * (2 * i_bitsize - 1) - i_bitsize**2` without guarding `r_bitsize >= i_bitsize`. Consequently, `NewtonRaphsonApproxInverseSquareRoot(x_sq_bitsize, poly_bitsize=12, target_bitsize=24)` reports **fewer** Toffolis at `n_p=10` (`x_sq=22`: `1202` Toffolis) than at `n_p=4` (`x_sq=10`: `1298` Toffolis), and `ScaleIntByReal(r_bitsize=12, i_bitsize=24)` returns **`-12` Toffolis (`total_t_count=-48`)**.
2. **Broken Classical Simulator Signature (`ToContiguousIndex`):** `ToContiguousIndex(bitsize=8, s_bitsize=16)` declares output register `s` as `Side.THRU` in `signature`, but defines `on_classical_vals(self, mu, nu)` without `s`, causing `call_classically(mu=1, nu=1, s=0)` to crash with `TypeError: ToContiguousIndex.on_classical_vals() got an unexpected keyword argument 's'`.
3. **Unresolved Symbolic Big-O Cost (`ArcTan`):** `ArcTan(selection_bitsize=8, target_bitsize=8)` returns symbolic `T = 512*_c0` (`total_t_count = 512*_c0`) via an unbound `ssa.new_symbol('c')` placeholder even at concrete integer widths.

