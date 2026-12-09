"""Minimal reproducible demonstrations and fixed subclasses for two live `qualtran==0.7.0` bugs.

Bug 1 (`ScaleIntByReal` / `NewtonRaphsonApproxInverseSquareRoot`):
  In `qualtran/bloqs/arithmetic/multiplication.py` (line 407), `ScaleIntByReal.build_call_graph`
  evaluates Eq. D8 of arXiv:2007.07391:
      num_toff = r_bitsize * (2 * i_bitsize - 1) - i_bitsize**2
  without validating `r_bitsize >= i_bitsize`. Whenever `i_bitsize > r_bitsize`:
  - `ScaleIntByReal(r, i).signature` silently constructs `QFxp(r, r - i)` with negative `num_frac`.
  - Toffoli cost becomes non-monotonic (decreasing as `i_bitsize` grows) and turns strictly
    negative once `i_bitsize >= 2 * r_bitsize` (e.g., `ScaleIntByReal(12, 24)` returns `-12` Toffolis!).
  - `NewtonRaphsonApproxInverseSquareRoot(x_sq_bitsize, poly_bitsize, target_bitsize)` invokes
    `ScaleIntByReal(self.poly_bitsize, self.x_sq_bitsize)` directly (line 184), causing
    non-monotonic Toffoli counts across first-quantized chemistry widths (`n_p = 4, 6, 8, 10`:
    `1,298 -> 1,298 -> 1,266 -> 1,202`, and `1,158` at `x_sq=24`).

Bug 2 (`ToContiguousIndex.on_classical_vals`):
  In `qualtran/bloqs/arithmetic/conversions/contiguous_index.py` (lines 63, 67-70), register `s`
  is declared `Side.THRU` (used as `Side.THRU` in `thc/prepare.py:447` and `contiguous_index_test.py:31`),
  and `wire_symbol` denotes XOR accumulation (`⊕`), yet `on_classical_vals(self, mu, nu)` omits `s`,
  causing `ToContiguousIndex(4, 8).call_classically(mu=1, nu=2, s=0)` to crash with `TypeError`.

NOTE: This module NEVER mutates the installed `qualtran` package in `.venv`.
"""

from __future__ import annotations

import json
from functools import cached_property
from typing import Dict, Optional, Tuple

import numpy as np
from attrs import frozen
from qualtran import Bloq, QFxp, QInt, QUInt, QAny, Register, Side, Signature
from qualtran.bloqs.arithmetic import Add, MultiplyTwoReals, ScaleIntByReal, SquareRealNumber
from qualtran.bloqs.arithmetic.conversions.contiguous_index import ToContiguousIndex
from qualtran.bloqs.basic_gates import Toffoli
from qualtran.bloqs.chemistry.trotter.grid_ham.inverse_sqrt import (
    NewtonRaphsonApproxInverseSquareRoot,
)
from qualtran.drawing import Text, TextBox, WireSymbol
from qualtran.resource_counting import BloqCountDictT, QECGatesCost, SympySymbolAllocator, get_cost_value
from qualtran.simulation.classical_sim import ClassicalValT
from qualtran.symbolics import SymbolicInt, is_symbolic, smax


# ---------------------------------------------------------------------------
# Proposed Upstream Fixes (standalone subclasses mirroring the unified diffs)
# ---------------------------------------------------------------------------

@frozen
class FixedScaleIntByReal(Bloq):
    """Proposed upstream fix for `ScaleIntByReal` validating `r_bitsize >= i_bitsize`."""

    r_bitsize: SymbolicInt
    i_bitsize: SymbolicInt

    def __attrs_post_init__(self) -> None:
        if not is_symbolic(self.r_bitsize) and self.r_bitsize <= 0:
            raise ValueError(f"r_bitsize must be positive, got {self.r_bitsize}")
        if not is_symbolic(self.i_bitsize) and self.i_bitsize <= 0:
            raise ValueError(f"i_bitsize must be positive, got {self.i_bitsize}")
        if not is_symbolic(self.r_bitsize, self.i_bitsize) and self.r_bitsize < self.i_bitsize:
            raise ValueError(
                f"ScaleIntByReal requires r_bitsize >= i_bitsize (Eq. D8 of arXiv:2007.07391 "
                f"and non-negative QFxp num_frac = r_bitsize - i_bitsize); got "
                f"r_bitsize={self.r_bitsize} < i_bitsize={self.i_bitsize}."
            )

    @property
    def signature(self) -> Signature:
        return Signature(
            [
                Register("real_in", QFxp(self.r_bitsize, self.r_bitsize)),
                Register("int_in", QUInt(self.i_bitsize)),
                Register(
                    "result",
                    QFxp(self.r_bitsize, self.r_bitsize - self.i_bitsize),
                    side=Side.RIGHT,
                ),
            ]
        )

    def build_call_graph(self, ssa: SympySymbolAllocator) -> BloqCountDictT:
        num_toff = self.r_bitsize * (2 * self.i_bitsize - 1) - self.i_bitsize**2
        return {Toffoli(): num_toff}


