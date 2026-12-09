"""Standalone pytest suite for `qualtran_pr_pack/` (PR Candidate 1 + PR Candidate 2).

Tests:
  1. Live `qualtran==0.7.0` upstream bug reproductions (`ScaleIntByReal` negative
     Toffolis, non-monotonic `NewtonRaphsonApproxInverseSquareRoot`, and
     `ToContiguousIndex.on_classical_vals` `TypeError`) + proposed fixed subclasses
     + `git apply --check` dry-run verification of both unified `.diff` patches on
     temporary copies in `%LOCALAPPDATA%\\Temp` (never mutating `.venv`).
  2. All 20 flagship native `qualtran==0.7.0` certified `Bloq` instances spanning
     all 8 classes (`FlagZeroAsFailure`, `TestNuLessThanMu`, `SumOfSquares3D`,
     `TestNuInequalityFused`, `InvertRealFixed`, `InvSqrtCoulombFixed`,
     `ArcSinPolyFixed`, `ZdLgtPlaquetteMod`):
     - Native `QBit`/`QUInt` `Signature` (zero runtime shim)
     - Exact 1:1 `QECGatesCost()` & `call_graph()` parity with `benchmark_summary.json`
     - On-disk provenance artifact & SHA-256 / BLAKE3 receipt metadata checks
     - Bit-exact agreement between `bloq.call_classically(...)`,
       `bloq.decompose_bloq().call_classically(...)`, XOR involution roundtrip,
       and independent mathematical ground-truth formulas.
"""

from __future__ import annotations

import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pytest
import qualtran
import sympy
from qualtran import QBit, QUInt
from qualtran.bloqs.arithmetic.conversions.contiguous_index import ToContiguousIndex
from qualtran.bloqs.arithmetic.multiplication import ScaleIntByReal
from qualtran.bloqs.bookkeeping import Allocate, Free
from qualtran.bloqs.chemistry.trotter.grid_ham.inverse_sqrt import (
    NewtonRaphsonApproxInverseSquareRoot,
)
from qualtran.resource_counting import QECGatesCost, get_cost_value

WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
PR_PACK_ROOT = WORKSPACE_ROOT / "qualtran_pr_pack"
if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))

from qualtran_pr_pack.bug_fixes.repro_bugs import (
    FixedNewtonRaphsonApproxInverseSquareRoot,
    FixedScaleIntByReal,
    FixedToContiguousIndex,
    run_reproduction,
)
from qualtran_pr_pack.certified_bloqs import (
    CertifiedArcSinPolyFixed,
    CertifiedFlagZeroAsFailure,
    CertifiedInvSqrtCoulombFixed,
    CertifiedInvertRealFixed,
    CertifiedSumOfSquares3D,
    CertifiedTestNuInequalityFused,
    CertifiedTestNuLessThanMu,
    CertifiedZdLgtPlaquetteMod,
    default_flagship_instances,
)

BENCHMARK_SUMMARY = json.loads(
    (WORKSPACE_ROOT / "track_a_qualtran_chem" / "harness" / "benchmark_summary.json").read_text(
        encoding="utf-8"
    )
)
BENCHMARK_BY_NAME = {o["name"]: o for o in BENCHMARK_SUMMARY["oracles"]}

FLAGSHIP_INSTANCES = default_flagship_instances()
FLAGSHIP_IDS = [f"{b.__class__.__name__}[{b.provenance.oracle_id}]" for b in FLAGSHIP_INSTANCES]


# ===========================================================================
# PR Candidate 1: Upstream Bug Reproductions, Proposed Fixes & Clean Diffs
# ===========================================================================

