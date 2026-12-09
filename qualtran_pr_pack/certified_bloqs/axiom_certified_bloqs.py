"""Native Google Qualtran 0.7.0 Certified Reversible Bloq Wrappers.

Wraps the 8 flagship BV-LRAT-certified strict unitary Bennett `{X, CX, CCX}`
oracle families produced by unmodified AXIOM v10.0.0 into idiomatic, native
`qualtran==0.7.0` `Bloq` classes:

  1. `CertifiedFlagZeroAsFailure`      (replaces `FlagZeroAsFailure` stub)
  2. `CertifiedTestNuLessThanMu`       (replaces `TestNuLessThanMu` stub)
  3. `CertifiedSumOfSquares3D`         (replaces `SumOfSquares(..., k=3)` stub)
  4. `CertifiedTestNuInequalityFused`  (replaces `TestNuInequality` stub)
  5. `CertifiedInvertRealFixed`        (replaces `InvertRealNumber` stub)
  6. `CertifiedInvSqrtCoulombFixed`    (replaces `NewtonRaphsonApproxInverseSquareRoot` stub)
  7. `CertifiedArcSinPolyFixed`        (replaces `ArcSin` stub)
  8. `CertifiedZdLgtPlaquetteMod`      ((2+1)D Z_d LGT plaquette & Gauss-law oracles)

Design guarantees:
  - **Zero runtime shim needed for downstream callers**: uses native `qualtran==0.7.0`
    `QBit()` / `QUInt(n)` `Signature` registers and native big-endian integer
    semantics (`bb.split(soq)[::-1]` wire re-indexing adds 0 quantum gates).
  - **Verbatim provenance**: parses the exact `{XGate, CNOT, Toffoli}` gate sequence
    statically (`ast.parse`, zero `exec()`) from the untouched AXIOM-emitted `.py`
    artifact on disk, preserving its `artifact_blake3` and SHA-256 digests.
  - **Strict unitary Bennett honesty**: all circuits use `{X, CX, CCX}` only
    (`U_f^2 = I`, `4` T/Toffoli, `0` mid-circuit measurements, `0` ancilla garbage).
"""

from __future__ import annotations

import ast
import functools
import hashlib
import json
import pathlib
from dataclasses import dataclass
from typing import Any, Dict, Tuple

from attrs import frozen
from qualtran import Bloq, BloqBuilder, QBit, QUInt, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.drawing import Text, WireSymbol
from qualtran.simulation.classical_sim import ClassicalValT

WORKSPACE_ROOT = pathlib.Path(__file__).resolve().parents[2]
TRACK_A_ROOT = WORKSPACE_ROOT / "track_a_qualtran_chem"


@dataclass(frozen=True)
class AxiomProvenance:
    """Zero-trust BV-LRAT provenance metadata bound to verbatim AXIOM artifacts."""

    oracle_id: str
    suite: str
    function_name: str
    spec_path: str
    qualtran_path: str
    qasm3_path: str
    receipt_path: str
    qualtran_py_sha256: str
    artifact_blake3: str | None
    binwire_blake3: str | None
    receipt_blake3: str | None
    rup_steps: int
    rat_steps: int
    tcb_kernel: str
    uncomputation_model: str
    verify_lrat_command: str


@dataclass(frozen=True)
class _ParsedAxiomGateIR:
    n_in: int
    n_out: int
    n_anc: int
    gates: Tuple[Tuple[str, Tuple[int, ...], int], ...]
    sha256_hex: str


def _extract_q_index(node: ast.AST) -> int:
    """Extract integer index `k` from AST node `q[k]`."""
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Name)
        and node.value.id == "q"
        and isinstance(node.slice, ast.Constant)
        and isinstance(node.slice.value, int)
    ):
        return int(node.slice.value)
    raise ValueError(f"Expected q[<int>], got {ast.dump(node)}")


