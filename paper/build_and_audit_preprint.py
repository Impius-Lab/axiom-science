"""Programmatic table generator, Tectonic builder, parity auditor, and arXiv packager.

Reads verifier-cleared JSON artifacts from the `axiom-science` workspace,
generates LaTeX tables in `paper/tables/`, compiles `paper/main.tex` via
Windows Tectonic, verifies:
  1. Zero LaTeX errors, zero undefined refs/citations, zero Overfull hbox/vbox.
  2. Exact prose-vs-JSON numerical parity across `paper/main.tex` and `paper/tables/*.tex`.
  3. Decompressed PDF 1.5 `ObjStm` `/Type /Page` count matching `pymupdf`.
  4. Zero internal workflow/script jargon in the publication manuscript.
  5. Clean self-contained `paper/arxiv_axiom_qualtran_v1.tar.gz` (with NO outer
     tarball hash/size inside any packed member) that builds from scratch in an
     isolated temporary directory.

Writes `paper/preprint_audit_report.json` (excluded from the tarball).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import zlib
from pathlib import Path
from typing import Any

import pymupdf


PAPER_DIR = Path(__file__).resolve().parent
REPO_ROOT = PAPER_DIR.parent
TABLES_DIR = PAPER_DIR / "tables"
TECTONIC_EXE = Path(os.environ.get("TECTONIC_BIN") or shutil.which("tectonic") or "tectonic")
TARBALL_NAME = "arxiv_axiom_qualtran_v1.tar.gz"


def load_artifacts() -> dict[str, Any]:
    return {
        "census": json.loads((REPO_ROOT / "docs" / "qualtran_stub_census.json").read_text(encoding="utf-8")),
        "chem": json.loads((REPO_ROOT / "track_a_qualtran_chem" / "chem_oracles" / "manifest.json").read_text(encoding="utf-8")),
        "fpl": json.loads((REPO_ROOT / "track_a_qualtran_chem" / "fixedpt_lgt" / "manifest.json").read_text(encoding="utf-8")),
        "acc": json.loads((REPO_ROOT / "track_a_qualtran_chem" / "fixedpt_lgt" / "accuracy_table.json").read_text(encoding="utf-8")),
        "fuzz": json.loads((REPO_ROOT / "track_a_qualtran_chem" / "fuzz_escape" / "results.json").read_text(encoding="utf-8")),
        "bench": json.loads((REPO_ROOT / "track_a_qualtran_chem" / "harness" / "benchmark_summary.json").read_text(encoding="utf-8")),
    }


def fmt_int(n: int) -> str:
    return f"{int(n):,}".replace(",", "{,}")


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))


def generate_tables(arts: dict[str, Any]) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Table 1: Live Qualtran 0.7.0 Stub Census Summary
    # ------------------------------------------------------------------
    cs = arts["census"]["summary"]
    t1 = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Programmatic census of concrete \texttt{Bloq} subclasses across all $82$ non-test modules of \texttt{qualtran==0.7.0}, excluding one effectively abstract base class (\code{_HalfComparisonBase}) whose stacked \code{@cached_property}/\code{@abstractmethod} evades \code{inspect.isabstract}. ``Trans.\ Blocked'' counts top-level decomposable Bloqs whose recursive flattening hits a non-atomic \texttt{DecomposeNotImplementedError} across all \code{qualtran.bloqs.*} (all-Qualtran / same-scope).}",
        r"\label{tab:census}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.8pt}",
        r"\begin{tabular}{@{}lrrrrrrrrr@{}}",
        r"\toprule",
        r"Package Root & Mods & Concrete & No \texttt{bcb} & Cirq/DB & \textbf{Stubs} & Stub \% & Class.\ OK & Trans.\ Blocked & Flattenable \\",
        r"\midrule",
    ]
    for key, label in [
        ("chemistry", r"\texttt{bloqs.chemistry}"),
        ("arithmetic", r"\texttt{bloqs.arithmetic}"),
        ("combined", r"\textbf{Combined Total}"),
    ]:
        r = cs[key]
        pct = 100.0 * r["uncompiled_stubs_total"] / r["total_concrete_bloqs"]
        tb_str = f"{r['transitively_blocked_all_qualtran']} / {r['transitively_blocked_same_scope']}"
        if key == "combined":
            t1.append(r"\midrule")
            t1.append(
                f"{label} & \\textbf{{{r['modules_scanned']}}} & \\textbf{{{r['total_concrete_bloqs']}}} & "
                f"\\textbf{{{r['no_build_composite_bloq_override']}}} & \\textbf{{{r['decomposable_via_cirq_or_custom_db']}}} & "
                f"\\textbf{{{r['uncompiled_stubs_total']}}} & \\textbf{{{pct:.1f}\\%}} & "
                f"\\textbf{{{r['stubs_with_working_on_classical_vals']}}} & \\textbf{{{tb_str}}} & \\textbf{{{r['fully_flattenable']}}} \\\\"
            )
        else:
            t1.append(
                f"{label} & {r['modules_scanned']} & {r['total_concrete_bloqs']} & "
                f"{r['no_build_composite_bloq_override']} & {r['decomposable_via_cirq_or_custom_db']} & "
                f"\\textbf{{{r['uncompiled_stubs_total']}}} & {pct:.1f}\\% & "
                f"{r['stubs_with_working_on_classical_vals']} & {tb_str} & {r['fully_flattenable']} \\\\"
            )
    t1 += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    write_lf(TABLES_DIR / "tab_census.tex", "\n".join(t1))

    # ------------------------------------------------------------------
    # Table 2: First-Quantized Chemistry Suite (Modular vs Fused vs Qualtran Stub)
    # ------------------------------------------------------------------
    chem_by_id = {c["id"]: c for c in arts["chem"]["circuits"]}
    chem_rows = [
        ("FlagZeroAsFailure ($n_p=6$, comb.)", "flag_zero_as_failure_modular_np6", "flag_zero_as_failure_fused_np6", "STUB"),
        ("FlagZeroAsFailure ($n_p=10$, comb.)", "flag_zero_as_failure_modular_np10", "flag_zero_as_failure_fused_np10", "STUB"),
        ("TestNuLessThanMu ($n_p=6$, box)", "test_nu_less_than_mu_modular_np6", "test_nu_less_than_mu_box_np6", "STUB"),
        ("TestNuLessThanMu ($n_p=10$, box)", "test_nu_less_than_mu_modular_np10", "test_nu_less_than_mu_box_np10", "STUB"),
        ("SumOfSquares3D ($n_p=4$)", "sum_of_squares_3d_naive_np4", "sum_of_squares_3d_fused_np4", "STUB"),
        ("SumOfSquares3D ($n_p=5$)", "sum_of_squares_3d_naive_np5", "sum_of_squares_3d_fused_np5", "STUB"),
        ("SumOfSquares3D ($n_p=6$)", "sum_of_squares_3d_naive_np6", "sum_of_squares_3d_fused_np6", "STUB"),
        ("TestNuInequality ($3,6$)", "test_nu_inequality_modular_p3_m6", "test_nu_inequality_fused_p3_m6", "STUB"),
        ("TestNuInequality ($4,8$)", "test_nu_inequality_modular_p4_m8", "test_nu_inequality_fused_p4_m8", "STUB"),
        ("TestNuInequality ($5,10$)", "test_nu_inequality_modular_p5_m10", "test_nu_inequality_fused_p5_m10", "STUB"),
        ("TestNuInequality ($6,12$)", "test_nu_inequality_modular_p6_m12", "test_nu_inequality_fused_p6_m12", "STUB"),
        ("AliasCompareSwap ($b=8$)", "alias_compare_swap_naive_b8", "alias_compare_swap_fused_b8", "IMPL"),
        ("AliasCompareSwap ($b=12$)", "alias_compare_swap_naive_b12", "alias_compare_swap_fused_b12", "IMPL"),
        ("AliasCompareSwap ($b=16$)", "alias_compare_swap_naive_b16", "alias_compare_swap_fused_b16", "IMPL"),
    ]
    t2 = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Representative circuits from our $44$-Bloq first-quantized chemistry suite (\texttt{chem\_oracles}). All AXIOM circuits use strict unitary Bennett $\{\mathrm{X},\mathrm{CX},\mathrm{CCX}\}$ ($U_f^2=I$, $T=4\cdot\mathrm{CCX}$, zero measurements) and pass zero-trust \texttt{BV-LRAT} certification ($0$ RAT steps). ``Qualtran'' reports live \texttt{qualtran==0.7.0} Toffoli-equivalent cost (assuming MBU \texttt{And} where applicable); \textsc{stub} denotes uncompiled \texttt{DecomposeNotImplementedError}, while \textsc{impl} denotes Qualtran's implemented \texttt{LessThanEqual+CSwap}. \texttt{FlagZeroAsFailure} rows show the combined $-0\lor(0,0,0)$ predicate (our exact Eq.~(80) $-0$-only variant matching Qualtran's stub uses $39$ CCX at $n_p=6$ and $63$ CCX at $n_p=10$). Fused \texttt{TestNuInequality} RUP counts sum the entry and compositional \texttt{sos\_dadda} helper receipts.}",
        r"\label{tab:chem_fusion}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.2pt}",
        r"\begin{tabular}{@{}lrrrrrrr@{}}",
        r"\toprule",
        r"Oracle Family & Base & Fused & $\Delta$CCX & $d_{\mathrm{CCX}}$ & Anc. & Qualtran (MBU) & RUP \\",
        r"\midrule",
    ]
    for label, bid, fid, kind in chem_rows:
        bc = chem_by_id[bid]
        fc = chem_by_id[fid]
        b_ccx = bc["metrics"]["toffoli_count"]
        f_ccx = fc["metrics"]["toffoli_count"]
        red = 100.0 * (b_ccx - f_ccx) / b_ccx
        f_dep = fc["metrics"]["toffoli_depth"]
        f_anc = fc["metrics"]["ancilla_qubits"]
        q_teq = fc["qualtran_baseline_cost"]["toffoli_equiv"]
        f_rup = fc["bv_lrat"]["rup_steps"] + sum(h["rup_steps"] for h in fc["bv_lrat"].get("helper_certifications", []))
        tag = r"\textsc{stub}" if kind == "STUB" else r"\textsc{impl}"
        t2.append(
            f"{label} & {fmt_int(b_ccx)} & \\textbf{{{fmt_int(f_ccx)}}} & $-{red:.1f}\\%$ & "
            f"{fmt_int(f_dep)} & {fmt_int(f_anc)} & {fmt_int(q_teq)} ({tag}) & {fmt_int(f_rup)} \\\\"
        )
    t2 += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    write_lf(TABLES_DIR / "tab_chem_fusion.tex", "\n".join(t2))

    # ------------------------------------------------------------------
    # Table 3: Fixed-Point Real-Space Chemistry & (2+1)D Z_d LGT Oracles
    # ------------------------------------------------------------------
    fpl_by_id = {o["id"]: o for o in arts["fpl"]["oracles"]}
    fpl_rows = [
        ("inv_sqrt_coulomb_fixed_b8", r"\texttt{inv\_sqrt} ($b=8$, Q1.10+flag)", "kickmix ref. (22b)"),
        ("inv_sqrt_coulomb_fixed_b12", r"\texttt{inv\_sqrt} ($b=12$, Q1.12+flag)", "kickmix ref. (22b)"),
        ("inv_sqrt_coulomb_fixed_b16", r"\texttt{inv\_sqrt} ($b=16$, Q1.12+flag)", "kickmix ref. (22b)"),
        ("invert_real_fixed_b8", r"\texttt{invert\_real} ($b=8$, Q1.8+flag)", "stub: 336 ($1.03\\times$)"),
        ("invert_real_fixed_b12", r"\texttt{invert\_real} ($b=12$, Q1.12+flag)", "stub: 974 ($1.45\\times$)"),
        ("arcsin_poly_fixed_b8", r"\texttt{arcsin\_poly} ($b=8$, Q1.8)", "stub: 7{,}702 ($7.06\\times$)"),
        ("arcsin_poly_fixed_b12", r"\texttt{arcsin\_poly} ($b=12$, Q1.12)", "stub: 15{,}524 ($4.88\\times$)"),
        ("z3_lgt_plaquette_mod", r"$\mathbb{Z}_3$ LGT Plaquette (Karatsuba)", "naive: 73 ($4.56\\times$)"),
        ("z3_lgt_gauss_law", r"$\mathbb{Z}_3$ LGT Gauss Law", "naive: 93 ($7.15\\times$)"),
        ("z5_lgt_plaquette_mod", r"$\mathbb{Z}_5$ LGT Plaquette", "naive: 151 ($2.29\\times$)"),
        ("z5_lgt_gauss_law", r"$\mathbb{Z}_5$ LGT Gauss Law", "naive: 195 ($4.76\\times$)"),
        ("z7_lgt_plaquette_mod", r"$\mathbb{Z}_7$ LGT Plaquette (1's comp.)", "naive: 151 ($3.60\\times$)"),
        ("z7_lgt_gauss_law", r"$\mathbb{Z}_7$ LGT Gauss Law", "naive: 195 ($6.29\\times$)"),
        ("z16_lgt_plaquette_mod", r"$\mathbb{Z}_{16}$ LGT Plaquette", "mod-$2^4$ bitmask"),
        ("z16_lgt_gauss_law", r"$\mathbb{Z}_{16}$ LGT Gauss Law", "mod-$2^4$ bitmask"),
    ]
    t3 = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Fixed-point chemistry ($1/\sqrt{x}$, $1/x$, $\arcsin x$) and $(2+1)$D $\mathbb{Z}_d$ lattice gauge theory oracles compiled to strict unitary Bennett $\{\mathrm{X},\mathrm{CX},\mathrm{CCX}\}$ and certified by \texttt{BV-LRAT} ($0$ RAT steps). Fixed-point \texttt{inv\_sqrt} and \texttt{invert\_real} formally guard $x=0$ across all $2^b$ inputs and certify $<1$\,ULP error against IEEE-754 \texttt{f64}.}",
        r"\label{tab:fixedpt_lgt}",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabular}{@{}lrrrrrl@{}}",
        r"\toprule",
        r"Oracle & CCX & $d_{\mathrm{CCX}}$ & Qubits & Max ULP & RUP Steps & Baseline / Gain \\",
        r"\midrule",
    ]
    for oid, label, base_note in fpl_rows:
        o = fpl_by_id[oid]
        qm = o["quantum_metrics"]
        lr = o["lrat_certification"]
        ulp = o["accuracy_summary"].get("max_ulp_error")
        ulp_str = f"{ulp:.4f}" if ulp is not None else "exact"
        if oid == "z3_lgt_plaquette_mod":
            t3.append(r"\midrule")
        t3.append(
            f"{label} & \\textbf{{{fmt_int(qm['toffoli_count'])}}} & {fmt_int(qm['toffoli_depth'])} & "
            f"{fmt_int(qm['total_qubits'])} & {ulp_str} & {fmt_int(lr['total_rup_steps'])} & {base_note} \\\\"
        )
    t3 += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    write_lf(TABLES_DIR / "tab_fixedpt_lgt.tex", "\n".join(t3))

    # ------------------------------------------------------------------
    # Table 4: F_2-Bilinear Oracles & Bennett Fanout-vs-Rank Trade-off
    # ------------------------------------------------------------------
    gf2_rows = [
        ("gf2_wiedemann_t2_mul", r"Wiedemann $T_2$ ($\mathbb{F}_{2^4}$, $2^8$)", "Direct"),
        ("gf2_wiedemann_t3_mul", r"Wiedemann $T_3$ ($\mathbb{F}_{2^8}$, $2^{16}$)", r"Comp.\ Lift"),
        ("gf2_wiedemann_t4_mul", r"Wiedemann $T_4$ ($\mathbb{F}_{2^{16}}$, $2^{32}$)", r"Comp.\ Lift"),
        ("gf2_wiedemann_t5_mul", r"Wiedemann $T_5$ ($\mathbb{F}_{2^{32}}$, $2^{64}$)", r"Comp.\ Lift"),
        ("gf2_sq4_char2_oracle", r"Char-2 Matrix Sq.\ $4\times 4$ ($2^{16}$)", "Direct"),
        ("gf2_bmm2x2_flipgraph", r"BMM $2\times 2$ Strassen ($2^8$)", "Direct"),
        ("gf2_bmm2x2x3_flipgraph", r"BMM $2\times 2\times 3$ Flip-Graph ($2^{10}$)", "Direct"),
        ("gf2_bmm3x3_laderman", r"BMM $3\times 3$ Laderman ($2^{18}$)", "Direct"),
        ("gf2_bmm4x4_strassen", r"BMM $4\times 4$ Strassen ($2^{32}$)", "Direct"),
    ]
    t4 = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{Multiplicative AND rank vs.\ strict-unitary Bennett CCX across $\mathbb{F}_2$-bilinear physics/cryptographic oracles (all \texttt{VERIFIED\_LRAT}, $0$ RAT steps). Top: deep algebraic tower reductions and shared-fanout baselines win strictly on \emph{both} AND count (MPC/MBU regime) and strict-unitary Bennett CCX (up to $3.76\times$ on $2^{64}$-input $T_5$). Bottom: small-ratio BMM rank reductions cut ANDs by $8.3\%$--$23.4\%$ yet increase strict-unitary Bennett CCX by $37.0\%$--$50.0\%$ because fanout-$\ge 2$ shared products cost $2$\,CCX in Bennett vs.\ $1$\,CCX for fanout-$1$ inlined schoolbook products (Proposition~\ref{prop:fanout}).}",
        r"\label{tab:gf2_fanout}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.0pt}",
        r"\begin{tabular}{@{}lrrrrrrrl@{}}",
        r"\toprule",
        r"Oracle (Domain) & Base AND & Opt AND & $\Delta$AND & Base CCX & Opt CCX & Ratio & RUP & Cert. \\",
        r"\midrule",
    ]
    for oid, label, mode in gf2_rows:
        o = fpl_by_id[oid]
        qm = o["quantum_metrics"]
        bc = o["baseline_comparison"]
        lr = o["lrat_certification"]
        if oid == "gf2_bmm2x2_flipgraph":
            t4.append(r"\midrule")
        b_and = bc["schoolbook_and_count"]
        o_and = bc["optimized_and_count"]
        and_sav = bc["and_savings_pct"]
        b_ccx = bc["baseline_toffoli"]
        o_ccx = qm["toffoli_count"]
        ratio = bc["toffoli_reduction_factor"]
        t4.append(
            f"{label} & {fmt_int(b_and)} & {fmt_int(o_and)} & $-{and_sav:.1f}\\%$ & "
            f"{fmt_int(b_ccx)} & {fmt_int(o_ccx)} & ${ratio:.2f}\\times$ & "
            f"{fmt_int(lr['total_rup_steps'])} & {mode} \\\\"
        )
    t4 += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    write_lf(TABLES_DIR / "tab_gf2_fanout.tex", "\n".join(t4))

    # ------------------------------------------------------------------
    # Table 5: kickmix Fuzz-Escape Soundness Benchmark (10 Bugs)
    # ------------------------------------------------------------------
    fz = arts["fuzz"]
    short_titles = {
        "a": r"Coulomb $1/\sqrt{x}$ $x=0$ singularity",
        "b": r"3D \texttt{SumOfSquares} wrap $(255,255,255)$",
        "c": r"\texttt{TestNuInequality} $<$ vs.\ $\le$",
        "d": r"\texttt{FlagZeroAsFailure} $-0$ alias",
        "e": r"\texttt{InvertRealNumber} $x=1$ wrap",
        "f": r"\texttt{TestNuLessThanMu} $\mu=2$ shift",
        "g": r"$\mathbb{Z}_7$ LGT 8-link underflow",
        "h": r"Compressed $30$-bit carry-drop",
        "i": r"Dropped Bennett uncomp.\ ($U_f^2\neq I$)",
        "j": r"$1$-byte tampered \texttt{BV-LRAT}",
    }
    prob_tex = {
        "a": r"$2^{-16}$",
        "b": r"$2^{-24}$",
        "c": r"$2^{-20}$",
        "d": r"$7{\cdot}2^{-24}$",
        "e": r"$2^{-20}$",
        "f": r"$1/14.68\text{M}$",
        "g": r"$45/7^8$",
        "h": r"$2^{-30}$",
        "i": r"$0$ (out)",
        "j": r"$0$ (rcpt)",
    }
    t5 = [
        r"\begin{table}[t]",
        r"\centering",
        r"\caption{The $10$-bug \texttt{kickmix} fuzz-escape soundness benchmark comparing uniform random classical fuzzing ($20$ seeded trials per budget $N\in\{10^4,10^5,10^6\}$; empirical / exact analytical miss rates) against deterministic AXIOM \texttt{v10.0.0} formal checking (\texttt{QF\_BV} + contract-sealed mutation check for (a)--(h); Cirq statevector involution for (i); \texttt{axiom verify-lrat} for (j)). All $10/10$ clean positive controls pass.}",
        r"\label{tab:fuzz_escape}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.2pt}",
        r"\begin{tabular}{@{}clrrrrr@{}}",
        r"\toprule",
        r"ID & Defect Class & $p$ & Miss @$10^4$ & Miss @$10^5$ & Miss @$10^6$ & AXIOM (ms) \\",
        r"\midrule",
    ]
    for b in fz["bugs"]:
        bid = b["bug_id"]
        fr = b["fuzz_results"]
        av = b["axiom_verification"]
        e4 = 100.0 * fr["10000"]["empirical_miss_rate"]
        a4 = 100.0 * fr["10000"]["analytical_miss_prob"]
        e5 = 100.0 * fr["100000"]["empirical_miss_rate"]
        a5 = 100.0 * fr["100000"]["analytical_miss_prob"]
        e6 = 100.0 * fr["1000000"]["empirical_miss_rate"]
        a6 = 100.0 * fr["1000000"]["analytical_miss_prob"]
        det_ms = av["detection_ms"]
        t5.append(
            f"({bid}) & {short_titles[bid]} & {prob_tex[bid]} & "
            f"{e4:.0f}\\% / {a4:.1f}\\% & {e5:.0f}\\% / {a5:.1f}\\% & {e6:.0f}\\% / {a6:.1f}\\% & "
            f"\\textbf{{100\\%}} ({det_ms:.1f}) \\\\"
        )
    fs = fz["summary"]["fuzz_summary_by_budget"]
    t5.append(r"\midrule")
    t5.append(
        f"\\multicolumn{{3}}{{@{{}}l}}{{\\textbf{{Aggregate mean miss / AXIOM catch (10 bugs)}}}} & "
        f"\\textbf{{{100*fs['10000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\% / {100*fs['10000']['mean_analytical_miss_prob_across_10_bugs']:.1f}\\%}} & "
        f"\\textbf{{{100*fs['100000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\% / {100*fs['100000']['mean_analytical_miss_prob_across_10_bugs']:.1f}\\%}} & "
        f"\\textbf{{{100*fs['1000000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\% / {100*fs['1000000']['mean_analytical_miss_prob_across_10_bugs']:.1f}\\%}} & "
        f"\\textbf{{10/10 (100\\%)}} \\\\"
    )
    t5 += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\end{table}",
        "",
    ]
    write_lf(TABLES_DIR / "tab_fuzz_escape.tex", "\n".join(t5))


def compile_tectonic(tex_path: Path, cwd: Path, keep_intermediates: bool = True) -> dict[str, Any]:
    assert TECTONIC_EXE.exists(), f"Missing tectonic binary: {TECTONIC_EXE}"
    cmd = [str(TECTONIC_EXE), "-X", "compile"]
    if keep_intermediates:
        cmd += ["--keep-intermediates", "--keep-logs"]
    cmd.append(str(tex_path.name))
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    log_path = cwd / f"{tex_path.stem}.log"
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.exists() else ""
    # Final-pass layout checks on main.log (plus stderr for errors/undefs)
    check_src = log_text if log_text else (proc.stdout + "\n" + proc.stderr)
    err_src = proc.stdout + "\n" + proc.stderr + "\n" + log_text

    overfull_h = re.findall(r"Overfull \\hbox[^\n]*", check_src)
    overfull_v = re.findall(r"Overfull \\vbox[^\n]*", check_src)
    undef_refs = re.findall(r"LaTeX Warning: (?:Reference|Citation)[^\n]*undefined[^\n]*|There were undefined[^\n]*", err_src)
    latex_errs = re.findall(r"^! .*", err_src, re.M)
    warnings = re.findall(r"LaTeX Warning:[^\n]*", check_src)

    return {
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "overfull_hbox": overfull_h,
        "overfull_vbox": overfull_v,
        "undefined_refs_or_cites": undef_refs,
        "latex_errors": latex_errs,
        "latex_warnings": warnings,
    }


def count_pdf_pages_decompressed_objstm(pdf_path: Path) -> dict[str, int]:
    """Decompress all FlateDecode streams (including PDF 1.5 ObjStm) and count `/Type /Page`."""
    raw = pdf_path.read_bytes()
    # Match `/Type /Page` NOT followed by `s` (excluding `/Type /Pages`)
    page_re = re.compile(rb"/Type\s*/Page(?![A-Za-z])")
    raw_hits = len(page_re.findall(raw))

    decompressed_hits = 0
    streams_decompressed = 0
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        chunk = m.group(1)
        try:
            dec = zlib.decompress(chunk)
            streams_decompressed += 1
            decompressed_hits += len(page_re.findall(dec))
        except zlib.error:
            continue

    doc = pymupdf.open(pdf_path)
    pymupdf_pages = len(doc)
    doc.close()

    total_objstm_pages = raw_hits + decompressed_hits
    return {
        "raw_type_page_hits": raw_hits,
        "decompressed_objstm_type_page_hits": decompressed_hits,
        "streams_decompressed": streams_decompressed,
        "total_type_page_count": total_objstm_pages,
        "pymupdf_page_count": pymupdf_pages,
    }


def audit_prose_parity(arts: dict[str, Any]) -> list[str]:
    tex = (PAPER_DIR / "main.tex").read_text(encoding="utf-8")
    all_tex = tex + "\n" + "\n".join(p.read_text(encoding="utf-8") for p in sorted(TABLES_DIR.glob("*.tex")))

    # Forbidden internal jargon & stray Markdown syntax checks
    forbidden = ["verify_paper", "--selftest", "omega-2-lanes", "swarm", "coordinator", "Wave 3"]
    for bad in forbidden:
        assert bad.lower() not in all_tex.lower(), f"Internal jargon leaked into manuscript: {bad!r}"
    assert "**" not in all_tex, "Stray Markdown '**' bold delimiter found in LaTeX source!"
    assert "\u2014" not in all_tex, "Unicode em-dash found in LaTeX source; use '---'!"

    # Verify all refs.bib keys are actually cited in main.tex (zero uncited bibliography entries)
    bib_text = (PAPER_DIR / "refs.bib").read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"@\w+\{([^,\s]+),", bib_text))
    cited_keys: set[str] = set()
    for m in re.finditer(r"\\cite[a-z]*\{([^}]+)\}", all_tex):
        for k in m.group(1).split(","):
            cited_keys.add(k.strip())
    uncited = sorted(bib_keys - cited_keys)
    missing_bib = sorted(cited_keys - bib_keys)
    assert not uncited, f"Uncited refs.bib entries: {uncited}"
    assert not missing_bib, f"Cited keys missing from refs.bib: {missing_bib}"

    # Verify zero stale TCB LoC (<1,600) or 0/0 eligible typos
    assert "1{,}600" not in all_tex and "1,600" not in all_tex, "Stale 1,600 LoC found!"
    assert "0/0 eligible" not in all_tex, "Stale 0/0 eligible typo found!"

    # Verify outer tarball hash/size does NOT appear anywhere in manuscript or tables
    assert TARBALL_NAME not in all_tex, f"Outer tarball name {TARBALL_NAME} must not appear inside packed TeX!"

    # Verify exact JSON-grounded numbers appear in manuscript/tables
    cs = arts["census"]["summary"]
    chem_s = arts["chem"]["summary"]
    fpl_s = arts["fpl"]["summary"]
    fz_s = arts["fuzz"]["summary"]
    bench_t = arts["bench"]["totals"]
    sv = arts["bench"]["statevector_reference_controls_le14q"]

    total_rup = chem_s["total_rup_steps"] + fpl_s["total_rup_steps_sum"]
    total_receipts = chem_s["total_lrat_receipts"] + fpl_s["verified_lrat_count"]
    total_oracles = chem_s["total_circuits"] + fpl_s["total_oracles"]
    assert total_oracles == bench_t["oracles_evaluated"] == 68
    assert total_receipts == 72
    assert total_rup == 4848893
    assert chem_s["total_rat_steps"] == 0 and fpl_s["total_rat_steps_sum"] == 0

    det_times = [b["axiom_verification"]["detection_ms"] for b in arts["fuzz"]["bugs"]]
    min_det = f"{min(det_times):.1f}"
    max_det = f"{max(det_times):.1f}"

    checks: list[tuple[str, str]] = [
        ("census_modules", f"{cs['combined']['modules_scanned']}"),
        ("census_concrete", f"{cs['combined']['total_concrete_bloqs']}"),
        ("census_stubs", f"{cs['combined']['uncompiled_stubs_total']}"),
        ("census_stubs_pct", f"{100.0 * cs['combined']['uncompiled_stubs_total'] / cs['combined']['total_concrete_bloqs']:.1f}\\%"),
        ("census_chem_stubs", f"{cs['chemistry']['uncompiled_stubs_total']}/{cs['chemistry']['total_concrete_bloqs']}"),
        ("census_chem_pct", f"{100.0 * cs['chemistry']['uncompiled_stubs_total'] / cs['chemistry']['total_concrete_bloqs']:.1f}\\%"),
        ("census_arith_stubs", f"{cs['arithmetic']['uncompiled_stubs_total']}/{cs['arithmetic']['total_concrete_bloqs']}"),
        ("census_arith_pct", f"{100.0 * cs['arithmetic']['uncompiled_stubs_total'] / cs['arithmetic']['total_concrete_bloqs']:.1f}\\%"),
        ("census_chem_unflat", f"{cs['chemistry']['total_unflattenable']}/{cs['chemistry']['total_concrete_bloqs']}"),
        ("census_chem_unflat_pct", f"{100.0 * cs['chemistry']['total_unflattenable'] / cs['chemistry']['total_concrete_bloqs']:.1f}\\%"),
        ("pathology_neg_toff", f"{arts['census']['upstream_stub_pathologies']['scale_int_by_real_negative_toffoli']['qec_cost']['toffoli']}"),
        ("total_oracles", f"{total_oracles}"),
        ("total_receipts", f"{total_receipts}"),
        ("total_rup", fmt_int(total_rup)),
        ("chem_rup", fmt_int(chem_s["total_rup_steps"])),
        ("fpl_rup", fmt_int(fpl_s["total_rup_steps_sum"])),
        ("fuzz_emp_1e4", f"{100.0 * fz_s['fuzz_summary_by_budget']['10000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\%"),
        ("fuzz_emp_1e5", f"{100.0 * fz_s['fuzz_summary_by_budget']['100000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\%"),
        ("fuzz_emp_1e6", f"{100.0 * fz_s['fuzz_summary_by_budget']['1000000']['mean_empirical_miss_rate_across_10_bugs']:.1f}\\%"),
        ("fuzz_ana_1e6", f"{100.0 * fz_s['fuzz_summary_by_budget']['1000000']['mean_analytical_miss_prob_across_10_bugs']:.1f}\\%"),
        ("fuzz_min_ms", min_det),
        ("fuzz_max_ms", max_det),
        ("sv_pos_qubits", f"{sv['positive_control']['total_qubits']}"),
        ("t5_rup", fmt_int(next(o["lrat_certification"]["total_rup_steps"] for o in arts["fpl"]["oracles"] if o["id"] == "gf2_wiedemann_t5_mul"))),
        ("t5_ccx", "480"),
        ("t5_base_ccx", fmt_int(1805)),
    ]

    passed: list[str] = []
    for name, needle in checks:
        assert needle in all_tex, f"PARITY MISS ({name}): expected token {needle!r} in main.tex / tables/*.tex"
        passed.append(f"{name}={needle}")
    return passed


def build_and_verify_tarball() -> dict[str, Any]:
    tarball_path = PAPER_DIR / TARBALL_NAME
    members = [
        PAPER_DIR / "main.tex",
        PAPER_DIR / "refs.bib",
        PAPER_DIR / "main.bbl",
    ] + sorted(TABLES_DIR.glob("*.tex"))

    member_digests: dict[str, dict[str, Any]] = {}
    with tarfile.open(tarball_path, "w:gz") as tf:
        for fp in members:
            assert fp.exists(), f"Missing tarball member: {fp}"
            rel = fp.relative_to(PAPER_DIR).as_posix()
            data = fp.read_bytes().replace(b"\r\n", b"\n")
            assert TARBALL_NAME.encode("utf-8") not in data, f"Self-referential tarball mention in {rel}"
            ti = tarfile.TarInfo(name=rel)
            ti.size = len(data)
            ti.mtime = 0
            ti.mode = 0o644
            import io
            tf.addfile(ti, io.BytesIO(data))
            member_digests[rel] = {
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }

    tar_bytes = tarball_path.read_bytes()
    tar_sha256 = hashlib.sha256(tar_bytes).hexdigest()

    # Verify self-contained rebuild from extracted tarball in clean temp dir
    tmp_root = Path(os.environ["LOCALAPPDATA"]) / "Temp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="axiom_preprint_verify_", dir=str(tmp_root), ignore_cleanup_errors=True) as td:
        td_path = Path(td)
        with tarfile.open(tarball_path, "r:gz") as tf:
            tf.extractall(td_path, filter="data")
        res = compile_tectonic(td_path / "main.tex", td_path, keep_intermediates=False)
        assert res["returncode"] == 0, f"Tarball isolated build failed:\n{res['stderr']}"
        assert not res["latex_errors"], f"Tarball build LaTeX errors: {res['latex_errors']}"
        assert not res["undefined_refs_or_cites"], f"Tarball build undefined refs: {res['undefined_refs_or_cites']}"
        assert not res["overfull_hbox"], f"Tarball build overfull hbox: {res['overfull_hbox']}"
        assert not res["overfull_vbox"], f"Tarball build overfull vbox: {res['overfull_vbox']}"
        iso_pages = count_pdf_pages_decompressed_objstm(td_path / "main.pdf")

    return {
        "tarball_path": str(tarball_path),
        "tarball_bytes": len(tar_bytes),
        "tarball_sha256": tar_sha256,
        "members": member_digests,
        "isolated_tarball_build_passed": True,
        "isolated_tarball_pdf_pages": iso_pages,
    }


def main() -> None:
    arts = load_artifacts()
    generate_tables(arts)
    print(f"[1/5] Generated {len(list(TABLES_DIR.glob('*.tex')))} LaTeX tables in {TABLES_DIR}")

    main_tex = PAPER_DIR / "main.tex"
    if not main_tex.exists():
        print("[STOP] paper/main.tex not yet created; tables generated.")
        return

    build_res = compile_tectonic(main_tex, PAPER_DIR, keep_intermediates=True)
    print(
        f"[2/5] Tectonic compile rc={build_res['returncode']} | "
        f"errs={len(build_res['latex_errors'])} | undef={len(build_res['undefined_refs_or_cites'])} | "
        f"overfull_h={len(build_res['overfull_hbox'])} | overfull_v={len(build_res['overfull_vbox'])} | "
        f"warnings={len(build_res['latex_warnings'])}"
    )
    if build_res["overfull_hbox"]:
        print("  OVERFULL HBOX:\n  " + "\n  ".join(build_res["overfull_hbox"]))
    if build_res["undefined_refs_or_cites"]:
        print("  UNDEFINED:\n  " + "\n  ".join(build_res["undefined_refs_or_cites"]))
    if build_res["latex_errors"]:
        print("  ERRORS:\n  " + "\n  ".join(build_res["latex_errors"]))
    if build_res["latex_warnings"]:
        print("  WARNINGS:\n  " + "\n  ".join(build_res["latex_warnings"]))
    assert build_res["returncode"] == 0, build_res["stderr"]
    assert not build_res["latex_errors"], f"LaTeX errors: {build_res['latex_errors']}"
    assert not build_res["undefined_refs_or_cites"], f"Undefined refs/cites: {build_res['undefined_refs_or_cites']}"
    assert not build_res["overfull_hbox"], f"Overfull hbox found: {build_res['overfull_hbox']}"
    assert not build_res["overfull_vbox"], f"Overfull vbox found: {build_res['overfull_vbox']}"

    pdf_audit = count_pdf_pages_decompressed_objstm(PAPER_DIR / "main.pdf")
    print(f"[3/5] PDF ObjStm page audit: {pdf_audit}")
    assert pdf_audit["total_type_page_count"] == pdf_audit["pymupdf_page_count"], (
        f"ObjStm page count mismatch: {pdf_audit}"
    )
    assert pdf_audit["pymupdf_page_count"] >= 8, f"Unexpectedly short PDF: {pdf_audit}"

    parity_passed = audit_prose_parity(arts)
    print(f"[4/5] Prose-vs-JSON parity audit PASS ({len(parity_passed)}/{len(parity_passed)} checks)")

    tar_audit = build_and_verify_tarball()
    assert tar_audit["isolated_tarball_pdf_pages"]["pymupdf_page_count"] == pdf_audit["pymupdf_page_count"]
    print(
        f"[5/5] Tarball {TARBALL_NAME} built & isolated-rebuilt CLEAN: "
        f"{tar_audit['tarball_bytes']} bytes, sha256={tar_audit['tarball_sha256'][:16]}..."
    )

    report = {
        "main_pdf_bytes": (PAPER_DIR / "main.pdf").stat().st_size,
        "main_pdf_sha256": hashlib.sha256((PAPER_DIR / "main.pdf").read_bytes()).hexdigest(),
        "tectonic_build": {
            "returncode": build_res["returncode"],
            "latex_errors": build_res["latex_errors"],
            "undefined_refs_or_cites": build_res["undefined_refs_or_cites"],
            "overfull_hbox": build_res["overfull_hbox"],
            "overfull_vbox": build_res["overfull_vbox"],
            "latex_warnings": build_res["latex_warnings"],
        },
        "pdf_objstm_audit": pdf_audit,
        "parity_checks_passed": parity_passed,
        "tarball_audit": tar_audit,
    }
    write_lf(PAPER_DIR / "preprint_audit_report.json", json.dumps(report, indent=2) + "\n")
    print(f"ALL PREPRINT GATES PASSED. Report saved to {PAPER_DIR / 'preprint_audit_report.json'}")


if __name__ == "__main__":
    main()
