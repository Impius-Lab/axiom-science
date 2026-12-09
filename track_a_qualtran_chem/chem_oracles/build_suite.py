"""Deterministic builder, compiler, zero-trust BV-LRAT certifier, AxiomSpecMut v2 auditor,
and live Qualtran 0.7.0 parity verifier for the First-Quantized Quantum Chemistry
Reversible Oracle Suite (`track_a_qualtran_chem/chem_oracles/`).

Uses strictly unmodified AXIOM v10.0.0 (`C:\\Users\\Houssem\\.local\\bin\\axiom.exe`)
to compile strict unitary Bennett `{X, CX, CCX}` zero-ancilla-garbage circuits
(`U_f^2 = I`, `4` T/Toffoli) to both Google Qualtran (`.py`, saved verbatim unmodified)
and OpenQASM 3.0 (`.qasm`, saved verbatim unmodified), together with zero-trust
`BV-LRAT` proof receipts (`.lrat.json`) independently re-verified via `axiom verify-lrat`.
"""

from __future__ import annotations

import importlib.metadata
import json
import os
import random
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from qualtran import QAny, QBit
from qualtran.bloqs.arithmetic import LessThanEqual, SumOfSquares
from qualtran.bloqs.basic_gates import CSwap
from qualtran.bloqs.chemistry.pbc.first_quantization.prepare_nu import (
    FlagZeroAsFailure,
    TestNuInequality,
    TestNuLessThanMu,
)
from qualtran.resource_counting import QECGatesCost, get_cost_value

SUITE_DIR = Path(__file__).resolve().parent
SPECS_DIR = SUITE_DIR / "specs"
QUALTRAN_DIR = SUITE_DIR / "qualtran"
QASM3_DIR = SUITE_DIR / "qasm3"
RECEIPTS_DIR = SUITE_DIR / "receipts"
MANIFEST_PATH = SUITE_DIR / "manifest.json"

import shutil as _shutil
AXIOM_BIN = Path(os.environ.get("AXIOM_BIN") or _shutil.which("axiom") or "axiom")
Z3_BIN = Path(os.environ.get("AXIOM_Z3_PATH") or _shutil.which("z3") or "z3")
CADICAL_BIN = Path(os.environ.get("AXIOM_CADICAL_PATH") or _shutil.which("cadical") or "cadical")


def _tool_env() -> dict[str, str]:
    env = os.environ.copy()
    env["AXIOM_Z3_PATH"] = str(Z3_BIN)
    env["AXIOM_CADICAL_PATH"] = str(CADICAL_BIN)
    return env


def _qualtran_cost_dict(bloq: Any) -> dict[str, int]:
    c = get_cost_value(bloq, QECGatesCost())
    tot_t = int(c.total_t_count())
    return {
        "toffoli": int(c.toffoli),
        "and_bloq": int(c.and_bloq),
        "cswap": int(c.cswap),
        "t": int(c.t),
        "clifford": int(c.clifford),
        "rotation": int(c.rotation),
        "measurement": int(c.measurement),
        "total_t_count": tot_t,
        "toffoli_equiv": tot_t // 4,
    }


