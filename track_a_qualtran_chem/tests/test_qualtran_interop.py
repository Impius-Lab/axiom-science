"""End-to-End Pytest Suite for Track A: Qualtran 0.7.0 Interop & kickmix Fuzz-Escape.

Verifies:
  1. All 10 `kickmix` Fuzz-Escape Soundness Benchmark defects (a)-(j) live
     against AXIOM v10.0.0 (`axiom_inspect_obligations`, `axiom verify-lrat`)
     and Cirq `complex128` statevector simulation, plus `fuzz_escape/results.json`.
  2. Every dynamically discovered AXIOM-emitted Qualtran `Bloq` across
     `chem_oracles/` and `fixedpt_lgt/`:
     - Live `get_cost_value(bloq, QECGatesCost())` and `bloq.call_graph()`
     - `Allocate == Free == n_anc` and exact QASM3 `{x, cx, ccx}` parity
     - Strict Bennett mirror structure `U_f = C^dag O C` (`U_f^2 = I`)
     - Exhaustive (`<= 12` input bits) or `10^5` valid corner+random stress
       vectors against parsed `.axiom` AST `body` + `ens` contracts, zero
       ancilla garbage, reversible XOR-target & involution, cross-checked
       directly against live `cbloq.call_classically(...)`
     - Exact `complex128` Cirq statevector check (`U_f^2 = I` & norm-0 ancilla
       leakage) on every Bloq with `total_qubits <= 14` (plus unconditional
       11-qubit `FlagZero4bitBloq` positive + corrupted negative controls)
     - Independent live `axiom.exe verify-lrat` zero-trust replay.
  3. Full numerical parity of `harness/benchmark_summary.json` & `benchmark_table.md`.
"""

from __future__ import annotations

import json
import math
import pathlib
import subprocess
import sys

import cirq
import numpy as np
import pytest
from qualtran.bloqs.bookkeeping import Allocate, Free
from qualtran.resource_counting import QECGatesCost, get_cost_value

TRACK_A_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(TRACK_A_ROOT) not in sys.path:
    sys.path.insert(0, str(TRACK_A_ROOT))

from fuzz_escape.run_fuzz_escape import (
    BUG_DIR,
    SMT_BUGS,
    AxiomMcpClient,
    _run_bug_i,
    _run_bug_j,
)
from harness.eval_qualtran import (
    AXIOM_EXE,
    BASE_SEED,
    STATEVECTOR_MAX_QUBITS,
    _infer_fn_name,
    axiom_env,
    check_qasm3_parity,
    discover_oracles,
    extract_composite_circuit,
    load_axiom_bloq,
    parse_axiom_module,
    verify_cirq_statevector,
    verify_classical_and_live_qualtran,
    verify_lrat_receipt,
)

DISCOVERED_ORACLES = discover_oracles()
ORACLE_IDS = [f"{item['suite']}/{item['name']}" for item in DISCOVERED_ORACLES]


# ===========================================================================
# 1. kickmix Fuzz-Escape Soundness Benchmark Tests (Bugs a-j)
# ===========================================================================

def test_fuzz_escape_results_artifact_integrity() -> None:
    res_path = TRACK_A_ROOT / "fuzz_escape" / "results.json"
    md_path = TRACK_A_ROOT / "fuzz_escape" / "fuzz_escape_table.md"
    assert res_path.exists(), "Missing fuzz_escape/results.json"
    assert md_path.exists(), "Missing fuzz_escape/fuzz_escape_table.md"

    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["summary"]["total_bugs"] == 10
    assert data["summary"]["axiom_caught_count"] == 10
    assert data["summary"]["axiom_catch_rate"] == 1.0
    assert data["summary"]["axiom_positive_controls_passed"] == 10
    assert [b["bug_id"] for b in data["bugs"]] == list("abcdefghij")
    for b in data["bugs"]:
        assert b["axiom_verification"]["caught"] is True
        assert b["axiom_verification"]["positive_control_clean_pass"] is True
        for budget in ("10000", "100000", "1000000"):
            assert budget in b["fuzz_results"]