def test_bug1_upstream_scale_int_by_real_negative_and_nonmonotonic() -> None:
    # Exact reproduction on unmodified installed qualtran==0.7.0
    assert int(get_cost_value(ScaleIntByReal(12, 24), QECGatesCost()).toffoli) == -12

    nr_10 = int(get_cost_value(NewtonRaphsonApproxInverseSquareRoot(10, 12, 24), QECGatesCost()).toffoli)
    nr_14 = int(get_cost_value(NewtonRaphsonApproxInverseSquareRoot(14, 12, 24), QECGatesCost()).toffoli)
    nr_18 = int(get_cost_value(NewtonRaphsonApproxInverseSquareRoot(18, 12, 24), QECGatesCost()).toffoli)
    nr_22 = int(get_cost_value(NewtonRaphsonApproxInverseSquareRoot(22, 12, 24), QECGatesCost()).toffoli)
    nr_24 = int(get_cost_value(NewtonRaphsonApproxInverseSquareRoot(24, 12, 24), QECGatesCost()).toffoli)
    assert (nr_10, nr_14, nr_18, nr_22, nr_24) == (1298, 1298, 1266, 1202, 1158)
    assert nr_22 < nr_10  # Non-monotonic bug confirmed


def test_bug1_proposed_fix_rejects_underwidth_and_restores_monotonicity() -> None:
    for i in (13, 14, 18, 22, 24):
        with pytest.raises(ValueError, match="r_bitsize >= i_bitsize"):
            FixedScaleIntByReal(12, i)

    # Identical to upstream whenever r_bitsize >= i_bitsize (zero regression)
    for r, i in ((12, 4), (12, 10), (12, 12), (15, 5), (15, 8)):
        assert get_cost_value(FixedScaleIntByReal(r, i), QECGatesCost()) == get_cost_value(
            ScaleIntByReal(r, i), QECGatesCost()
        )

    # Fixed NewtonRaphson is strictly positive and strictly monotonic in x_sq_bitsize
    fixed_toffs = [
        int(get_cost_value(FixedNewtonRaphsonApproxInverseSquareRoot(x_sq, 12, 24), QECGatesCost()).toffoli)
        for x_sq in (10, 12, 14, 18, 22, 24)
    ]
    assert fixed_toffs == [1298, 1302, 1352, 1476, 1632, 1722]
    assert all(a < b for a, b in zip(fixed_toffs, fixed_toffs[1:]))

    # Zero regression on upstream test_newton_raphson_inverse_sqrt_bloq_counts(5, 15, 22)
    assert get_cost_value(
        FixedNewtonRaphsonApproxInverseSquareRoot(5, 15, 22), QECGatesCost()
    ) == get_cost_value(NewtonRaphsonApproxInverseSquareRoot(5, 15, 22), QECGatesCost())

    # Symbolic regression check: smax preserves sympy.Symbol costing cleanly
    x_s, p_s, t_s = sympy.symbols("x_sq poly target", positive=True, integer=True)
    sym_gc = get_cost_value(FixedNewtonRaphsonApproxInverseSquareRoot(x_s, p_s, t_s), QECGatesCost())
    assert int(sym_gc.toffoli.subs({x_s: 22, p_s: 12, t_s: 24})) == 1632
    assert int(sym_gc.toffoli.subs({x_s: 5, p_s: 15, t_s: 22})) == int(
        get_cost_value(NewtonRaphsonApproxInverseSquareRoot(5, 15, 22), QECGatesCost()).toffoli
    )


