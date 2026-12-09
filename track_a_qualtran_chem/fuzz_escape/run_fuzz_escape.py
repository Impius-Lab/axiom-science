"""kickmix Fuzz-Escape Soundness Benchmark (arXiv:2610.23832 vs AXIOM v10.0.0).

Compares uniform random fuzz testing at 10^4, 10^5, and 10^6 shots (20 seeded
trials per budget, vectorized in NumPy) against AXIOM v10.0.0 deterministic
formal verification (`axiom_inspect_obligations`, `axiom_multi_attempt`,
`axiom verify-lrat`, and live Cirq/Qualtran structural involution & zero-ancilla
checks) across 10 realistic quantum-chemistry and physics oracle defects:

  (a) Coulomb 1/sqrt(x) x=0 singularity priority-encoder fallthrough (1 / 2^16)
  (b) 3D SumOfSquares 18-bit carry-wrap overflow at (255,255,255) (1 / 2^24)
  (c) TestNuInequality strict `<` vs `<=` boundary slip on m=||nu||^2 (1 / 2^20)
  (d) FlagZeroAsFailure signed-magnitude -0 alias omission (7 / 2^24)
  (e) InvertRealNumber Q0.20 single-ULP saturation-edge wrap at x=1 (1 / 2^20)
  (f) TestNuLessThanMu off-by-one shift boundary at mu=2 (1 / (7 * 2^21))
  (g) (2+1)D Z_7 LGT 8-link Wilson loop modular subtraction underflow (45 / 7^8)
  (h) Compressed 30-bit state-index carry-drop overflow (1 / 2^30)
  (i) Corrupted Phase-3 Bennett ancilla uncompute / broken U_f^2 = I (0% classical catch)
  (j) 1-byte tampered BV-LRAT proof receipt (0% circuit-I/O fuzz catch)

Writes machine-readable results to `fuzz_escape/results.json` and a formatted
summary table to `fuzz_escape/fuzz_escape_table.md`.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import pathlib
import subprocess
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable

import cirq
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
BUG_DIR = HERE / "buggy_oracles"
import shutil as _shutil
AXIOM_EXE = pathlib.Path(os.environ.get("AXIOM_BIN") or _shutil.which("axiom") or "axiom")
DEFAULT_Z3 = pathlib.Path(os.environ.get("AXIOM_Z3_PATH") or _shutil.which("z3") or "z3")
DEFAULT_CADICAL = pathlib.Path(os.environ.get("AXIOM_CADICAL_PATH") or _shutil.which("cadical") or "cadical")

SHOT_BUDGETS = (10_000, 100_000, 1_000_000)
NUM_TRIALS = 20
BASE_SEED = 20261207


def _axiom_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("AXIOM_Z3_PATH", str(DEFAULT_Z3))
    env.setdefault("AXIOM_CADICAL_PATH", str(DEFAULT_CADICAL))
    return env


class AxiomMcpClient:
    """Minimal JSON-RPC 2.0 stdio client for `axiom.exe mcp-compiler`."""

    def __init__(self) -> None:
        self._rid = 0
        self._proc = subprocess.Popen(
            [str(AXIOM_EXE), "mcp-compiler", "--transport", "stdio"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_axiom_env(),
        )
        init = self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fuzz_escape_benchmark", "version": "1.0"},
            },
        )
        self.server_info = init.get("result", {}).get("serverInfo", {})

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        assert self._proc.stdin is not None and self._proc.stdout is not None
        self._rid += 1
        req = {"jsonrpc": "2.0", "id": self._rid, "method": method, "params": params}
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        line = self._proc.stdout.readline()
        if not line:
            err = self._proc.stderr.read() if self._proc.stderr else ""
            raise RuntimeError(f"axiom mcp-compiler closed stdout unexpectedly: {err}")
        return json.loads(line)

    def call_tool(self, name: str, arguments: dict[str, Any]) -> tuple[dict[str, Any], float]:
        t0 = time.perf_counter()
        resp = self._rpc("tools/call", {"name": name, "arguments": arguments})
        wall_ms = (time.perf_counter() - t0) * 1000.0
        if "error" in resp:
            raise RuntimeError(f"MCP error in {name}: {resp['error']}")
        text = resp["result"]["content"][0]["text"]
        return json.loads(text), wall_ms

    def close(self) -> None:
        if self._proc.stdin:
            try:
                self._proc.stdin.close()
            except OSError:
                pass
        try:
            self._proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._proc.kill()


# ---------------------------------------------------------------------------
# Bit-exact Python evaluators matching the 8 .axiom specs (cross-verified
# against AXIOM Z3 counterexamples!)
# ---------------------------------------------------------------------------

def _eval_a_scalar(x: int) -> tuple[int, int]:
    def body(v: int) -> int:
        if v >= 16384:
            return 32
        if v >= 4096:
            return 64 - ((v - 4096) >> 9)
        if v >= 1024:
            return 128 - ((v - 1024) >> 6)
        if v >= 256:
            return 256 - ((v - 256) >> 3)
        if v >= 64:
            return 512 - (v - 64)
        if v >= 16:
            return 1024 - ((v - 16) << 3)
        if v >= 4:
            return 2048 - ((v - 4) << 6)
        if v >= 2:
            return 2896
        return 4096

    spec = 65535 if x == 0 else body(x)
    buggy = body(x)
    return spec, buggy


def _fuzz_a(rng: np.random.Generator, n: int) -> int:
    x = rng.integers(0, 1 << 16, size=n, dtype=np.int64)
    # Exact vectorized mismatch: differs iff x == 0
    spec_eq_bug = x != 0
    return int(np.count_nonzero(~spec_eq_bug))


def _eval_b_scalar(nu_x: int, nu_y: int, nu_z: int) -> tuple[int, int]:
    s = nu_x * nu_x + nu_y * nu_y + nu_z * nu_z
    return s + 67069, (s + 67069) & 262143


def _fuzz_b(rng: np.random.Generator, n: int) -> int:
    nx = rng.integers(0, 256, size=n, dtype=np.int64)
    ny = rng.integers(0, 256, size=n, dtype=np.int64)
    nz = rng.integers(0, 256, size=n, dtype=np.int64)
    s = nx * nx + ny * ny + nz * nz
    spec = s + 67069
    buggy = spec & 262143
    return int(np.count_nonzero(spec != buggy))


def _eval_c_scalar(nu_x: int, nu_y: int, nu_z: int, m: int) -> tuple[bool, bool]:
    s = nu_x * nu_x + nu_y * nu_y + nu_z * nu_z
    return (s < m), (s <= m)


def _fuzz_c(rng: np.random.Generator, n: int) -> int:
    nx = rng.integers(0, 256, size=n, dtype=np.int64)
    ny = rng.integers(0, 256, size=n, dtype=np.int64)
    nz = rng.integers(0, 256, size=n, dtype=np.int64)
    m = rng.integers(0, 1 << 20, size=n, dtype=np.int64)
    s = nx * nx + ny * ny + nz * nz
    return int(np.count_nonzero((s < m) != (s <= m)))


def _eval_d_scalar(nu_x: int, nu_y: int, nu_z: int) -> tuple[bool, bool]:
    spec = ((nu_x & 127) == 0) and ((nu_y & 127) == 0) and ((nu_z & 127) == 0)
    buggy = (nu_x == 0) and (nu_y == 0) and (nu_z == 0)
    return spec, buggy


def _fuzz_d(rng: np.random.Generator, n: int) -> int:
    nx = rng.integers(0, 256, size=n, dtype=np.int64)
    ny = rng.integers(0, 256, size=n, dtype=np.int64)
    nz = rng.integers(0, 256, size=n, dtype=np.int64)
    spec = ((nx & 127) == 0) & ((ny & 127) == 0) & ((nz & 127) == 0)
    buggy = (nx == 0) & (ny == 0) & (nz == 0)
    return int(np.count_nonzero(spec != buggy))


def _eval_e_scalar(x: int) -> tuple[int, int]:
    spec = 1048575 if x <= 1 else (1048576 // x)
    buggy = 1048575 if x == 0 else ((1048576 // x) & 1048575)
    return spec, buggy


def _fuzz_e(rng: np.random.Generator, n: int) -> int:
    x = rng.integers(0, 1 << 20, size=n, dtype=np.int64)
    safe_x = np.where(x == 0, 1, x)
    quot = 1048576 // safe_x
    spec = np.where(x <= 1, 1048575, quot)
    buggy = np.where(x == 0, 1048575, quot & 1048575)
    return int(np.count_nonzero(spec != buggy))


def _eval_f_scalar(nu_x: int, nu_y: int, nu_z: int, mu: int) -> tuple[bool, bool]:
    sh = mu - 2
    cond = ((nu_x >> sh) == 0) and ((nu_y >> sh) == 0) and ((nu_z >> sh) == 0)
    spec = cond
    buggy = cond if mu > 2 else False
    return spec, buggy


def _fuzz_f(rng: np.random.Generator, n: int) -> int:
    nx = rng.integers(0, 128, size=n, dtype=np.int64)
    ny = rng.integers(0, 128, size=n, dtype=np.int64)
    nz = rng.integers(0, 128, size=n, dtype=np.int64)
    mu = rng.integers(2, 9, size=n, dtype=np.int64)
    sh = mu - 2
    cond = ((nx >> sh) == 0) & ((ny >> sh) == 0) & ((nz >> sh) == 0)
    spec = cond
    buggy = np.where(mu > 2, cond, False)
    return int(np.count_nonzero(spec != buggy))


def _eval_g_scalar(
    u1: int, u2: int, u3: int, u4: int, v1: int, v2: int, v3: int, v4: int
) -> tuple[int, int]:
    pos = u1 + u2 + u3 + u4
    neg = v1 + v2 + v3 + v4
    spec = (pos + 28 - neg) % 7
    buggy = ((pos + 21 + 256 - neg) & 255) % 7
    return spec, buggy


def _fuzz_g(rng: np.random.Generator, n: int) -> int:
    u = rng.integers(0, 7, size=(4, n), dtype=np.int64)
    v = rng.integers(0, 7, size=(4, n), dtype=np.int64)
    pos = u.sum(axis=0)
    neg = v.sum(axis=0)
    spec = (pos + 28 - neg) % 7
    buggy = ((pos + 21 + 256 - neg) & 255) % 7
    return int(np.count_nonzero(spec != buggy))


def _eval_h_scalar(a: int, b: int, c: int) -> tuple[int, int]:
    packed = a + (b << 10) + (c << 20)
    return packed + 1, (packed + 1) & 1073741823


def _fuzz_h(rng: np.random.Generator, n: int) -> int:
    a = rng.integers(0, 1024, size=n, dtype=np.int64)
    b = rng.integers(0, 1024, size=n, dtype=np.int64)
    c = rng.integers(0, 1024, size=n, dtype=np.int64)
    packed = a + (b << 10) + (c << 20)
    spec = packed + 1
    buggy = spec & 1073741823
    return int(np.count_nonzero(spec != buggy))


def _extract_fn_body(source: str, fn_name: str) -> str:
    """Extract the brace-delimited body expression of `fn <fn_name>(...)`."""
    marker = f"fn {fn_name}("
    idx = source.find(marker)
    if idx < 0:
        raise ValueError(f"Function {fn_name} not found")
    # Walk from marker tracking parenthesis depth so `{...}` inside `ens (...)`
    # is skipped; the first `{` at paren_depth == 0 is the function body opening.
    paren_depth = 0
    open_idx = -1
    for k in range(idx, len(source)):
        ch = source[k]
        if ch == "(":
            paren_depth += 1
        elif ch == ")":
            paren_depth -= 1
        elif ch == "{" and paren_depth == 0:
            open_idx = k
            break
    if open_idx < 0:
        raise ValueError(f"Could not find body start for {fn_name}")
    depth = 0
    end_idx = open_idx
    for k in range(open_idx, len(source)):
        ch = source[k]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end_idx = k
                break
    return source[open_idx + 1 : end_idx].strip()


def _format_bitstring(cex: dict[str, int], bit_widths: list[tuple[str, int]]) -> str:
    parts = []
    for key, w in bit_widths:
        val = int(cex[key])
        parts.append(f"{key}={val} (0b{val:0{w}b})")
    return ", ".join(parts)


@dataclass(frozen=True)
class SmtBugSpec:
    bug_id: str
    title: str
    category: str
    axiom_file: str
    fixed_fn: str
    buggy_fn: str
    domain_size: int
    failing_count: int
    bit_widths: list[tuple[str, int]]
    scalar_eval: Callable[..., tuple[Any, Any]]
    vector_fuzz: Callable[[np.random.Generator, int], int]


SMT_BUGS: list[SmtBugSpec] = [
    SmtBugSpec(
        bug_id="a",
        title="Coulomb 1/sqrt(x) x=0 singularity priority-encoder fallthrough",
        category="Fixed-Point Coulomb Singularity (kickmix Benchmark I)",
        axiom_file="bug_a_inv_sqrt_singularity.axiom",
        fixed_fn="fixed_inv_sqrt_coulomb",
        buggy_fn="buggy_inv_sqrt_coulomb",
        domain_size=1 << 16,
        failing_count=1,
        bit_widths=[("x", 16)],
        scalar_eval=_eval_a_scalar,
        vector_fuzz=_fuzz_a,
    ),
    SmtBugSpec(
        bug_id="b",
        title="3D SumOfSquares 18-bit carry-wrap overflow at (255,255,255)",
        category="First-Quantized Momentum Arithmetic (SumOfSquares)",
        axiom_file="bug_b_sum_of_squares_overflow.axiom",
        fixed_fn="fixed_sum_of_squares_biased",
        buggy_fn="buggy_sum_of_squares_biased",
        domain_size=1 << 24,
        failing_count=1,
        bit_widths=[("nu_x", 8), ("nu_y", 8), ("nu_z", 8)],
        scalar_eval=_eval_b_scalar,
        vector_fuzz=_fuzz_b,
    ),
    SmtBugSpec(
        bug_id="c",
        title="TestNuInequality strict `<` vs `<=` boundary slip on m = ||nu||^2",
        category="First-Quantized Rejection Sampling (TestNuInequality)",
        axiom_file="bug_c_test_nu_inequality_boundary.axiom",
        fixed_fn="fixed_test_nu_inequality",
        buggy_fn="buggy_test_nu_inequality",
        domain_size=(1 << 24) * (1 << 20),
        failing_count=1 << 24,
        bit_widths=[("nu_x", 8), ("nu_y", 8), ("nu_z", 8), ("m", 20)],
        scalar_eval=_eval_c_scalar,
        vector_fuzz=_fuzz_c,
    ),
    SmtBugSpec(
        bug_id="d",
        title="FlagZeroAsFailure signed-magnitude -0 alias omission",
        category="Signed-Magnitude Encoding (FlagZeroAsFailure)",
        axiom_file="bug_d_flag_zero_signed_magnitude.axiom",
        fixed_fn="fixed_flag_zero_as_failure",
        buggy_fn="buggy_flag_zero_as_failure",
        domain_size=1 << 24,
        failing_count=7,
        bit_widths=[("nu_x", 8), ("nu_y", 8), ("nu_z", 8)],
        scalar_eval=_eval_d_scalar,
        vector_fuzz=_fuzz_d,
    ),
    SmtBugSpec(
        bug_id="e",
        title="InvertRealNumber Q0.20 single-ULP saturation-edge wrap at x=1",
        category="Fixed-Point Reciprocal Saturation (InvertRealNumber)",
        axiom_file="bug_e_invert_real_saturation_wrap.axiom",
        fixed_fn="fixed_invert_real_q20",
        buggy_fn="buggy_invert_real_q20",
        domain_size=1 << 20,
        failing_count=1,
        bit_widths=[("x", 20)],
        scalar_eval=_eval_e_scalar,
        vector_fuzz=_fuzz_e,
    ),
    SmtBugSpec(
        bug_id="f",
        title="TestNuLessThanMu off-by-one shift boundary at mu=2",
        category="Nested-Box Momentum Preparation (TestNuLessThanMu)",
        axiom_file="bug_f_test_nu_less_than_mu_shift.axiom",
        fixed_fn="fixed_test_nu_less_than_mu",
        buggy_fn="buggy_test_nu_less_than_mu",
        domain_size=7 * (1 << 21),
        failing_count=1,
        bit_widths=[("nu_x", 7), ("nu_y", 7), ("nu_z", 7), ("mu", 4)],
        scalar_eval=_eval_f_scalar,
        vector_fuzz=_fuzz_f,
    ),
    SmtBugSpec(
        bug_id="g",
        title="Z_7 LGT 8-link Wilson loop modular subtraction underflow wrap",
        category="(2+1)D Z_d Lattice Gauge Theory (arXiv:2612.02264)",
        axiom_file="bug_g_zd_lgt_mod_underflow.axiom",
        fixed_fn="fixed_z7_wilson_loop",
        buggy_fn="buggy_z7_wilson_loop",
        domain_size=7**8,
        failing_count=45,
        bit_widths=[
            ("u1", 3), ("u2", 3), ("u3", 3), ("u4", 3),
            ("v1", 3), ("v2", 3), ("v3", 3), ("v4", 3),
        ],
        scalar_eval=_eval_g_scalar,
        vector_fuzz=_fuzz_g,
    ),
    SmtBugSpec(
        bug_id="h",
        title="Compressed 30-bit state-index carry-drop overflow (2^-30)",
        category="Compressed-Register Overflow (arXiv:2611.31158)",
        axiom_file="bug_h_compressed_register_overflow.axiom",
        fixed_fn="fixed_compressed_stride",
        buggy_fn="buggy_compressed_stride",
        domain_size=1 << 30,
        failing_count=1,
        bit_widths=[("a", 10), ("b", 10), ("c", 10)],
        scalar_eval=_eval_h_scalar,
        vector_fuzz=_fuzz_h,
    ),
]


def _run_fuzz_trials(
    bug_idx: int,
    p_trigger: float,
    fuzz_fn: Callable[[np.random.Generator, int], int],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for budget in SHOT_BUDGETS:
        missed_trials = 0
        total_hits = 0
        runtimes_ms: list[float] = []
        trial0_caught = False
        for t in range(NUM_TRIALS):
            seed = BASE_SEED + bug_idx * 10007 + budget + t * 997
            rng = np.random.default_rng(seed)
            t0 = time.perf_counter()
            hits = fuzz_fn(rng, budget)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            runtimes_ms.append(dt_ms)
            total_hits += hits
            if hits == 0:
                missed_trials += 1
            if t == 0:
                trial0_caught = hits > 0
        analytical_miss = math.exp(budget * math.log1p(-p_trigger)) if p_trigger < 1.0 else 0.0
        out[str(budget)] = {
            "shots_per_trial": budget,
            "num_trials": NUM_TRIALS,
            "trial0_caught": trial0_caught,
            "missed_trials": missed_trials,
            "empirical_miss_rate": missed_trials / NUM_TRIALS,
            "empirical_catch_rate": 1.0 - (missed_trials / NUM_TRIALS),
            "analytical_miss_prob": analytical_miss,
            "total_hits_across_trials": total_hits,
            "mean_trial_runtime_ms": round(sum(runtimes_ms) / len(runtimes_ms), 3),
        }
    return out


def _run_bug_i() -> dict[str, Any]:
    """Bug (i): Corrupted Phase-3 Bennett uncompute / broken U_f^2 = I."""
    from qualtran import Bloq, QBit, QUInt, Register as _OrigRegister

    def _compat_reg(name: str, dtype: Any, *args: Any, **kwargs: Any) -> Any:
        if isinstance(dtype, int):
            dtype = QBit() if dtype == 1 else QUInt(dtype)
        return _OrigRegister(name, dtype, *args, **kwargs)

    # Load clean positive-control AXIOM-emitted Bloq (verbatim unmodified on disk)
    clean_path = BUG_DIR / "bug_i_clean_bloq.py"
    ns_clean: dict[str, Any] = {"__name__": "__bug_i_clean__"}
    exec(compile(clean_path.read_text(encoding="utf-8"), str(clean_path), "exec"), ns_clean)
    ns_clean["Register"] = _compat_reg
    clean_cls = [
        v for v in ns_clean.values()
        if isinstance(v, type) and issubclass(v, Bloq) and v.__module__ == "__bug_i_clean__"
    ][0]

    # Load corrupted Bloq
    corrupt_path = BUG_DIR / "bug_i_corrupted_uncompute.py"
    spec = importlib.util.spec_from_file_location("bug_i_corrupted_uncompute", str(corrupt_path))
    assert spec is not None and spec.loader is not None
    mod_corrupt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod_corrupt)

    def analyze_bloq(bloq_inst: Any) -> dict[str, Any]:
        t0 = time.perf_counter()
        cbloq = bloq_inst.as_composite_bloq()
        inp_q = cirq.NamedQubit.range(4, prefix="inp_")
        out_q = [cirq.NamedQubit("out_0")]
        fc = cbloq.to_cirq_circuit(cirq_quregs={"inp": inp_q, "out": out_q})
        flat = cirq.Circuit(cirq.decompose_once(op) for op in fc.all_operations())
        anc_q = [q for q in sorted(flat.all_qubits()) if q not in set(inp_q) and q not in set(out_q)]
        ordered = inp_q + out_q + anc_q
        sim = cirq.Simulator(dtype=np.complex128)
        u2 = flat + flat

        classical_out_table = np.zeros(16, dtype=np.int64)
        max_anc_leak = 0.0
        max_u2_err = 0.0
        first_witness: int | None = None
        for x in range(16):
            init = [((x >> k) & 1) for k in range(4)] + [0] + [0] * len(anc_q)
            sv1 = sim.simulate(flat, qubit_order=ordered, initial_state=init).final_state_vector
            idx1 = int(np.argmax(np.abs(sv1)))
            bits1 = [(idx1 >> (len(ordered) - 1 - i)) & 1 for i in range(len(ordered))]
            classical_out_table[x] = bits1[4]

            sv1_mat = sv1.reshape(1 << 5, 1 << len(anc_q))
            anc_leak = float(np.linalg.norm(sv1_mat[:, 1:]))
            if anc_leak > 1e-12 and first_witness is None:
                first_witness = x
            max_anc_leak = max(max_anc_leak, anc_leak)

            sv2 = sim.simulate(u2, qubit_order=ordered, initial_state=init).final_state_vector
            idx0 = int("".join(str(b) for b in init), 2)
            exp_v = np.zeros_like(sv2)
            exp_v[idx0] = 1.0
            max_u2_err = max(max_u2_err, float(np.linalg.norm(sv2 - exp_v)))
        dt_ms = (time.perf_counter() - t0) * 1000.0
        return {
            "classical_out_table": classical_out_table,
            "max_ancilla_leakage_norm": max_anc_leak,
            "max_u2_involution_error": max_u2_err,
            "first_witness_inp": first_witness,
            "detection_ms": round(dt_ms, 3),
        }

    clean_res = analyze_bloq(clean_cls())
    corrupt_res = analyze_bloq(mod_corrupt.CorruptedFlagZero4bitBloq())

    assert clean_res["max_ancilla_leakage_norm"] < 1e-12
    assert clean_res["max_u2_involution_error"] < 1e-12
    assert np.array_equal(clean_res["classical_out_table"], corrupt_res["classical_out_table"])
    assert corrupt_res["max_ancilla_leakage_norm"] > 0.999999
    assert corrupt_res["max_u2_involution_error"] > 1.414

    out_table = corrupt_res["classical_out_table"]
    spec_table = np.array([1 if x == 0 else 0 for x in range(16)], dtype=np.int64)

    def fuzz_classical_only(rng: np.random.Generator, n: int) -> int:
        xs = rng.integers(0, 16, size=n, dtype=np.int64)
        return int(np.count_nonzero(out_table[xs] != spec_table[xs]))

    fuzz_stats = _run_fuzz_trials(8, 0.0, fuzz_classical_only)
    w = corrupt_res["first_witness_inp"]
    assert w is not None
    return {
        "bug_id": "i",
        "title": "Corrupted Phase-3 Bennett ancilla uncompute (omitted Toffoli, U_f^2 != I)",
        "category": "Reversible Quantum Uncomputation / Involution Integrity",
        "artifact": "buggy_oracles/bug_i_corrupted_uncompute.py",
        "domain_size": 16,
        "classical_output_failing_count": 0,
        "classical_fuzz_trigger_prob": 0.0,
        "fuzz_results": fuzz_stats,
        "axiom_verification": {
            "method": "AXIOM Bennett U_f=C^dag O C guarantee + live Cirq/Qualtran complex128 statevector involution check",
            "caught": True,
            "positive_control_clean_pass": True,
            "clean_max_ancilla_leakage": clean_res["max_ancilla_leakage_norm"],
            "clean_max_u2_error": clean_res["max_u2_involution_error"],
            "corrupted_max_ancilla_leakage": round(corrupt_res["max_ancilla_leakage_norm"], 12),
            "corrupted_max_u2_error": round(corrupt_res["max_u2_involution_error"], 12),
            "counterexample_inputs": {"inp": w},
            "counterexample_bitstring": f"inp={w} (0b{w:04b}), dirty ancilla q[10]=|1>",
            "detection_ms": corrupt_res["detection_ms"],
        },
    }


def _run_bug_j() -> dict[str, Any]:
    """Bug (j): 1-byte tampered .lrat.json proof receipt rejected by axiom verify-lrat."""
    src_path = BUG_DIR / "bug_j_verified_oracle.axiom"
    clean_rcpt = BUG_DIR / "bug_j_clean_bloq.py.lrat.json"
    tampered_rcpt = BUG_DIR / "bug_j_tampered.lrat.json"

    raw_clean = clean_rcpt.read_bytes()
    raw_tamp = tampered_rcpt.read_bytes()
    byte_diffs = sum(a != b for a, b in zip(raw_clean, raw_tamp)) + abs(len(raw_clean) - len(raw_tamp))
    assert byte_diffs == 1, f"Expected 1-byte diff, got {byte_diffs}"

    # Circuit I/O fuzzing: circuit itself is valid, so random I/O shots NEVER see tampered receipt!
    def fuzz_circuit_io(rng: np.random.Generator, n: int) -> int:
        nx = rng.integers(0, 16, size=n, dtype=np.int64)
        ny = rng.integers(0, 16, size=n, dtype=np.int64)
        spec = (nx < 4) & (ny < 4)
        circuit_out = ((nx >> 2) == 0) & ((ny >> 2) == 0)
        return int(np.count_nonzero(spec != circuit_out))

    fuzz_stats = _run_fuzz_trials(9, 0.0, fuzz_circuit_io)

    env = _axiom_env()
    t0 = time.perf_counter()
    r_clean = subprocess.run(
        [
            str(AXIOM_EXE), "verify-lrat", str(src_path),
            "--function", "verified_mag_lt_4",
            "--receipt", str(clean_rcpt),
            "--timeout-ms", "60000", "--json",
        ],
        capture_output=True, text=True, env=env, check=False,
    )
    clean_ms = (time.perf_counter() - t0) * 1000.0
    j_clean = json.loads(r_clean.stdout)
    assert r_clean.returncode == 0 and j_clean.get("status") == "VERIFIED_LRAT"

    t1 = time.perf_counter()
    r_tamp = subprocess.run(
        [
            str(AXIOM_EXE), "verify-lrat", str(src_path),
            "--function", "verified_mag_lt_4",
            "--receipt", str(tampered_rcpt),
            "--timeout-ms", "60000", "--json",
        ],
        capture_output=True, text=True, env=env, check=False,
    )
    tamp_ms = (time.perf_counter() - t1) * 1000.0
    j_tamp = json.loads(r_tamp.stdout)
    assert r_tamp.returncode != 0 and j_tamp.get("error_code") == "E0331_LRAT_HASH_MISMATCH"

    return {
        "bug_id": "j",
        "title": "1-byte tampered BV-LRAT proof receipt (BLAKE3 digest flip)",
        "category": "Zero-Trust Proof-Carrying Artifact Integrity",
        "artifact": "buggy_oracles/bug_j_tampered.lrat.json",
        "domain_size": 256,
        "classical_output_failing_count": 0,
        "classical_fuzz_trigger_prob": 0.0,
        "fuzz_results": fuzz_stats,
        "axiom_verification": {
            "method": "axiom.exe verify-lrat --receipt --timeout-ms 60000 --json",
            "caught": True,
            "positive_control_clean_pass": True,
            "clean_status": j_clean.get("status"),
            "clean_tcb_verify_latency_us": j_clean.get("tcb_verify_latency_us"),
            "clean_wall_ms": round(clean_ms, 3),
            "tampered_exit_code": r_tamp.returncode,
            "tampered_status": j_tamp.get("status"),
            "error_code": j_tamp.get("error_code"),
            "tampered_bytes_diff": byte_diffs,
            "counterexample_inputs": {
                "expected_digest": j_tamp.get("expected_binwire_hash_hex"),
                "actual_digest": j_tamp.get("actual_binwire_hash_hex"),
            },
            "counterexample_bitstring": f"E0331_LRAT_HASH_MISMATCH (1-byte flip in receipt_blake3_hex)",
            "detection_ms": round(tamp_ms, 3),
        },
    }


def main() -> None:
    mcp = AxiomMcpClient()
    results: list[dict[str, Any]] = []
    try:
        for idx, spec in enumerate(SMT_BUGS):
            src_path = BUG_DIR / spec.axiom_file
            src = src_path.read_text(encoding="utf-8")
            p_trigger = spec.failing_count / spec.domain_size

            # 1. Positive control: fixed_* must be 100% UNSAT in QF_BV
            fix_insp, fix_wall_ms = mcp.call_tool(
                "axiom_inspect_obligations",
                {"source": src, "function": spec.fixed_fn, "check_z3": True, "timeout_ms": 15000},
            )
            fix_logics = sorted({o["logic"] for o in fix_insp.get("obligations", [])})
            assert fix_insp.get("ok") and fix_insp.get("all_unsat") is True and fix_logics == ["QF_BV"], (
                f"Positive control failed for {spec.bug_id}: {fix_insp}"
            )

            # 2. Negative control via axiom_inspect_obligations
            bug_insp, insp_wall_ms = mcp.call_tool(
                "axiom_inspect_obligations",
                {"source": src, "function": spec.buggy_fn, "check_z3": True, "timeout_ms": 15000},
            )
            sat_obls = [o for o in bug_insp.get("obligations", []) if o.get("verdict") == "SAT"]
            bug_logics = sorted({o["logic"] for o in bug_insp.get("obligations", [])})
            assert bug_insp.get("ok") and bug_insp.get("all_unsat") is False and len(sat_obls) >= 1 and bug_logics == ["QF_BV"], (
                f"Negative control failed for {spec.bug_id}: {bug_insp}"
            )
            cex = sat_obls[0]["counterexample_inputs"]
            z3_ms = sum(int(o.get("elapsed_ms", 0)) for o in bug_insp.get("obligations", []))

            # 3. Cross-check AXIOM's counterexample directly in Python evaluator!
            spec_val, buggy_val = spec.scalar_eval(**cex)
            assert spec_val != buggy_val, (
                f"Python evaluator disagrees with AXIOM cex on bug {spec.bug_id}: cex={cex}, spec={spec_val}, buggy={buggy_val}"
            )

            # 4. Also verify contract-sealed rejection via axiom_multi_attempt
            buggy_body = _extract_fn_body(src, spec.buggy_fn)
            fixed_body = _extract_fn_body(src, spec.fixed_fn)
            ma_res, ma_wall_ms = mcp.call_tool(
                "axiom_multi_attempt",
                {
                    "source": src,
                    "function": spec.fixed_fn,
                    "candidates": [buggy_body, fixed_body],
                    "pcc_mode": "off",
                    "timeout_ms": 15000,
                },
            )
            attempts = ma_res.get("attempts", [])
            assert len(attempts) == 2, f"Unexpected multi_attempt output: {ma_res}"
            assert attempts[0].get("z3_verified") is False and attempts[0].get("verdict") != "WIRE_ERROR", (
                f"Buggy candidate not semantically rejected in {spec.bug_id}: {attempts[0]}"
            )
            assert attempts[1].get("z3_verified") is True and ma_res.get("winning_candidate_index") == 1, (
                f"Fixed candidate rejected in {spec.bug_id}: {ma_res}"
            )

            # 5. Run seeded multi-trial uniform random fuzzing (10^4, 10^5, 10^6)
            fuzz_stats = _run_fuzz_trials(idx, p_trigger, spec.vector_fuzz)

            results.append(
                {
                    "bug_id": spec.bug_id,
                    "title": spec.title,
                    "category": spec.category,
                    "artifact": f"buggy_oracles/{spec.axiom_file}",
                    "domain_size": spec.domain_size,
                    "failing_count": spec.failing_count,
                    "classical_fuzz_trigger_prob": p_trigger,
                    "fuzz_results": fuzz_stats,
                    "axiom_verification": {
                        "method": "axiom_inspect_obligations (QF_BV) + axiom_multi_attempt (contract-sealed)",
                        "caught": True,
                        "positive_control_clean_pass": True,
                        "positive_control_wall_ms": round(fix_wall_ms, 3),
                        "logic": "QF_BV",
                        "z3_solver_ms": z3_ms,
                        "inspect_wall_ms": round(insp_wall_ms, 3),
                        "multi_attempt_wall_ms": round(ma_wall_ms, 3),
                        "multi_attempt_buggy_rejected": True,
                        "multi_attempt_fixed_verified": True,
                        "counterexample_inputs": cex,
                        "counterexample_bitstring": _format_bitstring(cex, spec.bit_widths),
                        "counterexample_spec_output": spec_val,
                        "counterexample_buggy_output": buggy_val,
                        "detection_ms": round(insp_wall_ms, 3),
                    },
                }
            )
    finally:
        mcp.close()

    # Add Bugs (i) and (j)
    results.append(_run_bug_i())
    results.append(_run_bug_j())

    # Aggregate summary metrics
    summary: dict[str, Any] = {
        "total_bugs": len(results),
        "axiom_caught_count": sum(1 for r in results if r["axiom_verification"]["caught"]),
        "axiom_catch_rate": sum(1 for r in results if r["axiom_verification"]["caught"]) / len(results),
        "axiom_positive_controls_passed": sum(
            1 for r in results if r["axiom_verification"]["positive_control_clean_pass"]
        ),
        "fuzz_summary_by_budget": {},
    }
    for budget in SHOT_BUDGETS:
        bkey = str(budget)
        mean_miss = sum(r["fuzz_results"][bkey]["empirical_miss_rate"] for r in results) / len(results)
        trial0_missed = sum(1 for r in results if not r["fuzz_results"][bkey]["trial0_caught"])
        mean_analytical_miss = sum(
            r["fuzz_results"][bkey]["analytical_miss_prob"] for r in results
        ) / len(results)
        summary["fuzz_summary_by_budget"][bkey] = {
            "trial0_missed_bugs": trial0_missed,
            "trial0_caught_bugs": len(results) - trial0_missed,
            "mean_empirical_miss_rate_across_10_bugs": round(mean_miss, 6),
            "mean_analytical_miss_prob_across_10_bugs": round(mean_analytical_miss, 6),
        }

    payload = {
        "benchmark": "kickmix_fuzz_escape_soundness",
        "reference_paper": "arXiv:2610.23832v2 (Google Quantum AI kickmix, Oct 2026); arXiv:2611.31158 (Nov 2026); arXiv:2612.02264 (Dec 2026)",
        "kickmix_fiat_shamir_reference": {
            "N_10240_eps_plus_bound": "< 1% at 1 - 2^-128 (~88.7/N)",
            "N_102400_eps_plus_bound": "< 0.1% at 1 - 2^-128 (~88.7/N)",
            "note": "In arXiv:2610.23832v2, Benchmark I exhaustively tests x in [1, 3133452] while excluding x=0 by antisymmetry; larger domains (e.g. DQI) rely on Fiat-Shamir random fuzzing (10,240 - 102,400 shots).",
        },
        "axiom_server_info": mcp.server_info,
        "shot_budgets": list(SHOT_BUDGETS),
        "trials_per_budget": NUM_TRIALS,
        "base_seed": BASE_SEED,
        "summary": summary,
        "bugs": results,
    }

    out_json = HERE / "results.json"
    out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    # Emit crisp Markdown summary table
    lines = [
        "# `kickmix` Fuzz-Escape Soundness Benchmark Results",
        "",
        f"- **AXIOM Engine:** `{mcp.server_info.get('name', 'axiom-mcp-compiler')} v{mcp.server_info.get('version', '10.0.0')}`",
        f"- **Fuzz Protocol:** Uniform random sampling, `{NUM_TRIALS}` seeded trials per budget (`N in {{10^4, 10^5, 10^6}}`, base seed `{BASE_SEED}`)",
        f"- **AXIOM Deterministic Catch Rate:** **`{summary['axiom_caught_count']}/{summary['total_bugs']}` (100.0%)** (`{summary['axiom_positive_controls_passed']}/{summary['total_bugs']}` clean positive controls passed)",
        "",
        "| ID | Bug Description | Trigger Prob `p` | Miss @ `10^4` (Emp / Exact) | Miss @ `10^5` (Emp / Exact) | Miss @ `10^6` (Emp / Exact) | AXIOM v10 Catch | AXIOM Time (ms) | Witness / Error |",
        "|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---|",
    ]
    for r in results:
        p = r["classical_fuzz_trigger_prob"]
        p_str = f"`{p:.2e}`" if p > 0 else "`0` (non-I/O)"
        f4 = r["fuzz_results"]["10000"]
        f5 = r["fuzz_results"]["100000"]
        f6 = r["fuzz_results"]["1000000"]
        m4 = f"{f4['empirical_miss_rate']*100:.0f}% / {f4['analytical_miss_prob']*100:.1f}%"
        m5 = f"{f5['empirical_miss_rate']*100:.0f}% / {f5['analytical_miss_prob']*100:.1f}%"
        m6 = f"{f6['empirical_miss_rate']*100:.0f}% / {f6['analytical_miss_prob']*100:.1f}%"
        av = r["axiom_verification"]
        cex_s = av["counterexample_bitstring"]
        if len(cex_s) > 58:
            cex_s = cex_s[:55] + "..."
        lines.append(
            f"| ({r['bug_id']}) | {r['title']} | {p_str} | {m4} | {m5} | {m6} | **100%** | `{av['detection_ms']:.1f}` | `{cex_s}` |"
        )

    lines.extend([
        "",
        "## Aggregate Miss Rates (Across All 10 Bugs)",
        "",
        "| Budget `N` | Trial-0 Missed | Mean Empirical Miss Rate (20 trials) | Mean Analytical Miss Prob | AXIOM v10 Miss Rate |",
        "|:---:|:---:|:---:|:---:|:---:|",
    ])
    for budget in SHOT_BUDGETS:
        b = summary["fuzz_summary_by_budget"][str(budget)]
        lines.append(
            f"| `{budget:,}` | `{b['trial0_missed_bugs']}/10` | `{b['mean_empirical_miss_rate_across_10_bugs']*100:.1f}%` | `{b['mean_analytical_miss_prob_across_10_bugs']*100:.1f}%` | **`0.0%` (`0/10`)** |"
        )

    (HERE / "fuzz_escape_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_json} and {HERE / 'fuzz_escape_table.md'}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