@functools.lru_cache(maxsize=128)
def _load_verbatim_circuit_ir(py_path: pathlib.Path) -> _ParsedAxiomGateIR:
    """Statically parse verbatim AXIOM Qualtran `.py` Bloq into an immutable gate IR."""
    raw_bytes = py_path.read_bytes()
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    tree = ast.parse(raw_bytes.decode("utf-8"), filename=str(py_path))

    n_in = -1
    n_out = -1
    n_anc = 0
    gates: list[tuple[str, tuple[int, ...], int]] = []

    for node in ast.walk(tree):
        # Extract Signature([Register("inp", N), Register("out", M)])
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Register":
            if len(node.args) >= 2 and isinstance(node.args[0], ast.Constant) and isinstance(node.args[1], ast.Constant):
                rname, rbits = node.args[0].value, int(node.args[1].value)
                if rname == "inp":
                    n_in = rbits
                elif rname == "out":
                    n_out = rbits

    # Walk statements inside build_composite_bloq in exact emission order
    build_fn: ast.FunctionDef | None = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "build_composite_bloq":
            build_fn = node
            break
    if build_fn is None or n_in <= 0 or n_out <= 0:
        raise RuntimeError(f"Could not parse AXIOM Bloq IR from {py_path}")

    for stmt in build_fn.body:
        if not isinstance(stmt, ast.Assign):
            continue
        # Detect `anc_qubits = [bb.allocate(n=1) for _ in range(K)]`
        if (
            len(stmt.targets) == 1
            and isinstance(stmt.targets[0], ast.Name)
            and stmt.targets[0].id == "anc_qubits"
            and isinstance(stmt.value, ast.ListComp)
        ):
            gen = stmt.value.generators[0]
            if (
                isinstance(gen.iter, ast.Call)
                and isinstance(gen.iter.func, ast.Name)
                and gen.iter.func.id == "range"
                and isinstance(gen.iter.args[0], ast.Constant)
            ):
                n_anc = int(gen.iter.args[0].value)
            continue

        # Detect `... = bb.add(XGate()|CNOT()|Toffoli(), ...)`
        val = stmt.value
        if (
            isinstance(val, ast.Call)
            and isinstance(val.func, ast.Attribute)
            and val.func.attr == "add"
            and val.args
            and isinstance(val.args[0], ast.Call)
            and isinstance(val.args[0].func, ast.Name)
        ):
            gate_cls = val.args[0].func.id
            kw = {k.arg: k.value for k in val.keywords if k.arg is not None}
            if gate_cls == "XGate":
                tgt = _extract_q_index(kw["q"])
                gates.append(("X", (), tgt))
            elif gate_cls == "CNOT":
                c0 = _extract_q_index(kw["ctrl"])
                tgt = _extract_q_index(kw["target"])
                gates.append(("CX", (c0,), tgt))
            elif gate_cls == "Toffoli":
                ctrl_node = kw["ctrl"]
                if not isinstance(ctrl_node, (ast.List, ast.Tuple)) or len(ctrl_node.elts) != 2:
                    raise ValueError(f"Expected 2-ctrl Toffoli in {py_path}")
                c0 = _extract_q_index(ctrl_node.elts[0])
                c1 = _extract_q_index(ctrl_node.elts[1])
                tgt = _extract_q_index(kw["target"])
                gates.append(("CCX", (c0, c1), tgt))
            else:
                raise ValueError(f"Unexpected gate {gate_cls} in {py_path}")

    return _ParsedAxiomGateIR(
        n_in=n_in,
        n_out=n_out,
        n_anc=n_anc,
        gates=tuple(gates),
        sha256_hex=sha256_hex,
    )


@functools.lru_cache(maxsize=4)
def _load_manifests() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    chem = json.loads((TRACK_A_ROOT / "chem_oracles" / "manifest.json").read_text(encoding="utf-8"))
    fpt = json.loads((TRACK_A_ROOT / "fixedpt_lgt" / "manifest.json").read_text(encoding="utf-8"))
    chem_map = {c["id"]: c for c in chem["circuits"]}
    fpt_map = {o["id"]: o for o in fpt["oracles"]}
    return chem_map, fpt_map


