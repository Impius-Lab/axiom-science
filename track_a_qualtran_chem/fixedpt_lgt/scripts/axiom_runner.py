"""Reusable AXIOM v10.0.0 CLI + MCP stdio runner for the fixedpt_lgt oracle suite."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import sys as _sys
AXIOM_BIN = Path(os.environ.get("AXIOM_BIN") or shutil.which("axiom") or "axiom")
AXIOM_Z3_PATH = os.environ.get("AXIOM_Z3_PATH") or shutil.which("z3") or "z3"
AXIOM_CADICAL_PATH = os.environ.get("AXIOM_CADICAL_PATH") or shutil.which("cadical") or "cadical"
BASE_DIR = Path(__file__).resolve().parents[1]
VENV_PYTHON = Path(_sys.executable)


def axiom_env() -> dict[str, str]:
    env = os.environ.copy()
    env["AXIOM_Z3_PATH"] = AXIOM_Z3_PATH
    env["AXIOM_CADICAL_PATH"] = AXIOM_CADICAL_PATH
    return env


class AxiomMcpClient:
    """Thin persistent JSON-RPC 2.0 client for `axiom.exe mcp-compiler --transport stdio`."""

    def __init__(self) -> None:
        self._proc = subprocess.Popen(
            [str(AXIOM_BIN), "mcp-compiler", "--transport", "stdio"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=axiom_env(),
        )
        self._id = 0
        self.init_result = self._rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "fixedpt-lgt-oracles", "version": "1.0"},
            },
        )

    def _rpc(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._id += 1
        req = {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params}
        assert self._proc.stdin is not None and self._proc.stdout is not None
        self._proc.stdin.write(json.dumps(req) + "\n")
        self._proc.stdin.flush()
        while True:
            line = self._proc.stdout.readline()
            if not line:
                err = self._proc.stderr.read() if self._proc.stderr else ""
                raise RuntimeError(f"AXIOM MCP closed unexpectedly: {err}")
            msg = json.loads(line)
            if msg.get("id") == self._id:
                if "error" in msg:
                    raise RuntimeError(f"AXIOM MCP error: {msg['error']}")
                return msg["result"]

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        res = self._rpc("tools/call", {"name": name, "arguments": arguments})
        if "structuredContent" in res and isinstance(res["structuredContent"], dict):
            return res["structuredContent"]
        content = res.get("content", [])
        if content and isinstance(content[0], dict) and "text" in content[0]:
            try:
                return json.loads(content[0]["text"])
            except json.JSONDecodeError:
                return {"raw_text": content[0]["text"], "isError": res.get("isError", False)}
        return res

    def close(self) -> None:
        try:
            if self._proc.stdin:
                self._proc.stdin.close()
            self._proc.terminate()
            self._proc.wait(timeout=3)
        except Exception:
            pass

    def __enter__(self) -> "AxiomMcpClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


def run_cli(args: list[str], timeout: int = 120) -> tuple[int, dict[str, Any] | str, str]:
    proc = subprocess.run(
        [str(AXIOM_BIN), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=axiom_env(),
        timeout=timeout,
    )
    out = proc.stdout.strip()
    parsed: dict[str, Any] | str
    try:
        parsed = json.loads(out)
    except Exception:
        parsed = out
    return proc.returncode, parsed, proc.stderr.strip()


def compile_and_verify_oracle(
    name: str,
    spec_text: str,
    fn_name: str,
    *,
    optimize: bool = False,
    timeout_ms: int = 60000,
) -> dict[str, Any]:
    """Write spec, compile to Qualtran + QASM3 with BV-LRAT receipt, and replay verify-lrat."""
    spec_path = BASE_DIR / "specs" / f"{name}.axiom"
    qualtran_path = BASE_DIR / "qualtran" / f"{name}.py"
    qasm3_path = BASE_DIR / "qasm3" / f"{name}.qasm"
    receipt_path = BASE_DIR / "receipts" / f"{name}.lrat.json"

    spec_path.write_text(spec_text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")

    # 1. Compile to Qualtran + emit BV-LRAT receipt
    qt_args = [
        "compile",
        str(spec_path),
        "--target",
        "qualtran",
        "--emit-lrat-receipt",
        "-o",
        str(qualtran_path),
        "--json",
    ]
    if optimize:
        qt_args.insert(3, "--optimize")
    rc_qt, rep_qt, err_qt = run_cli(qt_args, timeout=180)
    if rc_qt != 0 or not isinstance(rep_qt, dict) or rep_qt.get("status") != "SUCCESS":
        raise RuntimeError(f"[{name}] Qualtran compile failed (rc={rc_qt}): {rep_qt} | {err_qt}")

    emitted_receipt = Path(rep_qt["lrat_receipt_path"])
    if not emitted_receipt.is_file():
        raise RuntimeError(f"[{name}] Missing emitted receipt at {emitted_receipt}")
    shutil.move(str(emitted_receipt), str(receipt_path))

    # 2. Compile to OpenQASM 3.0
    qasm_args = [
        "compile",
        str(spec_path),
        "--target",
        "qasm3",
        "-o",
        str(qasm3_path),
        "--json",
    ]
    if optimize:
        qasm_args.insert(3, "--optimize")
    rc_q3, rep_q3, err_q3 = run_cli(qasm_args, timeout=120)
    if rc_q3 != 0 or not isinstance(rep_q3, dict) or rep_q3.get("status") != "SUCCESS":
        raise RuntimeError(f"[{name}] QASM3 compile failed (rc={rc_q3}): {rep_q3} | {err_q3}")

    # 3. Independently verify BV-LRAT receipt via `axiom.exe verify-lrat`
    t0 = time.perf_counter()
    rc_vl, rep_vl, err_vl = run_cli(
        [
            "verify-lrat",
            str(spec_path),
            "--function",
            fn_name,
            "--receipt",
            str(receipt_path),
            "--timeout-ms",
            str(timeout_ms),
            "--json",
        ],
        timeout=180,
    )
    vl_wall_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if rc_vl != 0 or not isinstance(rep_vl, dict) or rep_vl.get("status") != "VERIFIED_LRAT":
        raise RuntimeError(f"[{name}] verify-lrat failed (rc={rc_vl}): {rep_vl} | {err_vl}")

    # 4. Parse QASM3 header metrics cleanly
    qasm_text = qasm3_path.read_text(encoding="utf-8")
    qasm_metrics = parse_qasm3_header_metrics(qasm_text)

    # 5. Parse receipt JSON details
    receipt_obj = json.loads(receipt_path.read_text(encoding="utf-8"))

    return {
        "name": name,
        "function": fn_name,
        "spec_path": f"specs/{name}.axiom",
        "qualtran_path": f"qualtran/{name}.py",
        "qasm3_path": f"qasm3/{name}.qasm",
        "receipt_path": f"receipts/{name}.lrat.json",
        "compile_qualtran": rep_qt,
        "compile_qasm3": rep_q3,
        "verify_lrat": rep_vl,
        "verify_lrat_wall_ms": vl_wall_ms,
        "qasm_metrics": qasm_metrics,
        "receipt_size_bytes": receipt_path.stat().st_size,
        "receipt_summary": {
            "status": receipt_obj.get("status"),
            "certification_level": receipt_obj.get("certification_level"),
            "solver_used": receipt_obj.get("solver_used"),
            "total_rup_steps": receipt_obj.get("total_rup_steps", rep_vl.get("total_rup_steps")),
            "total_rat_steps": receipt_obj.get("total_rat_steps", rep_vl.get("total_rat_steps", 0)),
            "tcb_verify_latency_us": receipt_obj.get("tcb_verify_latency_us"),
            "binwire_fn_hash_hex": receipt_obj.get("binwire_fn_hash_hex")
            or rep_vl.get("binwire_fn_hash_hex"),
            "receipt_blake3_hex": receipt_obj.get("receipt_blake3_hex")
            or rep_vl.get("receipt_blake3_hex"),
        },
    }


def parse_qasm3_header_metrics(qasm_text: str) -> dict[str, Any]:
    """Extract metrics embedded in AXIOM's normative OpenQASM 3.0 header comments + exact gate count."""
    import re

    metrics: dict[str, Any] = {}
    m_in = re.search(r"inputs=q\[(\d+)\.\.(\d+)\]", qasm_text)
    m_out = re.search(r"outputs=q\[(\d+)\.\.(\d+)\]", qasm_text)
    m_anc = re.search(r"ancillas=q\[(\d+)\.\.(\d+)\]", qasm_text)
    m_q = re.search(r"qubit\[(\d+)\]\s+q;", qasm_text)
    if m_in:
        metrics["input_qubits"] = int(m_in.group(2)) - int(m_in.group(1))
    else:
        metrics["input_qubits"] = 0
    if m_out:
        metrics["output_qubits"] = int(m_out.group(2)) - int(m_out.group(1))
    if m_anc:
        metrics["ancilla_qubits"] = int(m_anc.group(2)) - int(m_anc.group(1))
    else:
        metrics["ancilla_qubits"] = 0
    if m_q:
        metrics["total_qubits"] = int(m_q.group(1))
    else:
        metrics["total_qubits"] = (
            metrics.get("input_qubits", 0)
            + metrics.get("output_qubits", 0)
            + metrics.get("ancilla_qubits", 0)
        )

    m_tof = re.search(r"toffoli=(\d+)\s*\(depth=(\d+)\)", qasm_text)
    if m_tof:
        metrics["toffoli_count"] = int(m_tof.group(1))
        metrics["toffoli_depth"] = int(m_tof.group(2))
    m_cn = re.search(r"cnot=(\d+)\s*\(depth=(\d+)\)", qasm_text)
    if m_cn:
        metrics["cnot_count"] = int(m_cn.group(1))
        metrics["cnot_depth"] = int(m_cn.group(2))
    m_x = re.search(r"\bx=(\d+)", qasm_text)
    if m_x:
        metrics["x_count"] = int(m_x.group(1))
    m_t = re.search(r"total_t_count=(\d+)", qasm_text)
    if m_t:
        metrics["total_t_count"] = int(m_t.group(1))
    m_agz = re.search(r"ancilla_garbage_zero\s*=\s*(true|false)", qasm_text)
    if m_agz:
        metrics["ancilla_garbage_zero"] = m_agz.group(1) == "true"

    # Cross-check live gate counts directly from QASM3 body lines
    ccx = sum(1 for ln in qasm_text.splitlines() if ln.strip().startswith("ccx "))
    cx = sum(1 for ln in qasm_text.splitlines() if ln.strip().startswith("cx "))
    xg = sum(1 for ln in qasm_text.splitlines() if ln.strip().startswith("x "))
    metrics["parsed_ccx"] = ccx
    metrics["parsed_cx"] = cx
    metrics["parsed_x"] = xg
    assert metrics.get("toffoli_count", ccx) == ccx, f"Header/body CCX mismatch: {metrics}"
    assert metrics.get("cnot_count", cx) == cx, f"Header/body CX mismatch: {metrics}"
    assert metrics.get("x_count", xg) == xg, f"Header/body X mismatch: {metrics}"
    metrics["toffoli_count"] = ccx
    metrics["cnot_count"] = cx
    metrics["x_count"] = xg
    metrics["total_t_count"] = 4 * ccx
    return metrics