def test_fuzz_escape_bugs_a_through_h_live_axiom_qf_bv() -> None:
    mcp = AxiomMcpClient()
    try:
        for spec in SMT_BUGS:
            src = (BUG_DIR / spec.axiom_file).read_text(encoding="utf-8")
            fix_res, _ = mcp.call_tool(
                "axiom_inspect_obligations",
                {"source": src, "function": spec.fixed_fn, "check_z3": True, "timeout_ms": 15000},
            )
            assert fix_res["ok"] and fix_res["all_unsat"] is True
            assert {o["logic"] for o in fix_res["obligations"]} == {"QF_BV"}

            bug_res, _ = mcp.call_tool(
                "axiom_inspect_obligations",
                {"source": src, "function": spec.buggy_fn, "check_z3": True, "timeout_ms": 15000},
            )
            assert bug_res["ok"] and bug_res["all_unsat"] is False
            sat_obls = [o for o in bug_res["obligations"] if o["verdict"] == "SAT"]
            assert len(sat_obls) >= 1
            assert {o["logic"] for o in bug_res["obligations"]} == {"QF_BV"}

            cex = sat_obls[0]["counterexample_inputs"]
            spec_v, buggy_v = spec.scalar_eval(**cex)
            assert spec_v != buggy_v, f"Counterexample {cex} failed to separate spec vs buggy on {spec.bug_id}"
    finally:
        mcp.close()


def test_fuzz_escape_bug_i_corrupted_uncompute_cirq_statevector() -> None:
    res = _run_bug_i()
    av = res["axiom_verification"]
    assert av["caught"] is True
    assert av["positive_control_clean_pass"] is True
    assert av["clean_max_ancilla_leakage"] < 1e-12
    assert av["clean_max_u2_error"] < 1e-12
    assert abs(av["corrupted_max_ancilla_leakage"] - 1.0) < 1e-9
    assert abs(av["corrupted_max_u2_error"] - math.sqrt(2.0)) < 1e-9
    # Classical output-only fuzzing must have 0 catches across all budgets
    for budget in ("10000", "100000", "1000000"):
        assert res["fuzz_results"][budget]["empirical_miss_rate"] == 1.0


def test_fuzz_escape_bug_j_1byte_tampered_lrat_rejection() -> None:
    res = _run_bug_j()
    av = res["axiom_verification"]
    assert av["caught"] is True
    assert av["positive_control_clean_pass"] is True
    assert av["clean_status"] == "VERIFIED_LRAT"
    assert av["tampered_bytes_diff"] == 1
    assert av["tampered_exit_code"] != 0
    assert av["error_code"] == "E0331_LRAT_HASH_MISMATCH"


# ===========================================================================
# 2. Unconditional Small-Width Cirq complex128 Statevector Positive Control
# ===========================================================================

def test_clean_small_width_axiom_bloq_cirq_statevector_exact() -> None:
    """Verify exact complex128 Cirq U_f^2 == I and 0 ancilla leakage on 11-qubit FlagZero4bitBloq."""
    clean_py = BUG_DIR / "bug_i_clean_bloq.py"
    bloq, _, _ = load_axiom_bloq(clean_py)
    cbloq, circ = extract_composite_circuit(bloq)
    assert circ.total_qubits == 11 <= STATEVECTOR_MAX_QUBITS
    assert circ.exact_bennett_cdag_o_c is True
    sv = verify_cirq_statevector(cbloq, circ)
    assert sv["checked"] is True
    assert sv["passed"] is True
    assert sv["max_ancilla_leakage_norm"] < 1e-12
    assert sv["max_u2_involution_error"] < 1e-12


# ===========================================================================
# 3. Live Qualtran 0.7.0 Interop Tests Across ALL Discovered Suite Bloqs
# ===========================================================================

def test_oracles_discovered_nonempty() -> None:
    assert len(DISCOVERED_ORACLES) > 0, "No emitted AXIOM Qualtran Bloqs found in chem_oracles/ or fixedpt_lgt/"