def test_bug2_upstream_to_contiguous_index_crashes_and_fix_works() -> None:
    raw = ToContiguousIndex(bitsize=4, s_bitsize=8)
    with pytest.raises(TypeError, match="unexpected keyword argument 's'"):
        raw.call_classically(mu=1, nu=2, s=0)

    fixed = FixedToContiguousIndex(bitsize=4, s_bitsize=8)
    assert get_cost_value(fixed, QECGatesCost()) == get_cost_value(raw, QECGatesCost())

    # Exhaustive check + XOR involution roundtrip over mu, nu in [0..7] and nonzero s
    for nu in range(8):
        for mu in range(nu + 1):
            expected_idx = nu * (nu + 1) // 2 + mu
            for s_init in (0, 0x5A, 0xFF):
                m1, n1, s1 = fixed.call_classically(mu=mu, nu=nu, s=s_init)
                assert (int(m1), int(n1), int(s1)) == (mu, nu, s_init ^ expected_idx)
                m2, n2, s2 = fixed.call_classically(mu=int(m1), nu=int(n1), s=int(s1))
                assert (int(m2), int(n2), int(s2)) == (mu, nu, s_init)

    # NDArray ClassicalValT compatibility check
    mu_arr = np.array([0, 1, 2, 3], dtype=np.int64)
    nu_arr = np.array([0, 2, 3, 5], dtype=np.int64)
    s_arr = np.array([0, 0x10, 0x20, 0x30], dtype=np.int64)
    res_arr = fixed.on_classical_vals(mu=mu_arr, nu=nu_arr, s=s_arr)
    exp_arr = s_arr ^ (nu_arr * (nu_arr + 1) // 2 + mu_arr)
    assert isinstance(res_arr["s"], np.ndarray)
    assert np.array_equal(res_arr["s"], exp_arr)


def test_repro_script_and_unified_diffs_apply_cleanly_to_qualtran_070() -> None:
    rep = run_reproduction()
    assert rep["bug_1_scale_int_by_real"][-1]["upstream_scale_toffoli"] == -12
    assert rep["bug_2_to_contiguous_index"]["fixed_forward_mu1_nu2_s0"]["s"] == 4
    assert rep["bug_2_to_contiguous_index"]["fixed_involution_roundtrip"]["s"] == 0

    qroot = pathlib.Path(qualtran.__file__).parent
    base_tmp = pathlib.Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "Temp"
    base_tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qualtran_diff_check_", dir=base_tmp) as tmp_str:
        tmp = pathlib.Path(tmp_str)
        for rel in (
            "bloqs/arithmetic/multiplication.py",
            "bloqs/chemistry/trotter/grid_ham/inverse_sqrt.py",
            "bloqs/arithmetic/conversions/contiguous_index.py",
        ):
            dst = tmp / "qualtran" / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(qroot / rel, dst)

        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
        for diff_name in ("patch_scale_int_by_real.diff", "patch_to_contiguous_index.diff"):
            diff_path = PR_PACK_ROOT / "bug_fixes" / diff_name
            r = subprocess.run(
                ["git", "apply", "--check", str(diff_path)],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
            )
            assert r.returncode == 0, f"{diff_name} failed git apply --check: {r.stderr}"


# ===========================================================================
# PR Candidate 2: Native `qualtran==0.7.0` Certified Bloq Wrappers
# ===========================================================================

@pytest.mark.parametrize("bloq", FLAGSHIP_INSTANCES, ids=FLAGSHIP_IDS)
def test_certified_bloq_native_signature_costs_call_graph_and_provenance(bloq) -> None:
    prov = bloq.provenance
    bm_entry = BENCHMARK_BY_NAME[prov.oracle_id]
    aq = bm_entry["axiom_qualtran_live"]

    # 1. Native Qualtran 0.7.0 Signature (strictly QBit or QUInt, zero runtime shim!)
    for reg in bloq.signature:
        assert isinstance(reg.dtype, (QBit, QUInt))

    # 2. Exact QECGatesCost() parity with benchmark_summary.json
    gc = get_cost_value(bloq, QECGatesCost())
    assert int(gc.toffoli) == aq["toffoli"]
    assert int(gc.clifford) == aq["clifford"]
    assert int(gc.total_t_count()) == aq["total_t_count"] == 4 * aq["toffoli"]
    assert int(gc.rotation) == 0
    assert int(gc.measurement) == 0
    assert int(gc.and_bloq) == 0

    # 3. Live call_graph() & Allocate == Free == ancilla_qubits
    _, sigma = bloq.call_graph()
    alloc_cnt = sum(v for k, v in sigma.items() if isinstance(k, Allocate))
    free_cnt = sum(v for k, v in sigma.items() if isinstance(k, Free))
    assert alloc_cnt == free_cnt == aq["ancilla_qubits"]

    # 4. Verbatim provenance files exist on disk & hashes match benchmark_summary.json
    for rel in (prov.spec_path, prov.qualtran_path, prov.qasm3_path, prov.receipt_path):
        assert (WORKSPACE_ROOT / rel).exists(), f"Missing provenance file: {rel}"
    assert prov.qualtran_py_sha256 == bm_entry["qualtran_py_sha256"]
    assert prov.binwire_blake3 is not None and len(prov.binwire_blake3) == 64
    assert prov.receipt_blake3 is not None and len(prov.receipt_blake3) == 64
    assert prov.rup_steps > 0 and prov.rat_steps == 0


def _assert_classical_and_decomposed_match(bloq, vectors: list[dict[str, int]], expected_fn) -> None:
    """Verify on_classical_vals == decomposed CompositeBloq == independent math + XOR involution."""
    cbloq = bloq.decompose_bloq()
    for vec in vectors:
        exp_val = int(expected_fn(vec))
        # Direct Bloq.call_classically (fast on_classical_vals)
        fast_out = bloq.call_classically(**vec)
        # Full decomposed CompositeBloq.call_classically (live gate-by-gate Qualtran sim)
        decomp_out = cbloq.call_classically(**vec)
        assert tuple(int(x) for x in fast_out) == tuple(int(x) for x in decomp_out)
        assert int(fast_out[-1]) == (int(vec["out"]) ^ exp_val)

        # Involution roundtrip U(U(x, y)) == (x, y)
        roundtrip_in = dict(vec)
        roundtrip_in["out"] = int(fast_out[-1])
        rt_out = bloq.call_classically(**roundtrip_in)
        assert int(rt_out[-1]) == int(vec["out"])


def test_certified_flag_zero_as_failure_semantics() -> None:
    for n_p in (4, 8):
        bloq = CertifiedFlagZeroAsFailure(n_p=n_p, variant="fused")
        sign_bit = 1 << n_p
        mag_mask = (1 << n_p) - 1
        vectors = [
            {"nu_x": 0, "nu_y": 0, "nu_z": 0, "out": 0},          # (+0, +0, +0) -> fail (1)
            {"nu_x": sign_bit, "nu_y": 3, "nu_z": 2, "out": 0},   # (-0, 3, 2) -> fail (1)
            {"nu_x": 1, "nu_y": sign_bit, "nu_z": 1, "out": 1},   # (1, -0, 1) with out=1 -> 0
            {"nu_x": 1, "nu_y": 2, "nu_z": 3, "out": 0},          # non-zero -> ok (0)
            {"nu_x": mag_mask, "nu_y": mag_mask, "nu_z": mag_mask, "out": 1},
        ]

        def exp(v, sb=sign_bit, mm=mag_mask):
            nx, ny, nz = v["nu_x"], v["nu_y"], v["nu_z"]
            return int(
                (nx == sb)
                or (ny == sb)
                or (nz == sb)
                or (((nx & mm) == 0) and ((ny & mm) == 0) and ((nz & mm) == 0))
            )

        _assert_classical_and_decomposed_match(bloq, vectors, exp)


def test_certified_test_nu_less_than_mu_semantics() -> None:
    for n_p in (4, 8):
        bloq = CertifiedTestNuLessThanMu(n_p=n_p, variant="box")
        mag_mask = (1 << n_p) - 1
        vectors = [
            {"mu_oh": 1, "nu_x": 0, "nu_y": 0, "nu_z": 0, "out": 0},
            {"mu_oh": 1, "nu_x": 1, "nu_y": 0, "nu_z": 0, "out": 0},
            {"mu_oh": 4, "nu_x": 3, "nu_y": 2, "nu_z": 1, "out": 0},
            {"mu_oh": 4, "nu_x": 4, "nu_y": 2, "nu_z": 1, "out": 1},
            {"mu_oh": 8, "nu_x": 7, "nu_y": 7, "nu_z": 7, "out": 1},
        ]

        def exp(v, mm=mag_mask):
            mu = v["mu_oh"]
            return int(
                ((v["nu_x"] & mm) < mu) and ((v["nu_y"] & mm) < mu) and ((v["nu_z"] & mm) < mu)
            )

        _assert_classical_and_decomposed_match(bloq, vectors, exp)


def test_certified_sum_of_squares_3d_semantics() -> None:
    for n_p in (4, 6):
        bloq = CertifiedSumOfSquares3D(n_p=n_p, variant="fused")
        mx = (1 << n_p) - 1
        vectors = [
            {"nu_x": 0, "nu_y": 0, "nu_z": 0, "out": 0},
            {"nu_x": 3, "nu_y": 4, "nu_z": 5, "out": 0},
            {"nu_x": mx, "nu_y": mx, "nu_z": mx, "out": 0},
            {"nu_x": 1, "nu_y": mx, "nu_z": 2, "out": 0x123},
        ]
        _assert_classical_and_decomposed_match(
            bloq, vectors, lambda v: v["nu_x"] ** 2 + v["nu_y"] ** 2 + v["nu_z"] ** 2
        )


def test_certified_test_nu_inequality_fused_semantics() -> None:
    for n_p, n_m in ((3, 6), (6, 12)):
        bloq = CertifiedTestNuInequalityFused(n_p=n_p, n_m=n_m, variant="fused")
        vectors = [
            {"mu_oh": 4, "nu_x": 1, "nu_y": 1, "nu_z": 1, "m": 10, "flag_mu": 1, "flag_zero": 1, "flag_lt": 1, "out": 0},
            {"mu_oh": 2, "nu_x": 3, "nu_y": 3, "nu_z": 3, "m": (1 << n_m) - 1, "flag_mu": 1, "flag_zero": 1, "flag_lt": 1, "out": 0},
            {"mu_oh": 4, "nu_x": 1, "nu_y": 1, "nu_z": 1, "m": 10, "flag_mu": 1, "flag_zero": 0, "flag_lt": 1, "out": 1},
        ]

        def exp(v, nm=n_m):
            sos = v["nu_x"] ** 2 + v["nu_y"] ** 2 + v["nu_z"] ** 2
            lhs = v["m"] * sos
            rhs = (v["mu_oh"] ** 2) << nm
            return int(bool(v["flag_mu"]) and bool(v["flag_zero"]) and bool(v["flag_lt"]) and (lhs < rhs))

        _assert_classical_and_decomposed_match(bloq, vectors, exp)


def test_certified_fixed_point_real_oracles_semantics_and_accuracy() -> None:
    # 1. InvertRealFixed (b=8, b=12): exact x=0 sentinel + < 1 ULP accuracy
    for b, sentinel, frac_bits in ((8, 1023, 8), (12, 16383, 12)):
        bloq = CertifiedInvertRealFixed(bitsize=b)
        cbloq = bloq.decompose_bloq()
        # Exact x=0 sentinel verified on both fast & decomposed
        assert tuple(int(v) for v in bloq.call_classically(x=0, out=0)) == (0, sentinel)
        assert tuple(int(v) for v in cbloq.call_classically(x=0, out=0)) == (0, sentinel)
        for x in (1, 2, 7, (1 << b) - 1):
            r_fast = tuple(int(v) for v in bloq.call_classically(x=x, out=0))
            r_dec = tuple(int(v) for v in cbloq.call_classically(x=x, out=0))
            assert r_fast == r_dec
            y_val = r_fast[1]
            exact = (1 << frac_bits) / x
            assert abs(y_val - exact) <= 1.0 + 1e-9

    # 2. InvSqrtCoulombFixed (b=8, 12, 16): exact x=0 sentinel + < 1 ULP accuracy
    for b, sentinel, frac_bits in ((8, 4095, 10), (12, 16383, 12), (16, 16383, 12)):
        bloq = CertifiedInvSqrtCoulombFixed(bitsize=b)
        cbloq = bloq.decompose_bloq()
        assert tuple(int(v) for v in bloq.call_classically(x=0, out=0)) == (0, sentinel)
        assert tuple(int(v) for v in cbloq.call_classically(x=0, out=0)) == (0, sentinel)
        for x in (1, 4, 17, (1 << b) - 1):
            r_fast = tuple(int(v) for v in bloq.call_classically(x=x, out=0))
            r_dec = tuple(int(v) for v in cbloq.call_classically(x=x, out=0))
            assert r_fast == r_dec
            y_val = r_fast[1]
            exact = (1 << frac_bits) / math.sqrt(x)
            assert abs(y_val - exact) <= 1.0 + 1e-9

    # 3. ArcSinPolyFixed (b=8, b=12): exact x=0->0 + IEEE float64 error envelope
    for b, max_ulp in ((8, 1.15), (12, 2.65)):
        bloq = CertifiedArcSinPolyFixed(bitsize=b)
        cbloq = bloq.decompose_bloq()
        assert tuple(int(v) for v in bloq.call_classically(x=0, out=0)) == (0, 0)
        assert tuple(int(v) for v in cbloq.call_classically(x=0, out=0)) == (0, 0)
        scale = 1 << b
        for x in (1, scale // 4, scale // 2, scale - 1):
            r_fast = tuple(int(v) for v in bloq.call_classically(x=x, out=0))
            r_dec = tuple(int(v) for v in cbloq.call_classically(x=x, out=0))
            assert r_fast == r_dec
            exact = scale * math.asin(x / scale)
            assert abs(r_fast[1] - exact) <= max_ulp


def test_certified_zd_lgt_plaquette_and_gauss_law_semantics() -> None:
    for d in (3, 5, 7, 16):
        plaq = CertifiedZdLgtPlaquetteMod(d=d, mode="plaquette")
        gauss = CertifiedZdLgtPlaquetteMod(d=d, mode="gauss_law")
        tuples = [(0, 0, 0, 0), (1, 2 % d, 0, d - 1), (d - 1, d - 1, d - 1, d - 1), (0, 0, d - 1, d - 1)]
        p_vecs = [{"links": plaq.pack_links(*t), "out": 0} for t in tuples]
        g_vecs = [{"links": gauss.pack_links(*t), "out": 0} for t in tuples]

        def exp_plaq(v, dd=d, p=plaq):
            stride = {3: 2, 5: 3, 7: 3, 16: 4}[dd]
            msk = (1 << stride) - 1
            lk = v["links"]
            u1, u2, u3, u4 = (lk >> (0 * stride)) & msk, (lk >> (1 * stride)) & msk, (lk >> (2 * stride)) & msk, (lk >> (3 * stride)) & msk
            return (u1 + u2 - u3 - u4) % dd

        _assert_classical_and_decomposed_match(plaq, p_vecs, exp_plaq)
        _assert_classical_and_decomposed_match(gauss, g_vecs, lambda v, dd=d: int(exp_plaq(v, dd) == 0))


def test_pr_descriptions_document_exists_and_has_honest_framing() -> None:
    md_path = PR_PACK_ROOT / "PR_DESCRIPTIONS.md"
    assert md_path.exists()
    txt = md_path.read_text(encoding="utf-8")
    assert "ScaleIntByReal" in txt and "-12" in txt
    assert "ToContiguousIndex" in txt
    assert "strict unitary Bennett" in txt
    assert "axiom verify-lrat" in txt
    assert "theoretical" in txt.lower()