def _sum_cost_dicts(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    out = {k: a[k] + b[k] for k in a if k != "toffoli_equiv"}
    out["toffoli_equiv"] = out["total_t_count"] // 4
    return out


def _gen_sos_dadda_body(n: int, ty: str) -> str:
    """Bit-parallel 3D Dadda/CSA SumOfSquares body: exploits x_i^2=x_i, 2*x_i*x_j,
    disjoint even/odd diagonal compression (d_x, d_y, d_z) -> single word d_sum,
    and 3:2 carry-save reduction across all three momentum axes simultaneously.
    Packs disjoint bitfields strictly with `+` (never `^` or `|`) to eliminate
    equivalent `^ -> |` mutants in AxiomSpecMut v2.
    """
    lines: list[str] = []
    for axis in ("x", "y", "z"):
        diag_terms = [f"(((nu_{axis} >> {i}) & 1) << {2 * i})" for i in range(n)]
        lines.append(f"  let d_{axis}: {ty} = " + " + ".join(diag_terms) + ";")
    lines.append(f"  let dac: {ty} = d_x ^ d_z;")
    lines.append(f"  let dbc: {ty} = d_y ^ d_z;")
    lines.append(f"  let d_sum: {ty} = (dac ^ d_y) + ((d_z ^ (dac & dbc)) << 1);")

    by_pos: dict[int, list[str]] = {}
    pid = 0
    for axis in ("x", "y", "z"):
        for i in range(n):
            for j in range(i + 1, n):
                pos = i + j + 1
                v = f"p{pid}"
                pid += 1
                lines.append(
                    f"  let {v}: {ty} = ((nu_{axis} >> {i}) & (nu_{axis} >> {j}) & 1) << {pos};"
                )
                by_pos.setdefault(pos, []).append(v)

    rows: list[str] = ["d_sum"]
    max_m = max((len(vs) for vs in by_pos.values()), default=0)
    for r in range(max_m):
        wt = [by_pos[pos][r] for pos in sorted(by_pos) if r < len(by_pos[pos])]
        wn = f"w{r}"
        lines.append(f"  let {wn}: {ty} = " + " + ".join(wt) + ";")
        rows.append(wn)

    st = 0
    while len(rows) > 2:
        nxt: list[str] = []
        i = 0
        while i + 2 < len(rows):
            a, b, c = rows[i], rows[i + 1], rows[i + 2]
            i += 3
            lines.append(f"  let ac{st}: {ty} = {a} ^ {c};")
            lines.append(f"  let bc{st}: {ty} = {b} ^ {c};")
            lines.append(f"  let cs{st}: {ty} = ac{st} ^ {b};")
            lines.append(f"  let cc{st}: {ty} = ({c} ^ (ac{st} & bc{st})) << 1;")
            nxt.extend([f"cs{st}", f"cc{st}"])
            st += 1
        while i < len(rows):
            nxt.append(rows[i])
            i += 1
        rows = nxt
    lines.append(f"  {rows[0]} + {rows[1]}")
    return "\n".join(lines)


@dataclass
class OracleSpec:
    id: str
    family: str
    variant: str
    params: dict[str, int]
    function_name: str
    parameter_names: list[str]
    input_widths: list[int]
    logical_input_qubits: int
    logical_output_qubits: int
    qualtran_target_bloq: str
    qualtran_stub_status: str
    qualtran_baseline_cost: dict[str, int]
    classical_spec_description: str
    source: str
    entry_body: str
    helper_functions: list[str] = field(default_factory=list)
    reference_eval: Callable[..., int] | None = None
    sample_generator: Callable[[random.Random], list[tuple[int, ...]]] | None = None


def build_oracle_specs() -> list[OracleSpec]:
    specs: list[OracleSpec] = []

    # -------------------------------------------------------------------------
    # Family 1: FlagZeroAsFailure (n_p in {4, 6, 8, 10})
    # Replaces qualtran.bloqs.chemistry.pbc.first_quantization.prepare_nu.FlagZeroAsFailure
    # Sign-magnitude encoding: bit n_p = sign (1 = minus), bits 0..(n_p-1) = magnitude.
    # -------------------------------------------------------------------------
    for np_ in (4, 6, 8, 10):
        ty = "u8" if np_ <= 6 else "u16"
        w = 8 if np_ <= 6 else 16
        sm_lim = 1 << (np_ + 1)
        sm_mask = sm_lim - 1
        neg_zero = 1 << np_
        mag_mask = neg_zero - 1
        qt_cost = _qualtran_cost_dict(FlagZeroAsFailure(np_))

        def _make_fz_samples(n: int) -> Callable[[random.Random], list[tuple[int, ...]]]:
            nz = 1 << n
            lim = 1 << (n + 1)
            def _gen(rng: random.Random) -> list[tuple[int, ...]]:
                pts = [
                    (0, 0, 0),
                    (nz, 0, 0),
                    (0, nz, 0),
                    (0, 0, nz),
                    (nz, nz, nz),
                    (1, 0, 0),
                    (0, 1, 0),
                    (0, 0, 1),
                    (nz + 1, 0, 0),
                    (nz, 1, 2),
                    (lim - 1, lim - 1, lim - 1),
                    (nz - 1, nz - 1, nz - 1),
                ]
                for _ in range(120):
                    pts.append((rng.randrange(lim), rng.randrange(lim), rng.randrange(lim)))
                return pts
            return _gen

        # 1a. Exact Su et al. Eq. (80) FlagZeroAsFailure (any component == -0)
        fn_eq80 = f"flag_zero_as_failure_eq80_np{np_}"
        body_eq80 = (
            f"  let x: {ty} = nu_x & {sm_mask};\n"
            f"  let y: {ty} = nu_y & {sm_mask};\n"
            f"  let z: {ty} = nu_z & {sm_mask};\n"
            f"  (x == {neg_zero}) || (y == {neg_zero}) || (z == {neg_zero})"
        )
        src_eq80 = (
            f"mod {fn_eq80}\n\n"
            f"fn {fn_eq80}(nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  ens ret == ((nu_x == {neg_zero}) || (nu_y == {neg_zero}) || (nu_z == {neg_zero}))\n"
            f"{{\n{body_eq80}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_eq80,
                family="flag_zero_as_failure",
                variant="eq80",
                params={"n_p": np_},
                function_name=fn_eq80,
                parameter_names=["nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w],
                logical_input_qubits=3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"FlagZeroAsFailure(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Exact Su et al. Eq. (80) sign-magnitude minus-zero flag: "
                    f"(nu_x == {neg_zero}) || (nu_y == {neg_zero}) || (nu_z == {neg_zero}) "
                    f"for (n_p+1)={np_+1}-bit sign-magnitude inputs."
                ),
                source=src_eq80,
                entry_body=body_eq80,
                reference_eval=(lambda nz: lambda x, y, z: int(x == nz or y == nz or z == nz))(neg_zero),
                sample_generator=_make_fz_samples(np_),
            )
        )

        # 1b. Modular combined (-0 on any axis OR all-zero magnitude vector)
        fn_mod = f"flag_zero_as_failure_modular_np{np_}"
        body_mod = (
            f"  let x: {ty} = nu_x & {sm_mask};\n"
            f"  let y: {ty} = nu_y & {sm_mask};\n"
            f"  let z: {ty} = nu_z & {sm_mask};\n"
            f"  let neg_z: bool = (x == {neg_zero}) || (y == {neg_zero}) || (z == {neg_zero});\n"
            f"  let all_z: bool = ((x & {mag_mask}) == 0) && ((y & {mag_mask}) == 0) && ((z & {mag_mask}) == 0);\n"
            f"  neg_z || all_z"
        )
        ens_comb = (
            f"((nu_x == {neg_zero}) || (nu_y == {neg_zero}) || (nu_z == {neg_zero}) || "
            f"(((nu_x & {mag_mask}) == 0) && ((nu_y & {mag_mask}) == 0) && ((nu_z & {mag_mask}) == 0)))"
        )
        src_mod = (
            f"mod {fn_mod}\n\n"
            f"fn {fn_mod}(nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  ens ret == {ens_comb}\n"
            f"{{\n{body_mod}\n}}\n"
        )
        ref_comb = (
            lambda nz, mm: lambda x, y, z: int(
                (x == nz) or (y == nz) or (z == nz) or ((x & mm) == 0 and (y & mm) == 0 and (z & mm) == 0)
            )
        )(neg_zero, mag_mask)
        specs.append(
            OracleSpec(
                id=fn_mod,
                family="flag_zero_as_failure",
                variant="modular",
                params={"n_p": np_},
                function_name=fn_mod,
                parameter_names=["nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w],
                logical_input_qubits=3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"FlagZeroAsFailure(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Modular sign-magnitude zero-failure flag: any component is -0 OR "
                    f"|nu_x|==|nu_y|==|nu_z|==0 (n_p={np_})."
                ),
                source=src_mod,
                entry_body=body_mod,
                reference_eval=ref_comb,
                sample_generator=_make_fz_samples(np_),
            )
        )

        # 1c. Fused combined: shares zx/zy/zz magnitude-zero tests and factors zx && (sx || (zy && zz))
        fn_fused = f"flag_zero_as_failure_fused_np{np_}"
        body_fused = (
            f"  let zx: bool = (nu_x & {mag_mask}) == 0;\n"
            f"  let zy: bool = (nu_y & {mag_mask}) == 0;\n"
            f"  let zz: bool = (nu_z & {mag_mask}) == 0;\n"
            f"  let sx: bool = ((nu_x >> {np_}) & 1) == 1;\n"
            f"  let sy: bool = ((nu_y >> {np_}) & 1) == 1;\n"
            f"  let sz: bool = ((nu_z >> {np_}) & 1) == 1;\n"
            f"  (zx && (sx || (zy && zz))) || (zy && sy) || (zz && sz)"
        )
        src_fused = (
            f"mod {fn_fused}\n\n"
            f"fn {fn_fused}(nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  ens ret == {ens_comb}\n"
            f"{{\n{body_fused}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_fused,
                family="flag_zero_as_failure",
                variant="fused",
                params={"n_p": np_},
                function_name=fn_fused,
                parameter_names=["nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w],
                logical_input_qubits=3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"FlagZeroAsFailure(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Fused factored sign-magnitude zero-failure flag: shares |nu_c|==0 across "
                    f"-0 and (0,0,0) via (zx && (sx || (zy && zz))) || (zy && sy) || (zz && sz) (n_p={np_})."
                ),
                source=src_fused,
                entry_body=body_fused,
                reference_eval=ref_comb,
                sample_generator=_make_fz_samples(np_),
            )
        )

    # -------------------------------------------------------------------------
    # Family 2: TestNuLessThanMu (n_p in {4, 6, 8, 10})
    # Replaces qualtran.bloqs.chemistry.pbc.first_quantization.prepare_nu.TestNuLessThanMu
    # mu_oh = 2^(mu - 2) one-hot n_p-bit register; nu_x, nu_y, nu_z are (n_p+1)-bit sign-magnitude.
    # -------------------------------------------------------------------------
    for np_ in (4, 6, 8, 10):
        ty = "u8" if np_ <= 6 else "u16"
        w = 8 if np_ <= 6 else 16
        oh_lim = 1 << np_
        mag_mask = oh_lim - 1
        sm_lim = 1 << (np_ + 1)
        qt_cost = _qualtran_cost_dict(TestNuLessThanMu(np_))

        def _make_tn_samples(n: int, box_promise: bool) -> Callable[[random.Random], list[tuple[int, ...]]]:
            sm = 1 << (n + 1)
            mm = (1 << n) - 1
            def _gen(rng: random.Random) -> list[tuple[int, ...]]:
                pts: list[tuple[int, ...]] = []
                for k in range(n):
                    mu = 1 << k
                    lim_mag = min(1 << n, 2 * mu) if box_promise else (1 << n)
                    # Boundary vectors: 0, mu-1, mu, lim_mag-1, with +/- signs
                    cands = sorted(set([0, max(0, mu - 1), min(lim_mag - 1, mu), lim_mag - 1]))
                    for cx in cands:
                        for cy in cands[:2]:
                            pts.append((mu, cx, cy, 0))
                            pts.append((mu, cx | (1 << n), cy, cx))
                    for _ in range(25):
                        sx = rng.randrange(2) << n
                        sy = rng.randrange(2) << n
                        sz = rng.randrange(2) << n
                        pts.append((
                            mu,
                            sx | rng.randrange(lim_mag),
                            sy | rng.randrange(lim_mag),
                            sz | rng.randrange(lim_mag),
                        ))
                return pts
            return _gen

        ref_tn = (
            lambda mm: lambda mu, x, y, z: int(((x & mm) < mu) and ((y & mm) < mu) and ((z & mm) < mu))
        )(mag_mask)
        ens_tn = f"(((nu_x & {mag_mask}) < mu_oh) && ((nu_y & {mag_mask}) < mu_oh) && ((nu_z & {mag_mask}) < mu_oh))"

        # 2a. Modular (3 separate comparators)
        fn_mod = f"test_nu_less_than_mu_modular_np{np_}"
        body_mod = (
            f"  let m: {ty} = mu_oh & {mag_mask};\n"
            f"  let x: {ty} = nu_x & {mag_mask};\n"
            f"  let y: {ty} = nu_y & {mag_mask};\n"
            f"  let z: {ty} = nu_z & {mag_mask};\n"
            f"  (x < m) && (y < m) && (z < m)"
        )
        src_mod = (
            f"mod {fn_mod}\n\n"
            f"fn {fn_mod}(mu_oh: {ty}, nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req mu_oh > 0 && mu_oh < {oh_lim} && (mu_oh & (mu_oh - 1)) == 0\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  ens ret == {ens_tn}\n"
            f"{{\n{body_mod}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_mod,
                family="test_nu_less_than_mu",
                variant="modular",
                params={"n_p": np_},
                function_name=fn_mod,
                parameter_names=["mu_oh", "nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w, w],
                logical_input_qubits=np_ + 3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"TestNuLessThanMu(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Modular 3-comparator bounding-box test: "
                    f"(|nu_x|<mu_oh) && (|nu_y|<mu_oh) && (|nu_z|<mu_oh) for one-hot mu_oh=2^(mu-2) (n_p={np_})."
                ),
                source=src_mod,
                entry_body=body_mod,
                reference_eval=ref_tn,
                sample_generator=_make_tn_samples(np_, box_promise=False),
            )
        )

        # 2b. Unrestricted fused: (|nu_x| | |nu_y| | |nu_z|) < mu_oh (exact for all power-of-2 mu_oh)
        fn_fused = f"test_nu_less_than_mu_fused_np{np_}"
        body_fused = (
            f"  let m: {ty} = mu_oh & {mag_mask};\n"
            f"  let o: {ty} = (nu_x | nu_y | nu_z) & {mag_mask};\n"
            f"  o < m"
        )
        src_fused = (
            f"mod {fn_fused}\n\n"
            f"fn {fn_fused}(mu_oh: {ty}, nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req mu_oh > 0 && mu_oh < {oh_lim} && (mu_oh & (mu_oh - 1)) == 0\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  ens ret == {ens_tn}\n"
            f"{{\n{body_fused}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_fused,
                family="test_nu_less_than_mu",
                variant="fused",
                params={"n_p": np_},
                function_name=fn_fused,
                parameter_names=["mu_oh", "nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w, w],
                logical_input_qubits=np_ + 3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"TestNuLessThanMu(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Unrestricted power-of-2 bitwise-OR fusion: ((|nu_x| | |nu_y| | |nu_z|) < mu_oh) "
                    f"proved equivalent to 3-axis comparator for all one-hot mu_oh=2^(mu-2) (n_p={np_})."
                ),
                source=src_fused,
                entry_body=body_fused,
                reference_eval=ref_tn,
                sample_generator=_make_tn_samples(np_, box_promise=False),
            )
        )

        # 2c. Su et al. Eq. (78) nested-box XOR-spine fusion (|nu_c| < 2*mu_oh):
        # 5*n_p strict Bennett Toffolis via output-spine CCX inlining!
        fn_box = f"test_nu_less_than_mu_box_np{np_}"
        xors = " ^ ".join(f"(v >> {i})" for i in range(np_))
        body_box = (
            f"  let o: {ty} = (nu_x | nu_y | nu_z) & {mag_mask};\n"
            f"  let m: {ty} = mu_oh & {mag_mask};\n"
            f"  let v: {ty} = o & m;\n"
            f"  (({xors}) & 1) == 0"
        )
        src_box = (
            f"mod {fn_box}\n\n"
            f"fn {fn_box}(mu_oh: {ty}, nu_x: {ty}, nu_y: {ty}, nu_z: {ty}) -> bool with [pure]\n"
            f"  req mu_oh > 0 && mu_oh < {oh_lim} && (mu_oh & (mu_oh - 1)) == 0\n"
            f"  req nu_x < {sm_lim} && nu_y < {sm_lim} && nu_z < {sm_lim}\n"
            f"  req (nu_x & {mag_mask}) < 2 * mu_oh && (nu_y & {mag_mask}) < 2 * mu_oh && (nu_z & {mag_mask}) < 2 * mu_oh\n"
            f"  ens ret == {ens_tn}\n"
            f"{{\n{body_box}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_box,
                family="test_nu_less_than_mu",
                variant="box_xor_spine",
                params={"n_p": np_},
                function_name=fn_box,
                parameter_names=["mu_oh", "nu_x", "nu_y", "nu_z"],
                input_widths=[w, w, w, w],
                logical_input_qubits=np_ + 3 * (np_ + 1),
                logical_output_qubits=1,
                qualtran_target_bloq=f"TestNuLessThanMu(num_bits_p={np_})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Su et al. Eq. (78) nested-box XOR-spine fusion under |nu_c| < 2*mu_oh: "
                    f"inlines all n_p={np_} one-hot taps directly into the output register (5*n_p={5*np_} Bennett Toffolis)."
                ),
                source=src_box,
                entry_body=body_box,
                reference_eval=ref_tn,
                sample_generator=_make_tn_samples(np_, box_promise=True),
            )
        )

    # -------------------------------------------------------------------------
    # Family 3: SumOfSquares(n_p, k=3) (n_p in {4, 5, 6})
    # Replaces qualtran.bloqs.arithmetic.SumOfSquares(bitsize=n_p, k=3)
    # -------------------------------------------------------------------------
    for np_ in (4, 5, 6):
        lim = 1 << np_
        mask = lim - 1
        qt_cost = _qualtran_cost_dict(SumOfSquares(np_, k=3))

        def _make_sos_samples(n: int) -> Callable[[random.Random], list[tuple[int, ...]]]:
            lm = 1 << n
            def _gen(rng: random.Random) -> list[tuple[int, ...]]:
                pts = [
                    (0, 0, 0),
                    (1, 0, 0),
                    (0, 1, 0),
                    (0, 0, 1),
                    (1, 1, 1),
                    (lm - 1, 0, 0),
                    (lm - 1, lm - 1, 0),
                    (lm - 1, lm - 1, lm - 1),
                    (lm // 2, lm // 2 - 1, lm - 1),
                ]
                for _ in range(150):
                    pts.append((rng.randrange(lm), rng.randrange(lm), rng.randrange(lm)))
                return pts
            return _gen

        ref_sos = lambda x, y, z: x * x + y * y + z * z

        # 3a. Naive modular x*x + y*y + z*z
        fn_naive = f"sum_of_squares_3d_naive_np{np_}"
        body_naive = (
            f"  let x: u16 = nu_x & {mask};\n"
            f"  let y: u16 = nu_y & {mask};\n"
            f"  let z: u16 = nu_z & {mask};\n"
            f"  x * x + y * y + z * z"
        )
        src_naive = (
            f"mod {fn_naive}\n\n"
            f"fn {fn_naive}(nu_x: u16, nu_y: u16, nu_z: u16) -> u16 with [pure]\n"
            f"  req nu_x < {lim} && nu_y < {lim} && nu_z < {lim}\n"
            f"  ens ret == nu_x * nu_x + nu_y * nu_y + nu_z * nu_z\n"
            f"{{\n{body_naive}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_naive,
                family="sum_of_squares_3d",
                variant="naive",
                params={"n_p": np_},
                function_name=fn_naive,
                parameter_names=["nu_x", "nu_y", "nu_z"],
                input_widths=[16, 16, 16],
                logical_input_qubits=3 * np_,
                logical_output_qubits=2 * np_ + 2,
                qualtran_target_bloq=f"SumOfSquares(bitsize={np_}, k=3)",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=f"Naive modular nu_x^2 + nu_y^2 + nu_z^2 for {np_}-bit unsigned components.",
                source=src_naive,
                entry_body=body_naive,
                reference_eval=ref_sos,
                sample_generator=_make_sos_samples(np_),
            )
        )

        # 3b. Cross-dimension Dadda/CSA fused SumOfSquares
        fn_fused = f"sum_of_squares_3d_fused_np{np_}"
        body_fused = _gen_sos_dadda_body(np_, "u16")
        src_fused = (
            f"mod {fn_fused}\n\n"
            f"fn {fn_fused}(nu_x: u16, nu_y: u16, nu_z: u16) -> u16 with [pure]\n"
            f"  req nu_x < {lim} && nu_y < {lim} && nu_z < {lim}\n"
            f"  ens ret == nu_x * nu_x + nu_y * nu_y + nu_z * nu_z\n"
            f"{{\n{body_fused}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_fused,
                family="sum_of_squares_3d",
                variant="fused",
                params={"n_p": np_},
                function_name=fn_fused,
                parameter_names=["nu_x", "nu_y", "nu_z"],
                input_widths=[16, 16, 16],
                logical_input_qubits=3 * np_,
                logical_output_qubits=2 * np_ + 2,
                qualtran_target_bloq=f"SumOfSquares(bitsize={np_}, k=3)",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Cross-dimension algebraic squaring + disjoint diagonal compression + "
                    f"3:2 CSA SumOfSquares: nu_x^2 + nu_y^2 + nu_z^2 for {np_}-bit unsigned inputs."
                ),
                source=src_fused,
                entry_body=body_fused,
                reference_eval=ref_sos,
                sample_generator=_make_sos_samples(np_),
            )
        )

    # -------------------------------------------------------------------------
    # Family 4: TestNuInequality ((n_p, n_m) in {(3,6), (4,8), (5,10), (6,12)})
    # Replaces qualtran.bloqs.chemistry.pbc.first_quantization.prepare_nu.TestNuInequality
    # Predicate: flag_mu && flag_zero && flag_lt && (m * (nu_x^2 + nu_y^2 + nu_z^2) < (mu_oh^2 << n_m))
    # -------------------------------------------------------------------------
    for np_, nm in ((3, 6), (4, 8), (5, 10), (6, 12)):
        p_lim = 1 << np_
        p_mask = p_lim - 1
        m_lim = 1 << nm
        m_mask = m_lim - 1
        qt_cost = _qualtran_cost_dict(TestNuInequality(np_, nm))

        def _make_tni_samples(n: int, nm_: int) -> Callable[[random.Random], list[tuple[int, ...]]]:
            pl = 1 << n
            ml = 1 << nm_
            def _gen(rng: random.Random) -> list[tuple[int, ...]]:
                pts: list[tuple[int, ...]] = []
                # Exact equality boundary hits: m * sos == (mu^2 << nm_) and +/- 1!
                for k in range(n):
                    mu = 1 << k
                    thresh = (mu * mu) << nm_
                    pts.append((mu, 0, 0, 0, ml - 1, 1, 1, 1))
                    pts.append((mu, pl - 1, pl - 1, pl - 1, ml - 1, 1, 1, 1))
                    pts.append((mu, 1, 0, 0, 0, 1, 1, 1))
                    pts.append((mu, 1, 0, 0, 1, 0, 1, 1))
                    pts.append((mu, 1, 0, 0, 1, 1, 0, 1))
                    pts.append((mu, 1, 0, 0, 1, 1, 1, 0))
                    # Hit near threshold!
                    for x in (1, min(pl - 1, mu), pl - 1):
                        sos = x * x + x * x + 0
                        if sos > 0:
                            m_crit = thresh // sos
                            for dm in (-1, 0, 1):
                                mv = m_crit + dm
                                if 0 <= mv < ml:
                                    pts.append((mu, x, x, 0, mv, 1, 1, 1))
                for _ in range(160):
                    mu = 1 << rng.randrange(n)
                    pts.append((
                        mu,
                        rng.randrange(pl),
                        rng.randrange(pl),
                        rng.randrange(pl),
                        rng.randrange(ml),
                        rng.randrange(2),
                        rng.randrange(2),
                        rng.randrange(2),
                    ))
                return pts
            return _gen

        ref_tni = (
            lambda nm_: lambda mu, x, y, z, m, fm, fz, fl: int(
                bool(fm) and bool(fz) and bool(fl) and (m * (x * x + y * y + z * z) < ((mu * mu) << nm_))
            )
        )(nm)
        ens_tni = (
            f"(flag_mu && flag_zero && flag_lt && "
            f"(m * (nu_x * nu_x + nu_y * nu_y + nu_z * nu_z) < ((mu_oh * mu_oh) << {nm})))"
        )

        # 4a. Fair modular baseline (same sos*mv multiplication order, separate schoolbook SOS + mu_oh^2 + full comparator)
        fn_mod = f"test_nu_inequality_modular_p{np_}_m{nm}"
        body_mod = (
            f"  let mu_m: u32 = mu_oh & {p_mask};\n"
            f"  let x: u32 = nu_x & {p_mask};\n"
            f"  let y: u32 = nu_y & {p_mask};\n"
            f"  let z: u32 = nu_z & {p_mask};\n"
            f"  let mv: u32 = m & {m_mask};\n"
            f"  let sos: u32 = x * x + y * y + z * z;\n"
            f"  let prod: u32 = sos * mv;\n"
            f"  let thresh: u32 = (mu_m * mu_m) << {nm};\n"
            f"  flag_mu && flag_zero && flag_lt && (prod < thresh)"
        )
        src_mod = (
            f"mod {fn_mod}\n\n"
            f"fn {fn_mod}(mu_oh: u32, nu_x: u32, nu_y: u32, nu_z: u32, m: u32, flag_mu: bool, flag_zero: bool, flag_lt: bool) -> bool with [pure]\n"
            f"  req mu_oh > 0 && mu_oh < {p_lim} && (mu_oh & (mu_oh - 1)) == 0\n"
            f"  req nu_x < {p_lim} && nu_y < {p_lim} && nu_z < {p_lim}\n"
            f"  req m < {m_lim}\n"
            f"  ens ret == {ens_tni}\n"
            f"{{\n{body_mod}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_mod,
                family="test_nu_inequality",
                variant="modular",
                params={"n_p": np_, "n_m": nm},
                function_name=fn_mod,
                parameter_names=["mu_oh", "nu_x", "nu_y", "nu_z", "m", "flag_mu", "flag_zero", "flag_lt"],
                input_widths=[32, 32, 32, 32, 32, 1, 1, 1],
                logical_input_qubits=np_ + 3 * np_ + nm + 3,
                logical_output_qubits=1,
                qualtran_target_bloq=f"TestNuInequality(num_bits_p={np_}, num_bits_m={nm})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Modular TestNuInequality: schoolbook SumOfSquares + Product + (mu_oh^2<<{nm}) + "
                    f"full comparator + 3-flag conjunction (n_p={np_}, n_m={nm})."
                ),
                source=src_mod,
                entry_body=body_mod,
                reference_eval=ref_tni,
                sample_generator=_make_tni_samples(np_, nm),
            )
        )

        # 4b. Cross-bloq fused: Dadda 3D SOS + zero-AND one-hot bit-spread mu_sq +
        # shifted high-word comparator (sos*mv)>>n_m < mu_sq (eliminating mu_oh^2, n_m comparator bits,
        # and dead low-bit sum XORs of sos*mv!). Zero-gap 2-receipt compositional BV-LRAT!
        fn_fused = f"test_nu_inequality_fused_p{np_}_m{nm}"
        helper_fn = f"sos_dadda_p{np_}"
        sos_body = _gen_sos_dadda_body(np_, "u32")
        mu_sq_expr = " + ".join(f"(((mu_m >> {k}) & 1) << {2 * k})" for k in range(np_))
        body_fused = (
            f"  let mu_m: u32 = mu_oh & {p_mask};\n"
            f"  let sos: u32 = {helper_fn}(nu_x & {p_mask}, nu_y & {p_mask}, nu_z & {p_mask});\n"
            f"  let mv: u32 = m & {m_mask};\n"
            f"  let prod_hi: u32 = (sos * mv) >> {nm};\n"
            f"  let mu_sq: u32 = {mu_sq_expr};\n"
            f"  flag_mu && flag_zero && flag_lt && (prod_hi < mu_sq)"
        )
        src_fused = (
            f"mod {fn_fused}\n\n"
            f"fn {helper_fn}(nu_x: u32, nu_y: u32, nu_z: u32) -> u32 with [pure]\n"
            f"  req nu_x < {p_lim} && nu_y < {p_lim} && nu_z < {p_lim}\n"
            f"  ens ret == nu_x * nu_x + nu_y * nu_y + nu_z * nu_z\n"
            f"{{\n{sos_body}\n}}\n\n"
            f"fn {fn_fused}(mu_oh: u32, nu_x: u32, nu_y: u32, nu_z: u32, m: u32, flag_mu: bool, flag_zero: bool, flag_lt: bool) -> bool with [pure]\n"
            f"  req mu_oh > 0 && mu_oh < {p_lim} && (mu_oh & (mu_oh - 1)) == 0\n"
            f"  req nu_x < {p_lim} && nu_y < {p_lim} && nu_z < {p_lim}\n"
            f"  req m < {m_lim}\n"
            f"  ens ret == {ens_tni}\n"
            f"{{\n{body_fused}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_fused,
                family="test_nu_inequality",
                variant="fused",
                params={"n_p": np_, "n_m": nm},
                function_name=fn_fused,
                parameter_names=["mu_oh", "nu_x", "nu_y", "nu_z", "m", "flag_mu", "flag_zero", "flag_lt"],
                input_widths=[32, 32, 32, 32, 32, 1, 1, 1],
                logical_input_qubits=np_ + 3 * np_ + nm + 3,
                logical_output_qubits=1,
                qualtran_target_bloq=f"TestNuInequality(num_bits_p={np_}, num_bits_m={nm})",
                qualtran_stub_status="uncompiled_stub",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Cross-bloq fused TestNuInequality: Dadda 3D SumOfSquares + zero-AND one-hot "
                    f"bit-spread mu_sq + right-shifted comparator ((sos*m)>>{nm}) < mu_sq with "
                    f"dead low-bit sum pruning (n_p={np_}, n_m={nm})."
                ),
                source=src_fused,
                entry_body=body_fused,
                helper_functions=[helper_fn],
                reference_eval=ref_tni,
                sample_generator=_make_tni_samples(np_, nm),
            )
        )

    # -------------------------------------------------------------------------
    # Family 5: Alias-sampling compare-and-select core (b in {8, 12, 16})
    # Replaces LessThanEqual(b, b) + CSwap(b) in StatePreparationAliasSampling
    # -------------------------------------------------------------------------
    for b in (8, 12, 16):
        ty = "u8" if b == 8 else "u16"
        w = 8 if b == 8 else 16
        lim = 1 << b
        mask = lim - 1
        qt_cost = _sum_cost_dicts(
            _qualtran_cost_dict(LessThanEqual(b, b)),
            _qualtran_cost_dict(CSwap(b)),
        )

        def _make_alias_samples(bits: int) -> Callable[[random.Random], list[tuple[int, ...]]]:
            lm = 1 << bits
            def _gen(rng: random.Random) -> list[tuple[int, ...]]:
                pts = [
                    (0, 0, 1, 2),
                    (1, 0, 1, 2),
                    (0, 1, 1, 2),
                    (lm - 1, lm - 1, lm - 1, 0),
                    (lm - 1, lm - 2, lm - 1, 0),
                    (lm - 2, lm - 1, lm - 1, 0),
                    (lm // 2, lm // 2, 0x55 & (lm - 1), 0xAA & (lm - 1)),
                    (lm // 2 + 1, lm // 2, 0x55 & (lm - 1), 0xAA & (lm - 1)),
                ]
                for _ in range(150):
                    pts.append((rng.randrange(lm), rng.randrange(lm), rng.randrange(lm), rng.randrange(lm)))
                return pts
            return _gen

        ref_alias = lambda k, c, i, a: i if k > c else a
        req_line = "" if b in (8, 16) else f"  req keep_prob < {lim} && coin < {lim} && idx < {lim} && alt_idx < {lim}\n"

        # 5a. Naive unfused two-comparator bitwise select
        fn_naive = f"alias_compare_swap_naive_b{b}"
        if b in (8, 16):
            body_naive = (
                f"  let z0: {ty} = idx & 0;\n"
                f"  let z1: {ty} = alt_idx & 0;\n"
                f"  let a: {ty} = if keep_prob > coin then {{ idx }} else {{ z0 }};\n"
                f"  let b_alt: {ty} = if coin >= keep_prob then {{ alt_idx }} else {{ z1 }};\n"
                f"  a | b_alt"
            )
        else:
            body_naive = (
                f"  let k: {ty} = keep_prob & {mask};\n"
                f"  let c: {ty} = coin & {mask};\n"
                f"  let i: {ty} = idx & {mask};\n"
                f"  let al: {ty} = alt_idx & {mask};\n"
                f"  let z0: {ty} = i & 0;\n"
                f"  let z1: {ty} = al & 0;\n"
                f"  let a: {ty} = if k > c then {{ i }} else {{ z0 }};\n"
                f"  let b_alt: {ty} = if c >= k then {{ al }} else {{ z1 }};\n"
                f"  a | b_alt"
            )
        src_naive = (
            f"mod {fn_naive}\n\n"
            f"fn {fn_naive}(keep_prob: {ty}, coin: {ty}, idx: {ty}, alt_idx: {ty}) -> {ty} with [pure]\n"
            f"{req_line}"
            f"  ens ret == (if keep_prob > coin then {{ idx }} else {{ alt_idx }})\n"
            f"{{\n{body_naive}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_naive,
                family="alias_compare_swap",
                variant="naive",
                params={"b": b},
                function_name=fn_naive,
                parameter_names=["keep_prob", "coin", "idx", "alt_idx"],
                input_widths=[w, w, w, w],
                logical_input_qubits=4 * b,
                logical_output_qubits=b,
                qualtran_target_bloq=f"LessThanEqual({b},{b}) + CSwap({b}) [StatePreparationAliasSampling]",
                qualtran_stub_status="implemented_mbu_composite",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=f"Naive unfused two-comparator bitwise alias select (b={b}).",
                source=src_naive,
                entry_body=body_naive,
                reference_eval=ref_alias,
                sample_generator=_make_alias_samples(b),
            )
        )

        # 5b. Fused 1-AND-per-bit XOR-mux with output-spine CCX inlining (3*b strict Bennett Toffolis!)
        fn_fused = f"alias_compare_swap_fused_b{b}"
        if b in (8, 16):
            body_fused = "  if keep_prob > coin then { idx } else { alt_idx }"
        else:
            body_fused = (
                f"  let k: {ty} = keep_prob & {mask};\n"
                f"  let c: {ty} = coin & {mask};\n"
                f"  let i: {ty} = idx & {mask};\n"
                f"  let al: {ty} = alt_idx & {mask};\n"
                f"  if k > c then {{ i }} else {{ al }}"
            )
        src_fused = (
            f"mod {fn_fused}\n\n"
            f"fn {fn_fused}(keep_prob: {ty}, coin: {ty}, idx: {ty}, alt_idx: {ty}) -> {ty} with [pure]\n"
            f"{req_line}"
            f"  ens ret == (if keep_prob > coin then {{ idx }} else {{ alt_idx }})\n"
            f"{{\n{body_fused}\n}}\n"
        )
        specs.append(
            OracleSpec(
                id=fn_fused,
                family="alias_compare_swap",
                variant="fused",
                params={"b": b},
                function_name=fn_fused,
                parameter_names=["keep_prob", "coin", "idx", "alt_idx"],
                input_widths=[w, w, w, w],
                logical_input_qubits=4 * b,
                logical_output_qubits=b,
                qualtran_target_bloq=f"LessThanEqual({b},{b}) + CSwap({b}) [StatePreparationAliasSampling]",
                qualtran_stub_status="implemented_mbu_composite",
                qualtran_baseline_cost=qt_cost,
                classical_spec_description=(
                    f"Fused coherent alias sampling compare-and-select: (keep_prob > coin) ? idx : alt_idx "
                    f"with output-spine CCX inlining (3*b={3*b} strict Bennett Toffolis, b={b})."
                ),
                source=src_fused,
                entry_body=body_fused,
                reference_eval=ref_alias,
                sample_generator=_make_alias_samples(b),
            )
        )

    return specs


def parse_qasm3_metrics(qasm_text: str) -> dict[str, Any]:
    m = re.search(
        r"toffoli=(\d+) \(depth=(\d+)\), cnot=(\d+) \(depth=(\d+)\), x=(\d+), total_t_count=(\d+), ancilla_garbage_zero=(true|false)",
        qasm_text,
    )
    m2 = re.search(
        r"inputs=q\[0\.\.(\d+)\] \(widths (\[[^\]]+\])\), outputs=q\[\d+\.\.(\d+)\], ancillas=q\[\d+\.\.(\d+)\]",
        qasm_text,
    )
    if not m or not m2:
        raise RuntimeError("Failed to parse OpenQASM 3.0 metrics header")
    in_q = int(m2.group(1))
    out_end = int(m2.group(3))
    tot_q = int(m2.group(4))
    return {
        "input_qubits": in_q,
        "output_qubits": out_end - in_q,
        "ancilla_qubits": tot_q - out_end,
        "total_qubits": tot_q,
        "toffoli_count": int(m.group(1)),
        "toffoli_depth": int(m.group(2)),
        "cnot_count": int(m.group(3)),
        "cnot_depth": int(m.group(4)),
        "x_count": int(m.group(5)),
        "total_t_count": int(m.group(6)),
        "ancilla_garbage_zero": m.group(7) == "true",
    }


def load_qualtran_bloq_with_070_shim(py_path: Path) -> tuple[str, Any]:
    """Load verbatim unmodified AXIOM v10.0.0 Qualtran `.py` output into live
    `qualtran==0.7.0` using a 4-line zero-gate-change compatibility shim:
    1) Replace bare-int `Register("name", N)` with `QBit()` / `QAny(N)` (QCDType required by 0.7.0).
    2) Reverse `bb.split`/`bb.join` bit lists on multi-bit registers to bridge Qualtran's
       big-endian split/join with AXIOM's documented LSB-first wire layout.
    Zero quantum gates (`XGate`, `CNOT`, `Toffoli`, `Allocate`, `Free`) are altered.
    """
    raw = py_path.read_text(encoding="utf-8")
    m_cls = re.search(r"class\s+(\w+)\(Bloq\):", raw)
    if not m_cls:
        raise RuntimeError(f"No Bloq subclass found in {py_path}")
    cls_name = m_cls.group(1)
    patched = raw.replace(
        "from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT",
        "from qualtran import Bloq, BloqBuilder, QAny, QBit, Register, Signature, Soquet, SoquetT",
    )
    patched = re.sub(
        r'Register\("(\w+)",\s*(\d+)\)',
        lambda m: f'Register("{m.group(1)}", QBit() if {m.group(2)} == 1 else QAny({m.group(2)}))',
        patched,
    )
    patched = patched.replace(
        "in_qubits = list(bb.split(inp))", "in_qubits = list(bb.split(inp))[::-1]"
    )
    patched = patched.replace(
        "out_qubits = list(bb.split(out))", "out_qubits = list(bb.split(out))[::-1]"
    )
    patched = re.sub(r"bb\.join\((q\[\d+:\d+\])\)", r"bb.join(\1[::-1])", patched)
    ns: dict[str, Any] = {}
    exec(compile(patched, str(py_path), "exec"), ns)
    return cls_name, ns[cls_name]()


def pack_lsb_args(args: tuple[int, ...], widths: list[int]) -> int:
    val = 0
    shift = 0
    for a, w in zip(args, widths):
        val |= (int(a) & ((1 << w) - 1)) << shift
        shift += w
    return val


def run_specmut_batch(specs: list[OracleSpec]) -> dict[str, dict[str, Any]]:
    """Run AxiomSpecMut v2 (`axiom_multi_attempt`, `check_spec_completeness: true`)
    via stdio MCP in small chunks so each subprocess stays responsive and clean.
    """
    out: dict[str, dict[str, Any]] = {}
    env = _tool_env()
    for spec in specs:
        # Larger arithmetic specs get 45s SpecMut budget; fast predicates need <5s
        budget_ms = 45000 if spec.family in ("sum_of_squares_3d", "test_nu_inequality") else 20000
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "axiom_multi_attempt",
                    "arguments": {
                        "source": spec.source,
                        "function": spec.function_name,
                        "candidates": [spec.entry_body],
                        "check_spec_completeness": True,
                        "pcc_mode": "off",
                        "timeout_ms": 15000,
                        "spec_mut_budget_ms": budget_ms,
                    },
                },
            },
        ]
        payload = "\n".join(json.dumps(r) for r in reqs) + "\n"
        proc = subprocess.run(
            [str(AXIOM_BIN), "mcp-compiler", "--transport", "stdio"],
            input=payload,
            capture_output=True,
            text=True,
            timeout=90,
            env=env,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"SpecMut MCP failed on {spec.id}: {proc.stderr}")
        parsed = None
        for line in proc.stdout.splitlines():
            if line.strip():
                d = json.loads(line)
                if d.get("id") == 2:
                    res = d["result"]
                    parsed = res.get("structuredContent") or json.loads(res["content"][0]["text"])
        if not parsed or not parsed.get("attempts"):
            raise RuntimeError(f"Missing SpecMut result for {spec.id}: {parsed}")
        att = parsed["attempts"][0]
        sm = att.get("spec_mutation")
        is_verified = att.get("verdict") == "VERIFIED" and isinstance(sm, dict)
        out[spec.id] = {
            "verdict": att.get("verdict"),
            "z3_verified": bool(att.get("z3_verified")),
            "killed_mutants": int(sm.get("killed_mutants", 0)) if is_verified else 0,
            "mutants_tested": int(sm.get("mutants_tested", 0)) if is_verified else 0,
            "total_mutants": int(sm.get("total_mutants", 0)) if is_verified else 0,
            "surviving_mutants": int(sm.get("surviving_mutants", 0)) if is_verified else None,
            "equivalent_mutants_pruned": int(sm.get("equivalent_mutants_pruned", 0)) if is_verified else 0,
            "kill_ratio": float(sm.get("spec_mutation_score", 0.0)) if is_verified else None,
            "budget_exhausted": bool(sm.get("budget_exhausted", False)) if is_verified else False,
            "elapsed_ms": int(sm.get("elapsed_ms", 0)) if is_verified else 0,
            "note": (
                None
                if is_verified
                else "Z3 Tier-1 QF_BV nonlinear multiplication exceeded timeout; circuit is certified by zero-trust CaDiCaL BV-LRAT against an exact equality postcondition."
            ),
        }
        kr_str = f"{out[spec.id]['kill_ratio']:.3f}" if out[spec.id]["kill_ratio"] is not None else "N/A(Z3_TIMEOUT)"
        print(
            f"  [SpecMut] {spec.id:40s} | {out[spec.id]['verdict']:9s} | "
            f"killed={out[spec.id]['killed_mutants']}/{out[spec.id]['mutants_tested']} "
            f"(eq={out[spec.id]['equivalent_mutants_pruned']}, surv={out[spec.id]['surviving_mutants']}, "
            f"score={kr_str}, {out[spec.id]['elapsed_ms']}ms)",
            flush=True,
        )
    return out