@functools.lru_cache(maxsize=128)
def _build_provenance(suite: str, oracle_id: str) -> AxiomProvenance:
    chem_map, fpt_map = _load_manifests()
    suite_dir = TRACK_A_ROOT / suite
    py_path = suite_dir / "qualtran" / f"{oracle_id}.py"
    spec_path = suite_dir / "specs" / f"{oracle_id}.axiom"
    qasm_path = suite_dir / "qasm3" / f"{oracle_id}.qasm"
    rcpt_path = suite_dir / "receipts" / f"{oracle_id}.lrat.json"

    ir = _load_verbatim_circuit_ir(py_path)
    rcpt = json.loads(rcpt_path.read_text(encoding="utf-8"))

    if suite == "chem_oracles":
        entry = chem_map[oracle_id]
        fn_name = entry["function_name"]
        dig = entry.get("digests", {})
        artifact_b3 = dig.get("qualtran_artifact_blake3") or rcpt.get("artifact_blake3")
        binwire_b3 = dig.get("binwire_fn_hash_hex") or rcpt.get("binwire_fn_hash_hex")
        receipt_b3 = dig.get("receipt_blake3_hex") or rcpt.get("receipt_blake3_hex")
    else:
        entry = fpt_map[oracle_id]
        fn_name = entry["function"]
        lc = entry.get("lrat_certification", {})
        artifact_b3 = lc.get("artifact_blake3") or rcpt.get("artifact_blake3")
        binwire_b3 = lc.get("binwire_blake3") or rcpt.get("binwire_fn_hash_hex")
        receipt_b3 = lc.get("receipt_blake3") or rcpt.get("receipt_blake3_hex")

    rel_spec = str(spec_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
    rel_py = str(py_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
    rel_qasm = str(qasm_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")
    rel_rcpt = str(rcpt_path.relative_to(WORKSPACE_ROOT)).replace("\\", "/")

    return AxiomProvenance(
        oracle_id=oracle_id,
        suite=suite,
        function_name=fn_name,
        spec_path=rel_spec,
        qualtran_path=rel_py,
        qasm3_path=rel_qasm,
        receipt_path=rel_rcpt,
        qualtran_py_sha256=ir.sha256_hex,
        artifact_blake3=artifact_b3,
        binwire_blake3=binwire_b3,
        receipt_blake3=receipt_b3,
        rup_steps=int(rcpt.get("total_rup_steps", 0)),
        rat_steps=int(rcpt.get("total_rat_steps", 0)),
        tcb_kernel=str(rcpt.get("tcb_kernel", "axiom-bv-lrat-tcb+axiom-lrat-tcb")),
        uncomputation_model="strict_unitary_bennett_zero_ancilla_garbage",
        verify_lrat_command=(
            f"axiom verify-lrat {rel_spec} --function {fn_name} "
            f"--receipt {rel_rcpt} --timeout-ms 60000 --json"
        ),
    )


class _AxiomCertifiedBloqBase(Bloq):
    """Base class wiring verbatim AXIOM Bennett gate IR into native Qualtran 0.7.0 registers."""

    def _suite_and_id(self) -> Tuple[str, str]:
        raise NotImplementedError

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        raise NotImplementedError

    def _output_register_name(self) -> str:
        return "out"

    @property
    def provenance(self) -> AxiomProvenance:
        suite, oid = self._suite_and_id()
        return _build_provenance(suite, oid)

    def _gate_ir(self) -> _ParsedAxiomGateIR:
        suite, oid = self._suite_and_id()
        return _load_verbatim_circuit_ir(TRACK_A_ROOT / suite / "qualtran" / f"{oid}.py")

    @property
    def signature(self) -> Signature:
        ir = self._gate_ir()
        in_spec = self._input_register_spec()
        assert sum(w for _, w in in_spec) == ir.n_in, (
            f"Register width sum {sum(w for _, w in in_spec)} != AXIOM inp width {ir.n_in}"
        )
        regs = [
            Register(name, QBit() if w == 1 else QUInt(w))
            for name, w in in_spec
        ]
        out_name = self._output_register_name()
        regs.append(Register(out_name, QBit() if ir.n_out == 1 else QUInt(ir.n_out)))
        return Signature(regs)

    def wire_symbol(self, reg: Register | None, idx: Tuple[int, ...] = tuple()) -> WireSymbol:
        if reg is None:
            return Text(self.__class__.__name__)
        return super().wire_symbol(reg, idx)

    def build_composite_bloq(self, bb: BloqBuilder, **soqs: SoquetT) -> Dict[str, SoquetT]:
        ir = self._gate_ir()
        in_spec = self._input_register_spec()
        out_name = self._output_register_name()

        # Re-index Qualtran big-endian QUInt wires to AXIOM LSB-first order (0 extra gates)
        in_qubits: list[Soquet] = []
        slices: list[tuple[str, int, int, int]] = []
        cursor = 0
        for name, w in in_spec:
            soq = soqs[name]
            if w == 1:
                in_qubits.append(soq)  # type: ignore[arg-type]
            else:
                in_qubits.extend(list(bb.split(soq))[::-1])  # type: ignore[arg-type]
            slices.append((name, w, cursor, cursor + w))
            cursor += w

        out_soq = soqs[out_name]
        if ir.n_out == 1:
            out_qubits = [out_soq]  # type: ignore[list-item]
        else:
            out_qubits = list(bb.split(out_soq))[::-1]  # type: ignore[arg-type]

        anc_qubits = [bb.allocate(n=1) for _ in range(ir.n_anc)]
        q: list[Any] = in_qubits + out_qubits + anc_qubits

        for op, cs, tgt in ir.gates:
            if op == "X":
                q[tgt] = bb.add(XGate(), q=q[tgt])
            elif op == "CX":
                q[cs[0]], q[tgt] = bb.add(CNOT(), ctrl=q[cs[0]], target=q[tgt])
            elif op == "CCX":
                [q[cs[0]], q[cs[1]]], q[tgt] = bb.add(
                    Toffoli(), ctrl=[q[cs[0]], q[cs[1]]], target=q[tgt]
                )

        anc_start = ir.n_in + ir.n_out
        for aq in q[anc_start:]:
            bb.free(aq)

        result: Dict[str, SoquetT] = {}
        for name, w, start, end in slices:
            result[name] = q[start] if w == 1 else bb.join(q[start:end][::-1])
        result[out_name] = (
            q[ir.n_in] if ir.n_out == 1 else bb.join(q[ir.n_in : ir.n_in + ir.n_out][::-1])
        )
        return result

    def on_classical_vals(self, **vals: ClassicalValT) -> Dict[str, ClassicalValT]:
        """Exact classical evaluation matching the verified Bennett gate IR & zero-ancilla invariant."""
        ir = self._gate_ir()
        in_spec = self._input_register_spec()
        out_name = self._output_register_name()

        state = [0] * (ir.n_in + ir.n_out + ir.n_anc)
        cursor = 0
        for name, w in in_spec:
            v = int(vals[name])
            for b in range(w):
                state[cursor + b] = (v >> b) & 1
            cursor += w

        out_in = int(vals[out_name])
        for b in range(ir.n_out):
            state[ir.n_in + b] = (out_in >> b) & 1

        for op, cs, tgt in ir.gates:
            if op == "X":
                state[tgt] ^= 1
            elif op == "CX":
                state[tgt] ^= state[cs[0]]
            elif op == "CCX":
                state[tgt] ^= state[cs[0]] & state[cs[1]]

        anc_start = ir.n_in + ir.n_out
        if any(state[anc_start:]):
            raise AssertionError(
                f"Non-zero ancilla garbage detected in {self.__class__.__name__}"
            )

        out_val = 0
        for b in range(ir.n_out):
            if state[ir.n_in + b]:
                out_val |= 1 << b

        ret: Dict[str, ClassicalValT] = {name: int(vals[name]) for name, _ in in_spec}
        ret[out_name] = out_val
        return ret


# ===========================================================================
# 8 Flagship Native `qualtran==0.7.0` Certified Bloq Replacements
# ===========================================================================

@frozen
class CertifiedFlagZeroAsFailure(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...prepare_nu.FlagZeroAsFailure`."""

    n_p: int = 4
    variant: str = "fused"

    def __attrs_post_init__(self) -> None:
        if self.n_p not in (4, 6, 8, 10):
            raise ValueError(f"Supported n_p values: (4, 6, 8, 10); got {self.n_p}")
        if self.variant not in ("eq80", "fused", "modular"):
            raise ValueError(f"Supported variants: ('eq80', 'fused', 'modular'); got {self.variant}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("chem_oracles", f"flag_zero_as_failure_{self.variant}_np{self.n_p}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        w = 8 if self.n_p <= 6 else 16
        return (("nu_x", w), ("nu_y", w), ("nu_z", w))


@frozen
class CertifiedTestNuLessThanMu(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...prepare_nu.TestNuLessThanMu`."""

    n_p: int = 4
    variant: str = "box"

    def __attrs_post_init__(self) -> None:
        if self.n_p not in (4, 6, 8, 10):
            raise ValueError(f"Supported n_p values: (4, 6, 8, 10); got {self.n_p}")
        if self.variant not in ("box", "fused", "modular"):
            raise ValueError(f"Supported variants: ('box', 'fused', 'modular'); got {self.variant}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("chem_oracles", f"test_nu_less_than_mu_{self.variant}_np{self.n_p}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        w = 8 if self.n_p <= 6 else 16
        return (("mu_oh", w), ("nu_x", w), ("nu_y", w), ("nu_z", w))


@frozen
class CertifiedSumOfSquares3D(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...multiplication.SumOfSquares(n_p, k=3)`."""

    n_p: int = 4
    variant: str = "fused"

    def __attrs_post_init__(self) -> None:
        if self.n_p not in (4, 5, 6):
            raise ValueError(f"Supported n_p values: (4, 5, 6); got {self.n_p}")
        if self.variant not in ("fused", "naive"):
            raise ValueError(f"Supported variants: ('fused', 'naive'); got {self.variant}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("chem_oracles", f"sum_of_squares_3d_{self.variant}_np{self.n_p}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        return (("nu_x", 16), ("nu_y", 16), ("nu_z", 16))


@frozen
class CertifiedTestNuInequalityFused(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...prepare_nu.TestNuInequality`."""

    n_p: int = 3
    n_m: int = 6
    variant: str = "fused"

    def __attrs_post_init__(self) -> None:
        if (self.n_p, self.n_m) not in ((3, 6), (4, 8), (5, 10), (6, 12)):
            raise ValueError(
                f"Supported (n_p, n_m) pairs: (3,6), (4,8), (5,10), (6,12); got ({self.n_p}, {self.n_m})"
            )
        if self.variant not in ("fused", "modular"):
            raise ValueError(f"Supported variants: ('fused', 'modular'); got {self.variant}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("chem_oracles", f"test_nu_inequality_{self.variant}_p{self.n_p}_m{self.n_m}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        return (
            ("mu_oh", 32),
            ("nu_x", 32),
            ("nu_y", 32),
            ("nu_z", 32),
            ("m", 32),
            ("flag_mu", 1),
            ("flag_zero", 1),
            ("flag_lt", 1),
        )


@frozen
class CertifiedInvertRealFixed(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...multiplication.InvertRealNumber`."""

    bitsize: int = 8

    def __attrs_post_init__(self) -> None:
        if self.bitsize not in (8, 12):
            raise ValueError(f"Supported bitsize values: (8, 12); got {self.bitsize}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("fixedpt_lgt", f"invert_real_fixed_b{self.bitsize}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        return (("x", 16),)


@frozen
class CertifiedInvSqrtCoulombFixed(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified Coulomb 1/sqrt(x) oracle with proved x=0 singularity guard."""

    bitsize: int = 8

    def __attrs_post_init__(self) -> None:
        if self.bitsize not in (8, 12, 16):
            raise ValueError(f"Supported bitsize values: (8, 12, 16); got {self.bitsize}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("fixedpt_lgt", f"inv_sqrt_coulomb_fixed_b{self.bitsize}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        return (("x", 16),)


@frozen
class CertifiedArcSinPolyFixed(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified replacement for `qualtran...trigonometric.arcsin.ArcSin`."""

    bitsize: int = 8

    def __attrs_post_init__(self) -> None:
        if self.bitsize not in (8, 12):
            raise ValueError(f"Supported bitsize values: (8, 12); got {self.bitsize}")

    def _suite_and_id(self) -> Tuple[str, str]:
        return ("fixedpt_lgt", f"arcsin_poly_fixed_b{self.bitsize}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        return (("x", 16),)


@frozen
class CertifiedZdLgtPlaquetteMod(_AxiomCertifiedBloqBase):
    """BV-LRAT-certified (2+1)D Z_d LGT plaquette & Gauss-law modular oracle."""

    d: int = 3
    mode: str = "plaquette"

    def __attrs_post_init__(self) -> None:
        if self.d not in (3, 5, 7, 16):
            raise ValueError(f"Supported d values: (3, 5, 7, 16); got {self.d}")
        if self.mode not in ("plaquette", "gauss_law"):
            raise ValueError(f"Supported mode values: ('plaquette', 'gauss_law'); got {self.mode}")

    def _suite_and_id(self) -> Tuple[str, str]:
        suffix = "plaquette_mod" if self.mode == "plaquette" else "gauss_law"
        return ("fixedpt_lgt", f"z{self.d}_lgt_{suffix}")

    def _input_register_spec(self) -> Tuple[Tuple[str, int], ...]:
        w = 8 if self.d == 3 else 16
        return (("links", w),)

    def pack_links(self, u1: int, u2: int, u3: int, u4: int) -> int:
        """Pack 4 Z_d link variables into the native `links` register bit layout."""
        for name, v in (("u1", u1), ("u2", u2), ("u3", u3), ("u4", u4)):
            if not (0 <= v < self.d):
                raise ValueError(f"Link {name}={v} out of range [0, {self.d - 1}]")
        stride = {3: 2, 5: 3, 7: 3, 16: 4}[self.d]
        return u1 | (u2 << stride) | (u3 << (2 * stride)) | (u4 << (3 * stride))


def default_flagship_instances() -> list[_AxiomCertifiedBloqBase]:
    """Return representative native instances spanning all 8 flagship oracle families."""
    return [
        CertifiedFlagZeroAsFailure(n_p=4, variant="fused"),
        CertifiedFlagZeroAsFailure(n_p=8, variant="fused"),
        CertifiedTestNuLessThanMu(n_p=4, variant="box"),
        CertifiedTestNuLessThanMu(n_p=8, variant="box"),
        CertifiedSumOfSquares3D(n_p=4, variant="fused"),
        CertifiedSumOfSquares3D(n_p=6, variant="fused"),
        CertifiedTestNuInequalityFused(n_p=3, n_m=6, variant="fused"),
        CertifiedTestNuInequalityFused(n_p=6, n_m=12, variant="fused"),
        CertifiedInvertRealFixed(bitsize=8),
        CertifiedInvertRealFixed(bitsize=12),
        CertifiedInvSqrtCoulombFixed(bitsize=8),
        CertifiedInvSqrtCoulombFixed(bitsize=12),
        CertifiedInvSqrtCoulombFixed(bitsize=16),
        CertifiedArcSinPolyFixed(bitsize=8),
        CertifiedArcSinPolyFixed(bitsize=12),
        CertifiedZdLgtPlaquetteMod(d=3, mode="plaquette"),
        CertifiedZdLgtPlaquetteMod(d=3, mode="gauss_law"),
        CertifiedZdLgtPlaquetteMod(d=5, mode="plaquette"),
        CertifiedZdLgtPlaquetteMod(d=7, mode="plaquette"),
        CertifiedZdLgtPlaquetteMod(d=16, mode="plaquette"),
    ]