def simulate_qasm3_basis(qasm_text: str, inp_int: int, in_qubits: int, out_qubits: int, total_qubits: int) -> tuple[int, int, bool]:
    """Exact classical bit-vector simulation of Bennett {x, cx, ccx} OpenQASM 3.0 circuit."""
    import re

    state = [0] * total_qubits
    for i in range(in_qubits):
        state[i] = (inp_int >> i) & 1

    re_x = re.compile(r"^x\s+q\[(\d+)\];$")
    re_cx = re.compile(r"^cx\s+q\[(\d+)\],\s*q\[(\d+)\];$")
    re_ccx = re.compile(r"^ccx\s+q\[(\d+)\],\s*q\[(\d+)\],\s*q\[(\d+)\];$")

    for raw in qasm_text.splitlines():
        ln = raw.strip()
        if not ln or ln.startswith("//") or ln.startswith("OPENQASM") or ln.startswith("include") or ln.startswith("qubit"):
            continue
        m = re_ccx.match(ln)
        if m:
            c1, c2, t = int(m.group(1)), int(m.group(2)), int(m.group(3))
            state[t] ^= state[c1] & state[c2]
            continue
        m = re_cx.match(ln)
        if m:
            c, t = int(m.group(1)), int(m.group(2))
            state[t] ^= state[c]
            continue
        m = re_x.match(ln)
        if m:
            t = int(m.group(1))
            state[t] ^= 1
            continue

    inp_after = sum(state[i] << i for i in range(in_qubits))
    out_val = sum(state[in_qubits + i] << i for i in range(out_qubits))
    anc_clean = all(state[i] == 0 for i in range(in_qubits + out_qubits, total_qubits))
    return inp_after, out_val, anc_clean