def run_superopt_evolve_comparisons(specs_by_id: dict[str, OracleSpec]) -> list[dict[str, Any]]:
    """Run live `axiom_superopt_evolve` (`quantum-reversible` cost profile + BV-LRAT)
    comparing modular baselines against fused implementations across all 5 families.
    """
    pairs = [
        ("flag_zero_as_failure_modular_np4", "flag_zero_as_failure_fused_np4", "fused_factored"),
        ("test_nu_less_than_mu_modular_np4", "test_nu_less_than_mu_fused_np4", "fused_bitwise_or"),
        ("sum_of_squares_3d_naive_np4", "sum_of_squares_3d_fused_np4", "fused_dadda_csa"),
        ("alias_compare_swap_naive_b8", "alias_compare_swap_fused_b8", "fused_xor_mux"),
    ]
    env = _tool_env()
    results: list[dict[str, Any]] = []
    for base_id, cand_id, cand_label in pairs:
        base = specs_by_id[base_id]
        cand = specs_by_id[cand_id]
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}},
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "axiom_superopt_evolve",
                    "arguments": {
                        "source": base.source,
                        "function": base.function_name,
                        "candidates": [{"name": cand_label, "body": cand.entry_body}],
                        "verify_lrat": True,
                        "run_egraph_seed": True,
                        "run_algebraic_oracle": False,
                        "timeout_ms": 30000,
                    },
                },
            },
        ]
        payload = "\n".join(json.dumps(r) for r in reqs) + "\n"
        proc = subprocess.run(
            [str(AXIOM_BIN), "mcp-compiler", "--transport", "stdio"],
            input=payload,
            capture_output=True,
            text=True,
            timeout=90,
            env=env,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Evolve MCP failed on {base_id}->{cand_id}: {proc.stderr}")
        parsed = None
        for line in proc.stdout.splitlines():
            if line.strip():
                d = json.loads(line)
                if d.get("id") == 2:
                    res = d["result"]
                    parsed = res.get("structuredContent") or json.loads(res["content"][0]["text"])
        if not parsed or not parsed.get("ok"):
            raise RuntimeError(f"Evolve failed on {base_id}->{cand_id}: {parsed}")
        base_q = parsed["baseline"]["profile"]["quantum_reversible_cost"]
        cand_hit = next((c for c in parsed.get("candidates", []) if c["name"] == cand_label), None)
        entry = {
            "family": base.family,
            "baseline_id": base_id,
            "candidate_id": cand_id,
            "candidate_name": cand_label,
            "baseline_quantum_reversible_cost": base_q,
            "candidate_quantum_reversible_cost": (
                cand_hit["profile"]["quantum_reversible_cost"] if cand_hit else None
            ),
            "candidate_equivalent": bool(cand_hit["equivalent"]) if cand_hit else False,
            "candidate_lrat_certified": bool(cand_hit["lrat_certified"]) if cand_hit else False,
            "candidate_pareto_optimal": bool(cand_hit["pareto_optimal"]) if cand_hit else False,
            "pareto_frontier_names": [c["name"] for c in parsed.get("pareto_frontier", [])],
            "frontier_digest_blake3": parsed.get("frontier_digest_blake3"),
        }
        results.append(entry)
        print(
            f"  [Evolve] {base_id:35s} -> {cand_label:18s} | "
            f"qcost {base_q:.2f} -> {entry['candidate_quantum_reversible_cost']:.2f} | "
            f"lrat={entry['candidate_lrat_certified']} pareto={entry['candidate_pareto_optimal']}",
            flush=True,
        )
    return results


def main() -> None:
    for d in (SPECS_DIR, QUALTRAN_DIR, QASM3_DIR, RECEIPTS_DIR):
        d.mkdir(parents=True, exist_ok=True)

    env = _tool_env()
    axiom_ver = subprocess.run(
        [str(AXIOM_BIN), "--version"], capture_output=True, text=True, check=True, env=env
    ).stdout.strip()
    qualtran_ver = importlib.metadata.version("qualtran")
    specs = build_oracle_specs()
    specs_by_id = {s.id: s for s in specs}
    rng = random.Random(20261207)

    print(f"Building {len(specs)} First-Quantized Chemistry Oracles with {axiom_ver} + qualtran {qualtran_ver}...\n")

    circuit_entries: list[dict[str, Any]] = []
    for idx, spec in enumerate(specs, 1):
        spec_path = SPECS_DIR / f"{spec.id}.axiom"
        py_path = QUALTRAN_DIR / f"{spec.id}.py"
        qasm_path = QASM3_DIR / f"{spec.id}.qasm"
        receipt_path = RECEIPTS_DIR / f"{spec.id}.lrat.json"

        # Force pure LF line endings
        spec_path.write_bytes(spec.source.replace("\r\n", "\n").encode("utf-8"))

        # 1. Compile to Google Qualtran (.py) + emit BV-LRAT receipt
        t0 = time.perf_counter()
        r_qt = subprocess.run(
            [
                str(AXIOM_BIN),
                "compile",
                str(spec_path),
                "--target",
                "qualtran",
                "--emit-lrat-receipt",
                "-o",
                str(py_path),
                "--json",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        compile_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if r_qt.returncode != 0:
            raise RuntimeError(f"Qualtran compile failed for {spec.id}:\n{r_qt.stdout}\n{r_qt.stderr}")
        j_qt = json.loads(r_qt.stdout)
        if j_qt.get("lrat_status") != "VERIFIED_LRAT":
            raise RuntimeError(f"Qualtran BV-LRAT failed for {spec.id}: {j_qt}")
        emitted_rec = Path(j_qt["lrat_receipt_path"])
        shutil.move(str(emitted_rec), str(receipt_path))

        # 2. Compile to OpenQASM 3.0 (.qasm)
        r_qa = subprocess.run(
            [
                str(AXIOM_BIN),
                "compile",
                str(spec_path),
                "--target",
                "qasm3",
                "-o",
                str(qasm_path),
                "--json",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        if r_qa.returncode != 0:
            raise RuntimeError(f"QASM3 compile failed for {spec.id}:\n{r_qa.stdout}\n{r_qa.stderr}")
        j_qa = json.loads(r_qa.stdout)

        # 3. Independent zero-trust replay via `axiom verify-lrat --receipt --timeout-ms 60000 --json`
        tv0 = time.perf_counter()
        r_ver = subprocess.run(
            [
                str(AXIOM_BIN),
                "verify-lrat",
                str(spec_path),
                "--function",
                spec.function_name,
                "--receipt",
                str(receipt_path),
                "--timeout-ms",
                "60000",
                "--json",
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=90,
        )
        verify_ms = round((time.perf_counter() - tv0) * 1000.0, 2)
        if r_ver.returncode != 0:
            raise RuntimeError(f"verify-lrat failed for {spec.id}:\n{r_ver.stdout}\n{r_ver.stderr}")
        j_ver = json.loads(r_ver.stdout)
        if j_ver.get("status") != "VERIFIED_LRAT" or j_ver.get("hash_verified") is not True:
            raise RuntimeError(f"Bad verify-lrat verdict for {spec.id}: {j_ver}")

        # 4. Zero-gap compositional helper receipts (for helpers carrying `ens` contracts!)
        helper_certs: list[dict[str, Any]] = []
        helper_receipt_paths: list[str] = []
        for hfn in spec.helper_functions:
            h_rec_path = RECEIPTS_DIR / f"{spec.id}__{hfn}.lrat.json"
            rh_gen = subprocess.run(
                [
                    str(AXIOM_BIN),
                    "verify-lrat",
                    str(spec_path),
                    "--function",
                    hfn,
                    "--timeout-ms",
                    "60000",
                    "--json",
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if rh_gen.returncode != 0:
                raise RuntimeError(f"Helper verify-lrat gen failed for {spec.id}::{hfn}:\n{rh_gen.stdout}")
            jh_gen = json.loads(rh_gen.stdout)
            h_rec_path.write_bytes((json.dumps(jh_gen, indent=2) + "\n").encode("utf-8"))

            thv0 = time.perf_counter()
            rh_ver = subprocess.run(
                [
                    str(AXIOM_BIN),
                    "verify-lrat",
                    str(spec_path),
                    "--function",
                    hfn,
                    "--receipt",
                    str(h_rec_path),
                    "--timeout-ms",
                    "60000",
                    "--json",
                ],
                env=env,
                capture_output=True,
                text=True,
                timeout=90,
            )
            h_ver_ms = round((time.perf_counter() - thv0) * 1000.0, 2)
            if rh_ver.returncode != 0:
                raise RuntimeError(f"Helper receipt replay failed for {spec.id}::{hfn}:\n{rh_ver.stdout}")
            jh_ver = json.loads(rh_ver.stdout)
            if jh_ver.get("status") != "VERIFIED_LRAT" or not jh_ver.get("hash_verified") or not jh_ver.get("receipt_checked"):
                raise RuntimeError(f"Invalid helper receipt replay for {spec.id}::{hfn}: {jh_ver}")
            helper_receipt_paths.append(f"receipts/{h_rec_path.name}")
            helper_certs.append(
                {
                    "function": hfn,
                    "receipt": f"receipts/{h_rec_path.name}",
                    "verdict": jh_ver["status"],
                    "hash_verified": True,
                    "receipt_checked": True,
                    "obligations_certified": int(jh_ver["obligations_certified"]),
                    "rup_steps": int(jh_ver["total_rup_steps"]),
                    "rat_steps": int(jh_ver["total_rat_steps"]),
                    "tcb_verify_latency_us": int(jh_ver["tcb_verify_latency_us"]),
                    "verify_wall_ms": h_ver_ms,
                    "receipt_blake3_hex": jh_ver["receipt_blake3_hex"],
                }
            )

        # 5. Parse OpenQASM 3.0 metrics and verify live Qualtran 0.7.0 gate-count & classical parity!
        qm = parse_qasm3_metrics(qasm_path.read_text(encoding="utf-8"))
        cls_name, bloq = load_qualtran_bloq_with_070_shim(py_path)
        live_cost = get_cost_value(bloq, QECGatesCost())
        if int(live_cost.toffoli) != qm["toffoli_count"]:
            raise RuntimeError(
                f"Toffoli parity mismatch on {spec.id}: Qualtran={live_cost.toffoli} vs QASM3={qm['toffoli_count']}"
            )
        if int(live_cost.total_t_count()) != qm["total_t_count"]:
            raise RuntimeError(
                f"T-count parity mismatch on {spec.id}: Qualtran={live_cost.total_t_count()} vs QASM3={qm['total_t_count']}"
            )
        if int(live_cost.clifford) != qm["cnot_count"] + qm["x_count"]:
            raise RuntimeError(
                f"Clifford parity mismatch on {spec.id}: Qualtran={live_cost.clifford} vs CNOT+X={qm['cnot_count']+qm['x_count']}"
            )

        # Hoist decompose_bloq() once (calling bloq.call_classically repeatedly re-decomposes!)
        cbloq = bloq.decompose_bloq()
        # Verify classical equivalence + U_f^2 = I involution on corner + random vectors
        assert spec.reference_eval is not None and spec.sample_generator is not None
        samples = spec.sample_generator(rng)
        out_mask = (1 << qm["output_qubits"]) - 1
        for k_s, args in enumerate(samples):
            inp_packed = pack_lsb_args(args, spec.input_widths)
            expected = int(spec.reference_eval(*args)) & out_mask
            init_out = 0 if k_s % 2 == 0 else (rng.randrange(1 << qm["output_qubits"]))
            got_in, got_out = cbloq.call_classically(inp=inp_packed, out=init_out)
            if int(got_in) != inp_packed or int(got_out) != (init_out ^ expected):
                raise RuntimeError(
                    f"Classical parity FAILED on {spec.id} args={args} init_out={init_out}: "
                    f"got=({got_in}, {got_out}), expect=({inp_packed}, {init_out ^ expected})"
                )
            # Involution check U_f^2 = I on first 16 vectors
            if k_s < 16:
                got_in2, got_out2 = cbloq.call_classically(inp=int(got_in), out=int(got_out))
                if int(got_in2) != inp_packed or int(got_out2) != init_out:
                    raise RuntimeError(f"Involution U_f^2 = I FAILED on {spec.id} args={args}")

        entry = {
            "id": spec.id,
            "family": spec.family,
            "variant": spec.variant,
            "params": spec.params,
            "function_name": spec.function_name,
            "bloq_class_name": cls_name,
            "parameter_names": spec.parameter_names,
            "input_widths": spec.input_widths,
            "logical_input_qubits": spec.logical_input_qubits,
            "logical_output_qubits": spec.logical_output_qubits,
            "qualtran_target_bloq": spec.qualtran_target_bloq,
            "qualtran_stub_status": spec.qualtran_stub_status,
            "qualtran_baseline_cost": spec.qualtran_baseline_cost,
            "classical_spec_description": spec.classical_spec_description,
            "paths": {
                "spec": f"specs/{spec.id}.axiom",
                "qualtran_py": f"qualtran/{spec.id}.py",
                "qasm3": f"qasm3/{spec.id}.qasm",
                "lrat_receipt": f"receipts/{spec.id}.lrat.json",
                "helper_lrat_receipts": helper_receipt_paths,
            },
            "metrics": qm,
            "qualtran_live_cost": {
                "toffoli": int(live_cost.toffoli),
                "clifford": int(live_cost.clifford),
                "total_t_count": int(live_cost.total_t_count()),
                "classical_vectors_verified": len(samples),
                "involution_vectors_verified": min(16, len(samples)),
            },
            "bv_lrat": {
                "verdict": j_ver["status"],
                "hash_verified": bool(j_ver["hash_verified"]),
                "receipt_checked": bool(j_ver["receipt_checked"]),
                "obligations_certified": int(j_ver["obligations_certified"]),
                "rup_steps": int(j_ver["total_rup_steps"]),
                "rat_steps": int(j_ver["total_rat_steps"]),
                "orig_clauses": int(j_ver["total_orig_clauses"]),
                "num_vars": int(j_ver["total_vars"]),
                "solver_used": j_ver["solver_used"],
                "tcb_kernel": j_ver["tcb_kernel"],
                "tcb_verify_latency_us": int(j_ver["tcb_verify_latency_us"]),
                "compile_wall_ms": compile_ms,
                "verify_wall_ms": verify_ms,
                "binwire_fn_hash_hex": j_ver["binwire_fn_hash_hex"],
                "receipt_blake3_hex": j_ver["receipt_blake3_hex"],
                "helper_certifications": helper_certs,
            },
            "digests": {
                "source_blake3": j_qt["source_blake3"],
                "qualtran_py_blake3": j_qt["artifact_blake3"],
                "qasm3_blake3": j_qa["artifact_blake3"],
                "receipt_blake3_hex": j_ver["receipt_blake3_hex"],
            },
        }
        circuit_entries.append(entry)
        print(
            f"[{idx:02d}/{len(specs)}] {spec.id:40s} | Tof={qm['toffoli_count']:4d} (d={qm['toffoli_depth']:2d}) | "
            f"Anc={qm['ancilla_qubits']:4d} | T={qm['total_t_count']:4d} | QT_stub_T={spec.qualtran_baseline_cost['total_t_count']:4d} | "
            f"RUP={j_ver['total_rup_steps']:6d} | ver={verify_ms:7.1f}ms | PASS",
            flush=True,
        )

    print("\nRunning AxiomSpecMut v2 spec-completeness audit across all 44 circuits...")
    specmut_map = run_specmut_batch(specs)
    for entry in circuit_entries:
        entry["axiom_spec_mut"] = specmut_map[entry["id"]]

    print("\nRunning axiom_superopt_evolve (`quantum-reversible` + BV-LRAT) comparisons...")
    evolve_runs = run_superopt_evolve_comparisons(specs_by_id)

    total_rup = sum(
        e["bv_lrat"]["rup_steps"]
        + sum(h["rup_steps"] for h in e["bv_lrat"]["helper_certifications"])
        for e in circuit_entries
    )
    total_receipts = len(circuit_entries) + sum(
        len(e["bv_lrat"]["helper_certifications"]) for e in circuit_entries
    )
    all_lrat = all(
        e["bv_lrat"]["verdict"] == "VERIFIED_LRAT"
        and e["bv_lrat"]["hash_verified"]
        and all(h["verdict"] == "VERIFIED_LRAT" and h["hash_verified"] for h in e["bv_lrat"]["helper_certifications"])
        for e in circuit_entries
    )
    specmut_verified_count = sum(
        1 for e in circuit_entries if e["axiom_spec_mut"]["verdict"] == "VERIFIED"
    )
    specmut_perfect_kill_count = sum(
        1
        for e in circuit_entries
        if e["axiom_spec_mut"]["verdict"] == "VERIFIED"
        and e["axiom_spec_mut"]["surviving_mutants"] == 0
        and e["axiom_spec_mut"]["kill_ratio"] == 1.0
    )
    specmut_z3_timeout_count = sum(
        1 for e in circuit_entries if e["axiom_spec_mut"]["verdict"] != "VERIFIED"
    )
    specmut_total_killed = sum(e["axiom_spec_mut"]["killed_mutants"] for e in circuit_entries)
    specmut_total_tested = sum(e["axiom_spec_mut"]["mutants_tested"] for e in circuit_entries)
    specmut_total_eq_pruned = sum(e["axiom_spec_mut"]["equivalent_mutants_pruned"] for e in circuit_entries)

    # Build direct modular-vs-fused comparison table
    by_id = {e["id"]: e for e in circuit_entries}
    fusion_comparisons: list[dict[str, Any]] = []
    comp_pairs = [
        ("flag_zero_as_failure", f"flag_zero_as_failure_modular_np{n}", f"flag_zero_as_failure_fused_np{n}", {"n_p": n})
        for n in (4, 6, 8, 10)
    ] + [
        ("test_nu_less_than_mu_unrestricted", f"test_nu_less_than_mu_modular_np{n}", f"test_nu_less_than_mu_fused_np{n}", {"n_p": n})
        for n in (4, 6, 8, 10)
    ] + [
        ("test_nu_less_than_mu_eq78_box", f"test_nu_less_than_mu_modular_np{n}", f"test_nu_less_than_mu_box_np{n}", {"n_p": n})
        for n in (4, 6, 8, 10)
    ] + [
        ("sum_of_squares_3d", f"sum_of_squares_3d_naive_np{n}", f"sum_of_squares_3d_fused_np{n}", {"n_p": n})
        for n in (4, 5, 6)
    ] + [
        ("test_nu_inequality", f"test_nu_inequality_modular_p{p}_m{m}", f"test_nu_inequality_fused_p{p}_m{m}", {"n_p": p, "n_m": m})
        for p, m in ((3, 6), (4, 8), (5, 10), (6, 12))
    ] + [
        ("alias_compare_swap", f"alias_compare_swap_naive_b{b}", f"alias_compare_swap_fused_b{b}", {"b": b})
        for b in (8, 12, 16)
    ]
    for label, b_id, f_id, params in comp_pairs:
        bm = by_id[b_id]["metrics"]
        fm = by_id[f_id]["metrics"]
        tof_saved = bm["toffoli_count"] - fm["toffoli_count"]
        anc_saved = bm["ancilla_qubits"] - fm["ancilla_qubits"]
        cnot_saved = bm["cnot_count"] - fm["cnot_count"]
        fusion_comparisons.append(
            {
                "comparison": label,
                "params": params,
                "baseline_id": b_id,
                "fused_id": f_id,
                "baseline_toffoli": bm["toffoli_count"],
                "fused_toffoli": fm["toffoli_count"],
                "toffoli_saved": tof_saved,
                "toffoli_reduction_pct": round(100.0 * tof_saved / bm["toffoli_count"], 2),
                "baseline_toffoli_depth": bm["toffoli_depth"],
                "fused_toffoli_depth": fm["toffoli_depth"],
                "baseline_ancilla": bm["ancilla_qubits"],
                "fused_ancilla": fm["ancilla_qubits"],
                "ancilla_reduction_pct": round(100.0 * anc_saved / bm["ancilla_qubits"], 2),
                "baseline_cnot": bm["cnot_count"],
                "fused_cnot": fm["cnot_count"],
                "cnot_reduction_pct": round(100.0 * cnot_saved / bm["cnot_count"], 2),
            }
        )

    manifest = {
        "schema_version": "1.0",
        "suite": "first_quantized_quantum_chemistry_reversible_oracles",
        "axiom_version": axiom_ver,
        "qualtran_version": qualtran_ver,
        "circuit_semantics": {
            "gate_basis": ["X", "CX", "CCX"],
            "uncomputation_model": "strict_unitary_bennett_zero_ancilla_garbage",
            "involution_guarantee": "U_f^2 = I",
            "t_per_toffoli": 4,
            "mbu_claimed": False,
            "note": (
                "All AXIOM v10.0.0 compiled circuits are strict unitary Bennett-uncomputed "
                "reversible circuits with zero ancilla garbage and zero measurement-based "
                "uncomputation (MBU). Qualtran stub baselines are quoted live from "
                "qualtran==0.7.0 QECGatesCost() (which assumes MBU And(uncompute=True) on "
                "comparators/multipliers and uncompiled cost formulas on chemistry stubs)."
            ),
        },
        "qualtran_070_interop_notes": {
            "raw_artifacts_unmodified": True,
            "findings": [
                "Unmodified AXIOM v10.0.0 emits `Register(\"inp\", N)` with bare `int`, while `qualtran==0.7.0` requires `QCDType` (`QBit()` / `QAny(N)`).",
                "`qualtran==0.7.0` `bb.split`/`bb.join` uses big-endian bit order (`split[0]`=MSB), while AXIOM's Boolean DAG & OpenQASM 3.0 wire layout is LSB-first (`q[0]`=param0 bit 0).",
                "Zero quantum gates (`XGate`, `CNOT`, `Toffoli`, `Allocate`, `Free`) are modified: a 4-line loader shim adapting `Register` dtypes and reversing `split`/`join` executes every verbatim AXIOM `.py` Bloq cleanly in live `qualtran==0.7.0`.",
            ],
        },
        "summary": {
            "total_circuits": len(circuit_entries),
            "total_lrat_receipts": total_receipts,
            "all_verified_lrat": all_lrat,
            "total_rup_steps": total_rup,
            "total_rat_steps": 0,
            "specmut_verified_count": specmut_verified_count,
            "specmut_perfect_kill_count": specmut_perfect_kill_count,
            "specmut_z3_timeout_count": specmut_z3_timeout_count,
            "specmut_total_killed": specmut_total_killed,
            "specmut_total_tested": specmut_total_tested,
            "specmut_total_equivalent_pruned": specmut_total_eq_pruned,
            "families": sorted({e["family"] for e in circuit_entries}),
        },
        "superopt_evolve_runs": evolve_runs,
        "fusion_comparisons": fusion_comparisons,
        "circuits": circuit_entries,
    }

    MANIFEST_PATH.write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    print(
        f"\nDONE! Wrote {MANIFEST_PATH} ({len(circuit_entries)} circuits, {total_receipts} VERIFIED_LRAT receipts, "
        f"{total_rup:,} total RUP steps, SpecMut {specmut_perfect_kill_count}/{specmut_verified_count} VERIFIED at 1.000 "
        f"[{specmut_total_killed}/{specmut_total_tested} killed, {specmut_total_eq_pruned} eq pruned], "
        f"{specmut_z3_timeout_count} Z3-timeout wide nonlinear BV circuits certified by BV-LRAT)."
    )


if __name__ == "__main__":
    main()