@pytest.mark.parametrize("idx,item", list(enumerate(DISCOVERED_ORACLES)), ids=ORACLE_IDS)
def test_oracle_live_qualtran_cost_call_graph_and_qasm_parity(idx: int, item: dict) -> None:
    bloq, _, _ = load_axiom_bloq(item["py_path"])
    gc = get_cost_value(bloq, QECGatesCost())
    assert int(gc.total_t_count()) == 4 * int(gc.toffoli)
    assert int(gc.rotation) == 0
    assert int(gc.measurement) == 0

    _, sigma = bloq.call_graph()
    cbloq, circ = extract_composite_circuit(bloq)
    alloc_cnt = sum(v for k, v in sigma.items() if isinstance(k, Allocate))
    free_cnt = sum(v for k, v in sigma.items() if isinstance(k, Free))
    assert alloc_cnt == free_cnt == circ.n_anc
    assert circ.exact_bennett_cdag_o_c is True, f"{item['name']} failed strict Bennett U_f = C^dag O C mirror check"

    if item["qasm_path"] and item["qasm_path"].exists():
        qp = check_qasm3_parity(item["qasm_path"], int(gc.toffoli), int(gc.clifford))
        assert qp["matches_qualtran_qec_cost"] is True, f"QASM3 gate count mismatch on {item['name']}: {qp}"


@pytest.mark.parametrize("idx,item", list(enumerate(DISCOVERED_ORACLES)), ids=ORACLE_IDS)
def test_oracle_classical_equivalence_zero_ancilla_and_involution(idx: int, item: dict) -> None:
    spec_path = item["spec_path"]
    assert spec_path is not None and spec_path.exists(), f"Missing .axiom spec for {item['name']}"
    bloq, _, _ = load_axiom_bloq(item["py_path"])
    cbloq, circ = extract_composite_circuit(bloq)
    funcs = parse_axiom_module(spec_path)
    fn_name = _infer_fn_name(item, funcs)
    cl = verify_classical_and_live_qualtran(cbloq, circ, funcs[fn_name], funcs, seed=BASE_SEED + idx * 1009)
    assert cl["all_passed"] is True, f"Classical/Qualtran verification failed on {item['name']}: {cl}"

    if circ.total_qubits <= STATEVECTOR_MAX_QUBITS:
        sv = verify_cirq_statevector(cbloq, circ)
        assert sv["checked"] is True and sv["passed"] is True, f"Cirq statevector failed on {item['name']}: {sv}"


@pytest.mark.parametrize("idx,item", list(enumerate(DISCOVERED_ORACLES)), ids=ORACLE_IDS)
def test_oracle_bv_lrat_zero_trust_replay(idx: int, item: dict) -> None:
    spec_path = item["spec_path"]
    receipt_path = item["receipt_path"]
    assert spec_path is not None and spec_path.exists(), f"Missing .axiom spec for {item['name']}"
    assert receipt_path is not None and receipt_path.exists(), f"Missing .lrat.json receipt for {item['name']}"
    funcs = parse_axiom_module(spec_path)
    fn_name = _infer_fn_name(item, funcs)
    lr = verify_lrat_receipt(spec_path, fn_name, receipt_path)
    assert lr["verified"] is True, f"BV-LRAT replay failed for {item['name']}: {lr}"


def test_benchmark_summary_artifacts_consistent() -> None:
    summary_path = TRACK_A_ROOT / "harness" / "benchmark_summary.json"
    table_path = TRACK_A_ROOT / "harness" / "benchmark_table.md"
    assert summary_path.exists(), "Missing harness/benchmark_summary.json — run harness/eval_qualtran.py"
    assert table_path.exists(), "Missing harness/benchmark_table.md — run harness/eval_qualtran.py"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    n_oracles = summary["totals"]["oracles_evaluated"]
    assert n_oracles == len(DISCOVERED_ORACLES)
    assert summary["totals"]["classical_equiv_passed"] == n_oracles
    assert summary["totals"]["exact_bennett_cdag_o_c_proved"] == n_oracles
    assert summary["totals"]["bv_lrat_verified"] == n_oracles