@frozen
class FixedNewtonRaphsonApproxInverseSquareRoot(Bloq):
    """Proposed upstream fix widening `ScaleIntByReal` real input to `smax(poly_bitsize, x_sq_bitsize)`."""

    x_sq_bitsize: SymbolicInt
    poly_bitsize: SymbolicInt
    target_bitsize: SymbolicInt

    @cached_property
    def signature(self) -> Signature:
        return Signature(
            [
                Register("x_sq", QAny(bitsize=self.x_sq_bitsize)),
                Register("poly", QAny(bitsize=self.poly_bitsize)),
                Register("target", QAny(bitsize=self.target_bitsize)),
            ]
        )

    def build_call_graph(self, ssa: SympySymbolAllocator) -> BloqCountDictT:
        scale_r_bitsize = smax(self.poly_bitsize, self.x_sq_bitsize)
        return {
            SquareRealNumber(self.poly_bitsize): 1,
            FixedScaleIntByReal(scale_r_bitsize, self.x_sq_bitsize): 1,
            MultiplyTwoReals(self.target_bitsize): 2,
            Add(QInt(self.target_bitsize)): 1,
        }


@frozen
class FixedToContiguousIndex(Bloq):
    """Proposed upstream fix for `ToContiguousIndex.on_classical_vals` accepting `Side.THRU` `s`."""

    bitsize: int
    s_bitsize: int

    @cached_property
    def signature(self) -> Signature:
        return Signature(
            [
                Register("mu", QUInt(self.bitsize)),
                Register("nu", QUInt(bitsize=self.bitsize)),
                Register("s", QUInt(bitsize=self.s_bitsize)),
            ]
        )

    def on_classical_vals(
        self, mu: ClassicalValT, nu: ClassicalValT, s: ClassicalValT
    ) -> Dict[str, ClassicalValT]:
        idx = nu * (nu + 1) // 2 + mu
        if np.any(idx >= (1 << self.s_bitsize)):
            raise ValueError(
                f"Contiguous index nu*(nu+1)//2 + mu overflows s_bitsize={self.s_bitsize}"
            )
        return {"mu": mu, "nu": nu, "s": s ^ idx}

    def wire_symbol(self, reg: Optional[Register], idx: Tuple[int, ...] = tuple()) -> WireSymbol:
        if reg is None:
            return Text("")
        if reg.name == "mu":
            return TextBox("μ")
        if reg.name == "nu":
            return TextBox(r"ν")
        return TextBox(r"⊕ν(ν+1)/2+μ")

    def build_call_graph(self, ssa: SympySymbolAllocator) -> BloqCountDictT:
        num_toffoli = self.bitsize**2 + self.bitsize - 1
        return {Toffoli(): num_toffoli}


def run_reproduction() -> dict:
    """Reproduce both upstream `qualtran==0.7.0` bugs and verify the proposed fixes."""
    bug1_rows = []
    for x_sq in (10, 12, 14, 18, 22, 24):
        raw_scale = ScaleIntByReal(12, x_sq)
        raw_scale_toff = int(get_cost_value(raw_scale, QECGatesCost()).toffoli)
        raw_nr = NewtonRaphsonApproxInverseSquareRoot(x_sq, 12, 24)
        raw_nr_toff = int(get_cost_value(raw_nr, QECGatesCost()).toffoli)

        fixed_nr = FixedNewtonRaphsonApproxInverseSquareRoot(x_sq, 12, 24)
        fixed_nr_toff = int(get_cost_value(fixed_nr, QECGatesCost()).toffoli)
        fixed_scale_rejected = False
        try:
            FixedScaleIntByReal(12, x_sq)
        except ValueError:
            fixed_scale_rejected = True

        bug1_rows.append(
            {
                "poly_bitsize": 12,
                "x_sq_bitsize": x_sq,
                "target_bitsize": 24,
                "upstream_scale_toffoli": raw_scale_toff,
                "upstream_nr_toffoli": raw_nr_toff,
                "fixed_scale_raises_value_error": fixed_scale_rejected,
                "fixed_nr_toffoli": fixed_nr_toff,
            }
        )

    # Bug 2 reproduction
    raw_tci = ToContiguousIndex(bitsize=4, s_bitsize=8)
    upstream_tci_error = None
    try:
        raw_tci.call_classically(mu=1, nu=2, s=0)
    except TypeError as exc:
        upstream_tci_error = f"TypeError: {exc}"

    fixed_tci = FixedToContiguousIndex(bitsize=4, s_bitsize=8)
    mu_out, nu_out, s_out = fixed_tci.call_classically(mu=1, nu=2, s=0)
    mu_inv, nu_inv, s_inv = fixed_tci.call_classically(mu=int(mu_out), nu=int(nu_out), s=int(s_out))

    return {
        "bug_1_scale_int_by_real": bug1_rows,
        "bug_2_to_contiguous_index": {
            "upstream_error": upstream_tci_error,
            "fixed_forward_mu1_nu2_s0": {"mu": int(mu_out), "nu": int(nu_out), "s": int(s_out)},
            "fixed_involution_roundtrip": {"mu": int(mu_inv), "nu": int(nu_inv), "s": int(s_inv)},
        },
    }


if __name__ == "__main__":
    print(json.dumps(run_reproduction(), indent=2))
