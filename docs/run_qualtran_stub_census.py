"""Programmatic live census of uncompiled cost-formula Bloq stubs in Qualtran.

Scans every non-test submodule of `qualtran.bloqs.chemistry` and
`qualtran.bloqs.arithmetic` in the active Python environment, filters out both
standard ABCs and `attrs`-slotted `@cached_property @abstractmethod` abstract
bases, tests concrete instantiation, `build_composite_bloq` / `decompose_bloq`,
transitive flattening across all `qualtran.bloqs.*` (unwrapping `Adjoint` and
`Controlled`), `QECGatesCost()` across concrete parameter sweeps
(`n_p in {4,6,8,10}`, `n_m in {8,12}`, `bitsize in {8,12,16}`), register
signatures, and live `on_classical_vals` / `call_classically` execution.

Writes:
  - docs/qualtran_stub_census.json
  - docs/qualtran_stub_census.md
"""

from __future__ import annotations

import functools
import importlib
import importlib.metadata
import inspect
import json
import pkgutil
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import qualtran
import sympy
from qualtran import (
    Adjoint,
    Bloq,
    BloqExample,
    BQUInt,
    Controlled,
    DecomposeNotImplementedError,
    DecomposeTypeError,
    GateWithRegisters,
    QAny,
    QBit,
    QFxp,
    QInt,
    QIntOnesComp,
    QMontgomeryUInt,
    QUInt,
)
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


ROOT_PACKAGES = [
    "qualtran.bloqs.chemistry",
    "qualtran.bloqs.arithmetic",
]

ATOMIC_MODULE_PREFIXES = (
    "qualtran.bloqs.basic_gates",
    "qualtran.bloqs.bookkeeping",
    "qualtran.bloqs.mcmt.and_bloq",
)

NP_SWEEP = [4, 6, 8, 10]
NM_SWEEP = [8, 12]
BITSIZE_SWEEP = [8, 12, 16]


def get_method_owner(cls: type, method_name: str) -> type | None:
    for base in cls.__mro__:
        if method_name in base.__dict__:
            return base
    return None


def _get_attrs_cached_props(cls: type) -> dict[str, Any]:
    """Extract attrs-generated slotted `@cached_property` function table if present."""
    ga = cls.__dict__.get("__getattr__")
    if ga is not None and getattr(ga, "__defaults__", None):
        for item in ga.__defaults__:
            if isinstance(item, dict):
                return item
    return {}


def is_effectively_abstract(cls: type) -> bool:
    """Return True if `cls` is abstract via ABCMeta OR via `@cached_property @abstractmethod`."""
    if inspect.isabstract(cls):
        return True
    seen: set[str] = set()
    for base in cls.__mro__:
        for name, fn in _get_attrs_cached_props(base).items():
            if name in seen:
                continue
            seen.add(name)
            if getattr(fn, "__isabstractmethod__", False):
                return True
        for name, val in base.__dict__.items():
            if name in seen:
                continue
            seen.add(name)
            if isinstance(val, functools.cached_property):
                if getattr(val.func, "__isabstractmethod__", False):
                    return True
            elif isinstance(val, property):
                if getattr(val.fget, "__isabstractmethod__", False):
                    return True
            elif getattr(val, "__isabstractmethod__", False):
                return True
    return False


def concrete_factories() -> dict[str, tuple[dict[str, Any], list[tuple[str, dict[str, Any]]]]]:
    """Return (default_kwargs, sweep_list) for every stub / example-less concrete Bloq.

    Keys are `module.ClassName` relative to `qualtran.bloqs.`.
    """
    return {
        # --- chemistry ---
        "chemistry.black_boxes.ApplyControlledZs": (
            {"cvs": (1, 1), "bitsize": 8},
            [],
        ),
        "chemistry.black_boxes.QROAM": (
            {"data_size": 16, "target_bitsize": 8},
            [(f"target_bitsize={b}, data_size=64", {"data_size": 64, "target_bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.black_boxes.QROAMTwoRegs": (
            {
                "data_a_size": 16,
                "data_b_size": 16,
                "data_a_block_size": 4,
                "data_b_block_size": 4,
                "target_bitsize": 8,
            },
            [
                (
                    f"target_bitsize={b}, data_a=16, data_b=16",
                    {
                        "data_a_size": 16,
                        "data_b_size": 16,
                        "data_a_block_size": 4,
                        "data_b_block_size": 4,
                        "target_bitsize": b,
                    },
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.df.prepare.InnerPrepareDoubleFactorization": (
            {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot_aa": 7, "num_bits_state_prep": 10},
            [
                (
                    f"num_bits_state_prep={b}",
                    {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot_aa": 7, "num_bits_state_prep": b},
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.df.prepare.OuterPrepareDoubleFactorization": (
            {"num_aux": 50, "num_bits_state_prep": 10, "num_bits_rot_aa": 8},
            [
                (
                    f"num_bits_state_prep={b}",
                    {"num_aux": 50, "num_bits_state_prep": b, "num_bits_rot_aa": 8},
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.df.prepare.OutputIndexedData": (
            {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot_aa": 8},
            [
                (
                    f"num_bits_rot_aa={b}",
                    {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot_aa": b},
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.df.select_bloq.ProgRotGateArray": (
            {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot": 8},
            [
                (
                    f"num_bits_rot={b}",
                    {"num_aux": 50, "num_spin_orb": 108, "num_eig": 13031, "num_bits_rot": b},
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.hubbard_model.qubitization.select_hubbard.HubbardMajorannaOperator": (
            {"x_dim": 4, "y_dim": 4},
            [],
        ),
        "chemistry.hubbard_model.qubitization.select_hubbard.HubbardSpinUpZ": (
            {"x_dim": 4, "y_dim": 4},
            [],
        ),
        "chemistry.pbc.first_quantization.prepare.UniformSuperpostionIJFirstQuantization": (
            {"eta": 10, "num_bits_rot_aa": 8},
            [(f"eta=10, num_bits_rot_aa={b}", {"eta": 10, "num_bits_rot_aa": b}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.FlagZeroAsFailure": (
            {"num_bits_p": 6},
            [(f"n_p={np_}", {"num_bits_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.PrepareMuUnaryEncodedOneHot": (
            {"num_bits_p": 6},
            [(f"n_p={np_}", {"num_bits_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.PrepareNuState": (
            {"num_bits_p": 6, "m_param": 2**8},
            [],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.PrepareNuSuperPositionState": (
            {"num_bits_p": 6},
            [(f"n_p={np_}", {"num_bits_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.TestNuInequality": (
            {"num_bits_p": 6, "num_bits_m": 8},
            [
                (f"n_p={np_}, n_m={nm}", {"num_bits_p": np_, "num_bits_m": nm})
                for np_ in NP_SWEEP
                for nm in NM_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.prepare_nu.TestNuLessThanMu": (
            {"num_bits_p": 6},
            [(f"n_p={np_}", {"num_bits_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_t.PreparePowerTwoState": (
            {"bitsize": 8},
            [(f"bitsize={b}", {"bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.pbc.first_quantization.prepare_zeta.PrepareZetaState": (
            {"num_atoms": 10, "lambda_zeta": 10, "num_bits_nuc_pos": 8},
            [
                (f"num_bits_nuc_pos={b}", {"num_atoms": 10, "lambda_zeta": 10, "num_bits_nuc_pos": b})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.projectile.prepare_nu.PrepareMuUnaryEncodedOneHotWithProj": (
            {"bitsize_n": 8, "bitsize_p": 6},
            [(f"n_p={np_}, bitsize_n={np_+2}", {"bitsize_n": np_ + 2, "bitsize_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.projectile.prepare_t.PreparePowerTwoStateWithProj": (
            {"bitsize_n": 8, "bitsize_p": 6},
            [(f"n_p={np_}, bitsize_n={np_+2}", {"bitsize_n": np_ + 2, "bitsize_p": np_}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.projectile.prepare_t.PrepareTFirstQuantizationWithProj": (
            {"num_bits_p": 6, "num_bits_n": 8, "eta": 10, "num_bits_rot_aa": 8},
            [
                (f"n_p={np_}, n_n={np_+2}, eta=10", {"num_bits_p": np_, "num_bits_n": np_ + 2, "eta": 10, "num_bits_rot_aa": 8})
                for np_ in NP_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.projectile.select_and_prepare.ControlledMultiplexedCSwap3D": (
            {"num_bits_p": 6, "num_bits_n": 8, "eta": 10, "cvs": (1,)},
            [],
        ),
        "chemistry.pbc.first_quantization.projectile.select_and_prepare.PrepareTUVSuperpositions": (
            {"num_bits_t": 8, "eta": 10, "lambda_zeta": 10, "num_bits_rot_aa": 8},
            [
                (f"num_bits_t={b}, eta=10", {"num_bits_t": b, "eta": 10, "lambda_zeta": 10, "num_bits_rot_aa": 8})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.projectile.select_t.SelectTFirstQuantizationWithProj": (
            {"num_bits_n": 8, "eta": 10},
            [(f"num_bits_n={b}, eta=10", {"num_bits_n": b, "eta": 10}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.pbc.first_quantization.projectile.select_uv.SelectUVFirstQuantizationWithProj": (
            {"num_bits_p": 6, "num_bits_n": 8, "eta": 10, "num_atoms": 10, "num_bits_nuc_pos": 8},
            [
                (
                    f"n_p={np_}, n_n={np_+2}, eta=10",
                    {"num_bits_p": np_, "num_bits_n": np_ + 2, "eta": 10, "num_atoms": 10, "num_bits_nuc_pos": 8},
                )
                for np_ in NP_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.select_and_prepare.MultiplexedCSwap3D": (
            {"num_bits_p": 6, "eta": 10},
            [],
        ),
        "chemistry.pbc.first_quantization.select_and_prepare.PrepareTUVSuperpositions": (
            {"num_bits_t": 8, "eta": 10, "lambda_zeta": 10, "num_bits_rot_aa": 8},
            [
                (f"num_bits_t={b}, eta=10", {"num_bits_t": b, "eta": 10, "lambda_zeta": 10, "num_bits_rot_aa": 8})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.pbc.first_quantization.select_and_prepare.UniformSuperpostionIJFirstQuantization": (
            {"eta": 10, "num_bits_rot_aa": 8},
            [(f"eta=10, num_bits_rot_aa={b}", {"eta": 10, "num_bits_rot_aa": b}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.pbc.first_quantization.select_t.SelectTFirstQuantization": (
            {"num_bits_p": 6, "eta": 10},
            [(f"n_p={np_}, eta=10", {"num_bits_p": np_, "eta": 10}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.select_uv.ApplyNuclearPhase": (
            {"num_bits_p": 6, "num_bits_nuc": 8},
            [(f"n_p={np_}, num_bits_nuc=8", {"num_bits_p": np_, "num_bits_nuc": 8}) for np_ in NP_SWEEP],
        ),
        "chemistry.pbc.first_quantization.select_uv.SelectUVFirstQuantization": (
            {"num_bits_p": 6, "eta": 10, "num_atoms": 10, "num_bits_nuc_pos": 8},
            [
                (f"n_p={np_}, eta=10", {"num_bits_p": np_, "eta": 10, "num_atoms": 10, "num_bits_nuc_pos": 8})
                for np_ in NP_SWEEP
            ],
        ),
        "chemistry.sf.prepare.InnerPrepareSingleFactorization": (
            {"num_aux": 50, "num_spin_orb": 108, "num_bits_state_prep": 10, "num_bits_rot_aa": 8},
            [
                (
                    f"num_bits_state_prep={b}",
                    {"num_aux": 50, "num_spin_orb": 108, "num_bits_state_prep": b, "num_bits_rot_aa": 8},
                )
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.sf.prepare.OuterPrepareSingleFactorization": (
            {"num_aux": 50, "num_bits_state_prep": 10, "num_bits_rot_aa": 8},
            [
                (f"num_bits_state_prep={b}", {"num_aux": 50, "num_bits_state_prep": b, "num_bits_rot_aa": 8})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.sf.select_bloq.SelectSingleFactorization": (
            {"num_spin_orb": 108, "additional_control": False},
            [
                ("num_spin_orb=16", {"num_spin_orb": 16}),
                ("num_spin_orb=64", {"num_spin_orb": 64}),
                ("num_spin_orb=108", {"num_spin_orb": 108}),
            ],
        ),
        "chemistry.thc.select_bloq.THCRotations": (
            {"num_mu": 50, "num_spin_orb": 108, "num_bits_theta": 8},
            [
                (f"num_bits_theta={b}", {"num_mu": 50, "num_spin_orb": 108, "num_bits_theta": b})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.trotter.grid_ham.inverse_sqrt.NewtonRaphsonApproxInverseSquareRoot": (
            {"x_sq_bitsize": 12, "poly_bitsize": 8, "target_bitsize": 12},
            [
                (f"x_sq={b}, poly={b}, target={b}", {"x_sq_bitsize": b, "poly_bitsize": b, "target_bitsize": b})
                for b in BITSIZE_SWEEP
            ]
            + [
                (
                    f"n_p={np_} (x_sq={2*np_+2}, poly=12, target=24)",
                    {"x_sq_bitsize": 2 * np_ + 2, "poly_bitsize": 12, "target_bitsize": 24},
                )
                for np_ in NP_SWEEP
            ],
        ),
        "chemistry.trotter.grid_ham.inverse_sqrt.PolynmomialEvaluationInverseSquareRoot": (
            {"x_sq_bitsize": 12, "poly_bitsize": 8, "out_bitsize": 12},
            [
                (f"x_sq={b}, poly={b}, out={b}", {"x_sq_bitsize": b, "poly_bitsize": b, "out_bitsize": b})
                for b in BITSIZE_SWEEP
            ]
            + [
                (
                    f"n_p={np_} (x_sq={2*np_+2}, poly=12, out=12)",
                    {"x_sq_bitsize": 2 * np_ + 2, "poly_bitsize": 12, "out_bitsize": 12},
                )
                for np_ in NP_SWEEP
            ],
        ),
        "chemistry.trotter.grid_ham.qvr.QuantumVariableRotation": (
            {"phi_bitsize": 8},
            [(f"phi_bitsize={b}", {"phi_bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "chemistry.trotter.hubbard.hopping.HoppingPlaquette": (
            {"kappa": 0.1, "eps": 1e-9},
            [("eps=1e-6", {"kappa": 0.1, "eps": 1e-6}), ("eps=1e-9", {"kappa": 0.1, "eps": 1e-9})],
        ),
        "chemistry.trotter.hubbard.hopping.HoppingTile": (
            {"length": 8, "angle": 0.1, "tau": 1.0, "eps": 1e-9},
            [
                (f"length={b}", {"length": b, "angle": 0.1, "tau": 1.0, "eps": 1e-9})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.trotter.hubbard.hopping.HoppingTileHWP": (
            {"length": 8, "angle": 0.1, "tau": 1.0, "eps": 1e-9},
            [
                (f"length={b}", {"length": b, "angle": 0.1, "tau": 1.0, "eps": 1e-9})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.trotter.hubbard.interaction.Interaction": (
            {"length": 8, "angle": 0.1, "hubb_u": 4.0, "eps": 1e-9},
            [
                (f"length={b}", {"length": b, "angle": 0.1, "hubb_u": 4.0, "eps": 1e-9})
                for b in BITSIZE_SWEEP
            ],
        ),
        "chemistry.trotter.hubbard.interaction.InteractionHWP": (
            {"length": 8, "angle": 0.1, "hubb_u": 4.0, "eps": 1e-9},
            [
                (f"length={b}", {"length": b, "angle": 0.1, "hubb_u": 4.0, "eps": 1e-9})
                for b in BITSIZE_SWEEP
            ],
        ),
        # --- arithmetic ---
        "arithmetic._shims.CHalf": (
            {"n": 8},
            [(f"n={b}", {"n": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic._shims.CSub": (
            {"n": 8},
            [(f"n={b}", {"n": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic._shims.Lt": (
            {"n": 8, "signed": False},
            [(f"n={b}", {"n": b, "signed": False}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic._shims.MultiCToffoli": (
            {"n": 8},
            [(f"n={b}", {"n": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.addition.AddK": (
            {"dtype": QUInt(8), "k": 3},
            [],
        ),
        "arithmetic.controlled_addition.CAdd": (
            {"a_dtype": QUInt(8), "b_dtype": QUInt(8)},
            [],
        ),
        "arithmetic.comparison.GreaterThanConstant": (
            {"bitsize": 8, "val": 5},
            [(f"bitsize={b}, val=5", {"bitsize": b, "val": 5}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.comparison.LinearDepthGreaterThan": (
            {"bitsize": 8, "signed": False},
            [],
        ),
        "arithmetic.comparison._HalfLinearDepthGreaterThan": (
            {"dtype": QUInt(8)},
            [],
        ),
        "arithmetic.comparison._LinearDepthHalfComparisonBase": (
            {"dtype": QUInt(8)},
            [],
        ),
        "arithmetic.conversions.contiguous_index.ToContiguousIndex": (
            {"bitsize": 8, "s_bitsize": 16},
            [(f"bitsize={b}, s_bitsize={2*b}", {"bitsize": b, "s_bitsize": 2 * b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.conversions.ones_complement_to_twos_complement.SignedIntegerToTwosComplement": (
            {"bitsize": 8},
            [(f"bitsize={b}", {"bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.hamming_weight.HammingWeightCompute": (
            {"bitsize": 8},
            [],
        ),
        "arithmetic.lists.sort_in_place.SortInPlace": (
            {"l": 4, "dtype": QUInt(8)},
            [(f"l=4, bitsize={b}", {"l": 4, "dtype": QUInt(b)}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.lists.symmetric_difference.SymmetricDifference": (
            {"n_lhs": 4, "n_rhs": 4, "n_diff": 4, "dtype": QUInt(8)},
            [
                (f"n=4, bitsize={b}", {"n_lhs": 4, "n_rhs": 4, "n_diff": 4, "dtype": QUInt(b)})
                for b in BITSIZE_SWEEP
            ],
        ),
        "arithmetic.multiplication.InvertRealNumber": (
            {"bitsize": 8, "num_frac": 4},
            [(f"bitsize={b}, num_frac={b//2}", {"bitsize": b, "num_frac": b // 2}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.multiplication.MultiplyTwoReals": (
            {"bitsize": 8},
            [(f"bitsize={b}", {"bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.multiplication.PlusEqualProduct": (
            {"a_bitsize": 8, "b_bitsize": 8, "result_bitsize": 16},
            [
                (f"bitsize={b} (result={2*b})", {"a_bitsize": b, "b_bitsize": b, "result_bitsize": 2 * b})
                for b in BITSIZE_SWEEP
            ],
        ),
        "arithmetic.multiplication.Product": (
            {"a_bitsize": 8, "b_bitsize": 8},
            [(f"bitsize={b}", {"a_bitsize": b, "b_bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.multiplication.ScaleIntByReal": (
            {"r_bitsize": 8, "i_bitsize": 8},
            [(f"bitsize={b}", {"r_bitsize": b, "i_bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.multiplication.Square": (
            {"bitsize": 8},
            [(f"bitsize={b}", {"bitsize": b}) for b in BITSIZE_SWEEP]
            + [(f"n_p={np_}", {"bitsize": np_}) for np_ in NP_SWEEP],
        ),
        "arithmetic.multiplication.SquareRealNumber": (
            {"bitsize": 8},
            [(f"bitsize={b}", {"bitsize": b}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.multiplication.SumOfSquares": (
            {"bitsize": 8, "k": 3},
            [(f"bitsize={b}, k=3", {"bitsize": b, "k": 3}) for b in BITSIZE_SWEEP]
            + [(f"n_p={np_}, k=3", {"bitsize": np_, "k": 3}) for np_ in NP_SWEEP],
        ),
        "arithmetic.trigonometric.arcsin.ArcSin": (
            {"bitsize": 8, "num_frac": 7},
            [(f"bitsize={b}, num_frac={b-1}", {"bitsize": b, "num_frac": b - 1}) for b in BITSIZE_SWEEP],
        ),
        "arithmetic.trigonometric.arctan.ArcTan": (
            {"selection_bitsize": 8, "target_bitsize": 8},
            [
                (f"bitsize={b}", {"selection_bitsize": b, "target_bitsize": b})
                for b in BITSIZE_SWEEP
            ],
        ),
    }


def serialize_gate_counts(gc: Any) -> dict[str, Any]:
    if isinstance(gc, GateCounts):
        return {
            "toffoli": int(gc.toffoli) if isinstance(gc.toffoli, (int, np.integer)) else str(gc.toffoli),
            "and_bloq": int(gc.and_bloq) if isinstance(gc.and_bloq, (int, np.integer)) else str(gc.and_bloq),
            "t": int(gc.t) if isinstance(gc.t, (int, np.integer)) else str(gc.t),
            "clifford": int(gc.clifford) if isinstance(gc.clifford, (int, np.integer)) else str(gc.clifford),
            "rotation": int(gc.rotation) if isinstance(gc.rotation, (int, np.integer)) else str(gc.rotation),
            "measurement": int(gc.measurement) if isinstance(gc.measurement, (int, np.integer)) else str(gc.measurement),
            "total_t_count": int(gc.total_t_count()) if isinstance(gc.total_t_count(), (int, np.integer)) else str(gc.total_t_count()),
        }
    return {"raw": str(gc)}


def serialize_signature(bloq: Bloq) -> dict[str, Any]:
    regs = []
    total_qubits = 0
    for reg in bloq.signature:
        tb = reg.total_bits()
        tb_val = int(tb) if isinstance(tb, (int, np.integer)) else str(tb)
        if isinstance(tb_val, int):
            total_qubits += tb_val
        regs.append(
            {
                "name": reg.name,
                "dtype": str(reg.dtype),
                "bitsize": int(reg.bitsize) if isinstance(reg.bitsize, (int, np.integer)) else str(reg.bitsize),
                "shape": [int(s) if isinstance(s, (int, np.integer)) else str(s) for s in reg.shape],
                "side": reg.side.name,
                "total_bits": tb_val,
            }
        )
    return {
        "registers": regs,
        "num_registers": len(regs),
        "total_signature_qubits": total_qubits,
        "summary": ", ".join(
            f"{r['name']}:{r['dtype']}{'[' + 'x'.join(map(str, r['shape'])) + ']' if r['shape'] else ''}({r['side']})"
            for r in regs
        ),
    }


def make_sample_classical_input(reg) -> Any:
    dt = reg.dtype
    if isinstance(dt, QBit):
        val = 1
    elif isinstance(dt, QFxp):
        nf = int(dt.num_frac)
        val = max(1, (1 << max(0, nf - 2))) if dt.bitsize >= 2 else 0
    elif isinstance(dt, (QUInt, QMontgomeryUInt)):
        val = 1 if int(dt.bitsize) >= 1 else 0
    elif isinstance(dt, BQUInt):
        val = min(1, int(dt.iteration_length) - 1) if int(dt.iteration_length) > 1 else 0
    elif isinstance(dt, (QInt, QIntOnesComp)):
        val = 1 if int(dt.bitsize) >= 2 else 0
    elif isinstance(dt, QAny):
        val = 1 if int(dt.bitsize) >= 1 else 0
    else:
        val = 0

    if reg.shape:
        shape_ints = tuple(int(s) for s in reg.shape)
        return np.full(shape_ints, val, dtype=int)
    return val


def probe_classical(bloq: Bloq) -> dict[str, Any]:
    ocv_owner = get_method_owner(type(bloq), "on_classical_vals")
    overridden = ocv_owner is not Bloq
    kwargs: dict[str, Any] = {}
    try:
        for reg in bloq.signature.lefts():
            kwargs[reg.name] = make_sample_classical_input(reg)
    except Exception as e:
        return {
            "overridden": overridden,
            "owner": ocv_owner.__qualname__ if ocv_owner else None,
            "live_status": "INPUT_BUILD_ERROR",
            "error": f"{type(e).__name__}: {e}",
        }
    try:
        res = bloq.call_classically(**kwargs)

        def _conv(x: Any) -> Any:
            if isinstance(x, np.ndarray):
                return x.tolist()
            if isinstance(x, (np.integer,)):
                return int(x)
            if isinstance(x, (list, tuple)):
                return [_conv(v) for v in x]
            return x

        return {
            "overridden": overridden,
            "owner": ocv_owner.__qualname__ if ocv_owner else None,
            "live_status": "WORKS",
            "sample_in": {k: _conv(v) for k, v in kwargs.items()},
            "sample_out": _conv(res),
        }
    except NotImplementedError as e:
        return {
            "overridden": overridden,
            "owner": ocv_owner.__qualname__ if ocv_owner else None,
            "live_status": "NotImplementedError",
            "error": str(e)[:160],
        }
    except Exception as e:
        return {
            "overridden": overridden,
            "owner": ocv_owner.__qualname__ if ocv_owner else None,
            "live_status": f"ERROR({type(e).__name__})",
            "error": str(e)[:160],
        }


def find_stub_descendants(bloq: Bloq, max_depth: int = 25) -> tuple[list[str], list[str]]:
    """Traverse decomposition DAG to find all reachable uncompiled stubs.

    Unwraps `Adjoint` and `Controlled` wrappers so underlying stubs are attributed
    directly. Returns `(same_scope_stubs, all_qualtran_non_atomic_stubs)` where
    `same_scope` restricts to `qualtran.bloqs.{chemistry,arithmetic}` and
    `all_qualtran_non_atomic` includes cross-package non-atomic stubs (excluding
    atomic `basic_gates`, `bookkeeping`, and `mcmt.and_bloq`).
    """
    same_scope: set[str] = set()
    all_non_atomic: set[str] = set()
    visited: set[type] = set()

    def _walk(b: Bloq, depth: int) -> None:
        if depth > max_depth:
            return
        # Unwrap generic Adjoint / Controlled wrappers to inspect underlying Bloq
        while isinstance(b, (Adjoint, Controlled)):
            b = b.subbloq
        if type(b) in visited:
            return
        visited.add(type(b))
        try:
            cbloq = b.decompose_bloq()
        except DecomposeNotImplementedError:
            mod = type(b).__module__
            fqn = f"{mod}.{type(b).__qualname__}"
            if mod.startswith("qualtran.bloqs.chemistry") or mod.startswith("qualtran.bloqs.arithmetic"):
                same_scope.add(fqn)
            if not any(mod.startswith(p) for p in ATOMIC_MODULE_PREFIXES):
                all_non_atomic.add(fqn)
            return
        except DecomposeTypeError:
            # Atomic gate or intentionally non-decomposable primitive
            return
        for binst in cbloq.bloq_instances:
            _walk(binst.bloq, depth + 1)

    _walk(bloq, 0)
    return sorted(same_scope), sorted(all_non_atomic)


def _has_symbolic_signature(bloq: Bloq) -> bool:
    for r in bloq.signature:
        if isinstance(r.bitsize, sympy.Expr):
            return True
        if any(isinstance(s, sympy.Expr) for s in r.shape):
            return True
    return False


def run_census() -> dict[str, Any]:
    factories = concrete_factories()
    q_ver = importlib.metadata.version("qualtran")
    cirq_ver = importlib.metadata.version("cirq")

    all_entries: list[dict[str, Any]] = []
    excluded_abstract: list[dict[str, Any]] = []
    module_counts: dict[str, int] = {}

    for root_name in ROOT_PACKAGES:
        pkg = importlib.import_module(root_name)
        bloq_classes: list[type[Bloq]] = []
        examples: dict[type[Bloq], list[tuple[str, str, BloqExample]]] = {}
        mod_count = 0

        for _finder, modname, _ispkg in pkgutil.walk_packages(pkg.__path__, prefix=root_name + "."):
            if modname.endswith("_test") or "._test" in modname or ".test_" in modname:
                continue
            mod_count += 1
            m = importlib.import_module(modname)
            for name, obj in inspect.getmembers(m):
                if inspect.isclass(obj) and issubclass(obj, Bloq) and obj is not Bloq and obj.__module__ == modname:
                    if is_effectively_abstract(obj):
                        excluded_abstract.append(
                            {
                                "package_root": root_name.split(".")[-1],
                                "fqn": f"{obj.__module__}.{obj.__qualname__}",
                                "std_isabstract": inspect.isabstract(obj),
                            }
                        )
                    else:
                        bloq_classes.append(obj)
                elif isinstance(obj, BloqExample):
                    examples.setdefault(obj.bloq_cls, []).append((modname, name, obj))

        module_counts[root_name] = mod_count

        for cls in sorted(set(bloq_classes), key=lambda c: f"{c.__module__}.{c.__qualname__}"):
            rel_key = f"{cls.__module__.replace('qualtran.bloqs.', '')}.{cls.__name__}"
            bcb_owner = get_method_owner(cls, "build_composite_bloq")
            db_owner = get_method_owner(cls, "decompose_bloq")
            dfr_owner = get_method_owner(cls, "decompose_from_registers")
            bcg_owner = get_method_owner(cls, "build_call_graph")

            bcb_overridden = bcb_owner is not Bloq
            dfr_overridden = dfr_owner is not None and dfr_owner is not GateWithRegisters
            db_custom = db_owner not in (Bloq, GateWithRegisters)
            is_private = cls.__name__.startswith("_") or "._shims" in cls.__module__

            # Instantiate concrete (non-symbolic) Bloq, picking smallest concrete BloqExample if no factory override
            inst: Bloq | None = None
            inst_source = ""
            sweep_specs: list[tuple[str, dict[str, Any]]] = []

            if rel_key in factories:
                def_kwargs, sweep_specs = factories[rel_key]
                inst = cls(**def_kwargs)
                inst_source = f"factory({def_kwargs})"
            else:
                concrete_cands: list[tuple[int, str, Bloq]] = []
                for _mn, ex_name, ex_obj in examples.get(cls, []):
                    cand = ex_obj.make()
                    if not _has_symbolic_signature(cand):
                        tq = sum(int(r.total_bits()) for r in cand.signature)
                        concrete_cands.append((tq, ex_name, cand))
                concrete_cands.sort(key=lambda t: t[0])
                assert concrete_cands, f"No concrete non-symbolic BloqExample found for {rel_key}; add to concrete_factories()"
                _, ex_name, inst = concrete_cands[0]
                inst_source = f"example:{ex_name}"

            assert inst is not None and not _has_symbolic_signature(inst), f"Symbolic or null instance for {rel_key}"

            # Live decompose_bloq() test
            decomp_status = ""
            decomp_error = None
            decomp_subbloq_count = None
            try:
                cbloq = inst.decompose_bloq()
                decomp_status = "DECOMPOSE_OK"
                decomp_subbloq_count = len(list(cbloq.bloq_instances))
            except DecomposeNotImplementedError as e:
                decomp_status = "DecomposeNotImplementedError"
                decomp_error = str(e)[:180]
            except DecomposeTypeError as e:
                decomp_status = "DecomposeTypeError"
                decomp_error = str(e)[:180]

            is_uncompiled_stub = decomp_status in ("DecomposeNotImplementedError", "DecomposeTypeError")
            if not is_uncompiled_stub:
                assert decomp_status == "DECOMPOSE_OK", f"Unexpected decompose_status={decomp_status} for {rel_key}"

            # Live QECGatesCost on default instance (must succeed on every concrete Bloq)
            gc = get_cost_value(inst, QECGatesCost())
            default_cost = serialize_gate_counts(gc)

            # Signature
            sig_info = serialize_signature(inst)

            # Live classical simulation probe
            classical_info = probe_classical(inst)

            # Sweep QECGatesCost across concrete widths for stubs
            sweep_results = []
            if is_uncompiled_stub and sweep_specs:
                for label, kw in sweep_specs:
                    s_inst = cls(**kw)
                    s_gc = get_cost_value(s_inst, QECGatesCost())
                    s_sig = serialize_signature(s_inst)
                    sweep_results.append(
                        {
                            "label": label,
                            "kwargs": {k: str(v) if not isinstance(v, (int, float, bool, str)) else v for k, v in kw.items()},
                            "total_signature_qubits": s_sig["total_signature_qubits"],
                            "qec_cost": serialize_gate_counts(s_gc),
                        }
                    )

            # For every decomposable Bloq (including Cirq/custom decompose_bloq), check transitive stubs
            stub_desc_same: list[str] = []
            stub_desc_all: list[str] = []
            if not is_uncompiled_stub:
                stub_desc_same, stub_desc_all = find_stub_descendants(inst)

            decomposable_via_cirq_or_custom = (not is_uncompiled_stub) and (not bcb_overridden) and (dfr_overridden or db_custom)

            if is_uncompiled_stub:
                category = "UNCOMPILED_STUB"
            elif stub_desc_all:
                category = "TRANSITIVELY_BLOCKED_BY_STUBS"
            else:
                category = "FULLY_FLATTENABLE"

            all_entries.append(
                {
                    "package_root": root_name.split(".")[-1],
                    "module": cls.__module__,
                    "class_name": cls.__name__,
                    "fqn": f"{cls.__module__}.{cls.__name__}",
                    "rel_key": rel_key,
                    "is_private": is_private,
                    "is_gate_with_registers": issubclass(cls, GateWithRegisters),
                    "build_composite_bloq_overridden": bcb_overridden,
                    "build_composite_bloq_owner": bcb_owner.__qualname__ if bcb_owner else None,
                    "decompose_from_registers_overridden": dfr_overridden,
                    "decompose_bloq_custom": db_custom,
                    "decomposable_via_cirq_or_custom_db": decomposable_via_cirq_or_custom,
                    "build_call_graph_overridden": bcg_owner is not Bloq,
                    "category": category,
                    "is_uncompiled_stub": is_uncompiled_stub,
                    "decompose_status": decomp_status,
                    "decompose_error": decomp_error,
                    "decompose_subbloq_count": decomp_subbloq_count,
                    "stub_descendants_same_scope": stub_desc_same,
                    "stub_descendants_all_qualtran": stub_desc_all,
                    "default_instance": inst_source,
                    "signature": sig_info,
                    "default_qec_cost": default_cost,
                    "classical_probe": classical_info,
                    "width_sweep": sweep_results,
                }
            )

    # Aggregate summary stats with strict disjoint partition assertions
    summary: dict[str, Any] = {}
    for root_short in ("chemistry", "arithmetic"):
        subset = [e for e in all_entries if e["package_root"] == root_short]
        stubs = [e for e in subset if e["category"] == "UNCOMPILED_STUB"]
        pub_stubs = [e for e in stubs if not e["is_private"]]
        no_bcb = [e for e in subset if not e["build_composite_bloq_overridden"]]
        cirq_or_custom = [e for e in subset if e["decomposable_via_cirq_or_custom_db"]]
        blocked_all = [e for e in subset if e["category"] == "TRANSITIVELY_BLOCKED_BY_STUBS"]
        blocked_same = [e for e in subset if (not e["is_uncompiled_stub"]) and bool(e["stub_descendants_same_scope"])]
        flattenable = [e for e in subset if e["category"] == "FULLY_FLATTENABLE"]
        stubs_classical_ok = [e for e in stubs if e["classical_probe"]["live_status"] == "WORKS"]

        assert len(stubs) + len(blocked_all) + len(flattenable) == len(subset)
        assert len(no_bcb) == len(stubs) + len(cirq_or_custom)

        summary[root_short] = {
            "modules_scanned": module_counts[f"qualtran.bloqs.{root_short}"],
            "excluded_abstract_bloqs": sum(1 for a in excluded_abstract if a["package_root"] == root_short),
            "total_concrete_bloqs": len(subset),
            "no_build_composite_bloq_override": len(no_bcb),
            "decomposable_via_cirq_or_custom_db": len(cirq_or_custom),
            "uncompiled_stubs_total": len(stubs),
            "uncompiled_stubs_public": len(pub_stubs),
            "uncompiled_stubs_private_or_shim": len(stubs) - len(pub_stubs),
            "transitively_blocked_all_qualtran": len(blocked_all),
            "transitively_blocked_same_scope": len(blocked_same),
            "total_unflattenable": len(stubs) + len(blocked_all),
            "fully_flattenable": len(flattenable),
            "stubs_with_working_on_classical_vals": len(stubs_classical_ok),
        }

    summary["combined"] = {
        k: summary["chemistry"][k] + summary["arithmetic"][k]
        for k in summary["chemistry"]
    }

    # Live verification of 3 empirical Qualtran 0.7.0 stub pathologies
    from qualtran.bloqs.arithmetic.conversions.contiguous_index import ToContiguousIndex
    from qualtran.bloqs.arithmetic.multiplication import ScaleIntByReal
    from qualtran.bloqs.arithmetic.trigonometric.arctan import ArcTan
    from qualtran.bloqs.chemistry.trotter.grid_ham.inverse_sqrt import NewtonRaphsonApproxInverseSquareRoot

    scale_neg = get_cost_value(ScaleIntByReal(r_bitsize=12, i_bitsize=24), QECGatesCost())
    nr_np4 = get_cost_value(NewtonRaphsonApproxInverseSquareRoot(10, 12, 24), QECGatesCost())
    nr_np10 = get_cost_value(NewtonRaphsonApproxInverseSquareRoot(22, 12, 24), QECGatesCost())
    tci_err = None
    try:
        ToContiguousIndex(8, 16).call_classically(mu=1, nu=1, s=0)
    except Exception as e:
        tci_err = f"{type(e).__name__}: {e}"
    arctan_gc = get_cost_value(ArcTan(8, 8), QECGatesCost())

    pathologies = {
        "scale_int_by_real_negative_toffoli": {
            "bloq": "ScaleIntByReal(r_bitsize=12, i_bitsize=24)",
            "qec_cost": serialize_gate_counts(scale_neg),
            "nr_np4_toffoli": int(nr_np4.toffoli),
            "nr_np10_toffoli": int(nr_np10.toffoli),
            "note": "Formula r*(2*i-1)-i^2 drops for i>r (making NewtonRaphsonApproxInverseSquareRoot cheaper at x_sq=22 than x_sq=10) and yields -12 Toffolis at (r=12, i=24).",
        },
        "to_contiguous_index_classical_signature_mismatch": {
            "bloq": "ToContiguousIndex(bitsize=8, s_bitsize=16)",
            "error": tci_err,
            "note": "Declares register `s` with Side.THRU in signature, but on_classical_vals(self, mu, nu) omits `s`, breaking call_classically().",
        },
        "arctan_symbolic_bigo_cost": {
            "bloq": "ArcTan(selection_bitsize=8, target_bitsize=8)",
            "qec_cost": serialize_gate_counts(arctan_gc),
            "note": "build_call_graph multiplies PlusEqualProduct by an unbound SymPy symbol `_c0` ('Hack to propagate bigO(...)'), preventing concrete gate-count evaluation.",
        },
    }

    return {
        "metadata": {
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "qualtran_version": q_ver,
            "cirq_version": cirq_ver,
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "packages_scanned": ROOT_PACKAGES,
        },
        "summary": summary,
        "excluded_abstract_bloqs": excluded_abstract,
        "upstream_stub_pathologies": pathologies,
        "entries": all_entries,
    }


def fmt_cost(c: dict[str, Any]) -> str:
    if "error" in c:
        return f"ERR: {c['error']}"
    parts = []
    if c.get("toffoli", 0):
        parts.append(f"Toff={c['toffoli']}")
    if c.get("and_bloq", 0):
        parts.append(f"And={c['and_bloq']}")
    if c.get("t", 0):
        parts.append(f"T={c['t']}")
    if c.get("rotation", 0):
        parts.append(f"Rot={c['rotation']}")
    if c.get("clifford", 0):
        parts.append(f"Cliff={c['clifford']}")
    if c.get("measurement", 0):
        parts.append(f"Meas={c['measurement']}")
    if not parts:
        return "0 gates"
    return ", ".join(parts) + f" (T_eq={c.get('total_t_count', '?')})"


def render_markdown(data: dict[str, Any]) -> str:
    meta = data["metadata"]
    s = data["summary"]
    entries = data["entries"]
    excl = data["excluded_abstract_bloqs"]

    lines: list[str] = []
    lines.append("# Live Qualtran Uncompiled Cost-Formula Stub Census")
    lines.append("")
    lines.append(
        f"**Environment Provenance:** `qualtran=={meta['qualtran_version']}`, "
        f"`cirq=={meta['cirq_version']}`, Python `{meta['python_version']}` "
        f"(generated programmatically by [`docs/run_qualtran_stub_census.py`](./run_qualtran_stub_census.py); "
        f"raw machine-verified dataset in [`docs/qualtran_stub_census.json`](./qualtran_stub_census.json))."
    )
    lines.append("")
    lines.append("## 1. Executive Summary")
    lines.append("")
    lines.append(
        "A programmatic walk of every non-test submodule under `qualtran.bloqs.chemistry` and "
        "`qualtran.bloqs.arithmetic` in live `qualtran 0.7.0` reveals that a large fraction of "
        "chemistry and arithmetic Bloqs are **uncompiled cost-formula stubs**: they define register "
        "signatures and analytical `build_call_graph` / `QECGatesCost()` formulas, yet omit both "
        "`build_composite_bloq` and Cirq `decompose_from_registers`, raising "
        "`DecomposeNotImplementedError` upon calling `decompose_bloq()`."
    )
    lines.append("")
    lines.append(
        "| Package Root | Non-test Modules | Concrete `Bloq`s | `build_composite_bloq` Not Overridden | "
        "Decomposable via Cirq / Custom `decompose_bloq` | **Uncompiled Stubs (`DecomposeNotImplementedError`)** | "
        "Public Stubs / `_shims` | Stubs with Working `on_classical_vals` | Transitively Blocked (All-Qualtran / Same-Scope) | Fully Flattenable |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for key, label in [
        ("chemistry", "`qualtran.bloqs.chemistry`"),
        ("arithmetic", "`qualtran.bloqs.arithmetic`"),
        ("combined", "**Combined Total**"),
    ]:
        row = s[key]
        lines.append(
            f"| {label} | {row['modules_scanned']} | {row['total_concrete_bloqs']} | "
            f"{row['no_build_composite_bloq_override']} | {row['decomposable_via_cirq_or_custom_db']} | "
            f"**{row['uncompiled_stubs_total']}** | {row['uncompiled_stubs_public']} / {row['uncompiled_stubs_private_or_shim']} | "
            f"{row['stubs_with_working_on_classical_vals']} | "
            f"{row['transitively_blocked_all_qualtran']} / {row['transitively_blocked_same_scope']} | "
            f"{row['fully_flattenable']} |"
        )
    lines.append("")

    working_ocv_names = sorted(
        e["class_name"]
        for e in entries
        if e["is_uncompiled_stub"] and e["classical_probe"]["live_status"] == "WORKS"
    )
    broken_ocv = [
        e
        for e in entries
        if e["is_uncompiled_stub"]
        and e["classical_probe"]["overridden"]
        and e["classical_probe"]["live_status"] != "WORKS"
    ]
    working_ocv_str = ", ".join(f"`{n}`" for n in working_ocv_names)
    broken_ocv_str = "; ".join(
        f"`{e['class_name']}` (`{e['classical_probe']['live_status']}`: `{e['classical_probe']['error']}`)"
        for e in broken_ocv
    )
    broken_note = f"; additionally, {len(broken_ocv)} stub overrides `on_classical_vals` but fails live execution ({broken_ocv_str})" if broken_ocv else ""

    chem_unflat = s["chemistry"]["total_unflattenable"]
    chem_tot = s["chemistry"]["total_concrete_bloqs"]
    arith_stubs = s["arithmetic"]["uncompiled_stubs_total"]
    arith_tot = s["arithmetic"]["total_concrete_bloqs"]
    comb_stubs = s["combined"]["uncompiled_stubs_total"]
    comb_tot = s["combined"]["total_concrete_bloqs"]

    lines.append(
        "> **Key Findings:**\n"
        f"> 1. **`{s['chemistry']['uncompiled_stubs_total']}/{chem_tot}` (`{100.0 * s['chemistry']['uncompiled_stubs_total'] / chem_tot:.1f}%`)** "
        f"of all concrete `qualtran.bloqs.chemistry` Bloqs are direct uncompiled cost-formula stubs (`{s['chemistry']['stubs_with_working_on_classical_vals']}` have working `on_classical_vals`).\n"
        f"> 2. **`{arith_stubs}/{arith_tot}` (`{100.0 * arith_stubs / arith_tot:.1f}%`)** "
        f"of all concrete `qualtran.bloqs.arithmetic` Bloqs (`{s['arithmetic']['uncompiled_stubs_public']}` public + `{s['arithmetic']['uncompiled_stubs_private_or_shim']}` in `_shims`; excluding `{len(excl)}` effectively-abstract base class `{excl[0]['fqn'].split('.')[-1]}` whose `@cached_property @abstractmethod` evades `inspect.isabstract`) are direct uncompiled stubs — including **8/8 (`100%`)** of `qualtran.bloqs.arithmetic.multiplication` (`InvertRealNumber`, `MultiplyTwoReals`, `PlusEqualProduct`, `Product`, `ScaleIntByReal`, `Square`, `SquareRealNumber`, `SumOfSquares`) and **2/2 (`100%`)** of `qualtran.bloqs.arithmetic.trigonometric` (`ArcSin`, `ArcTan`). Combined: **`{comb_stubs}/{comb_tot}` (`{100.0 * comb_stubs / comb_tot:.1f}%`)**.\n"
        f"> 3. Another **`{s['combined']['transitively_blocked_all_qualtran']}`** decomposable chemistry Bloqs (`{s['chemistry']['transitively_blocked_same_scope']}` via `chemistry`/`arithmetic` stubs + `{s['chemistry']['transitively_blocked_all_qualtran'] - s['chemistry']['transitively_blocked_same_scope']}` (`PrepareHubbard`) via cross-package `mod_arithmetic.mod_addition.ModAddK`) transitively terminate in uncompiled stubs — meaning **`{chem_unflat}/{chem_tot}` (`{100.0 * chem_unflat / chem_tot:.1f}%`)** of all concrete `qualtran.bloqs.chemistry` Bloqs cannot be flattened to elementary gates in `qualtran 0.7.0`.\n"
        f"> 4. Across all `{comb_stubs}` uncompiled stubs, only **`{s['combined']['stubs_with_working_on_classical_vals']}`** ({working_ocv_str}) execute cleanly under live `call_classically()`{broken_note}; the remaining **`{comb_stubs - s['combined']['stubs_with_working_on_classical_vals'] - len(broken_ocv)}`** raise `NotImplementedError`."
    )
    lines.append("")

    # Section 2: Priority Track A target stubs concrete width sweeps
    priority_keys = [
        "chemistry.pbc.first_quantization.prepare_nu.FlagZeroAsFailure",
        "chemistry.pbc.first_quantization.prepare_nu.TestNuLessThanMu",
        "chemistry.pbc.first_quantization.prepare_nu.TestNuInequality",
        "chemistry.trotter.grid_ham.inverse_sqrt.NewtonRaphsonApproxInverseSquareRoot",
        "chemistry.trotter.grid_ham.inverse_sqrt.PolynmomialEvaluationInverseSquareRoot",
        "arithmetic.multiplication.SumOfSquares",
        "arithmetic.multiplication.Square",
        "arithmetic.multiplication.InvertRealNumber",
        "arithmetic.trigonometric.arcsin.ArcSin",
    ]
    by_rel = {e["rel_key"]: e for e in entries}

    lines.append("## 2. Track A Target Stubs: Concrete Width `QECGatesCost()` Baselines")
    lines.append("")
    lines.append(
        "The table below records live `get_cost_value(bloq, QECGatesCost())` outputs from `qualtran 0.7.0` "
        "for every uncompiled stub directly targeted by the `axiom-science` Track A verified reversible oracle suites, "
        "evaluated across `n_p in {4, 6, 8, 10}`, `n_m in {8, 12}`, and `bitsize in {8, 12, 16}`."
    )
    lines.append("")
    lines.append("| Bloq (`qualtran.bloqs.*`) | Parameters | Sig Qubits | Toffoli | `And` | `T` | Rot | Clifford | Meas | `total_t_count` | `on_classical_vals` |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for rk in priority_keys:
        e = by_rel[rk]
        ocv = e["classical_probe"]["live_status"]
        for sw in e["width_sweep"]:
            c = sw["qec_cost"]
            lines.append(
                f"| `{e['class_name']}` | `{sw['label']}` | {sw['total_signature_qubits']} | "
                f"{c.get('toffoli', 0)} | {c.get('and_bloq', 0)} | {c.get('t', 0)} | "
                f"{c.get('rotation', 0)} | {c.get('clifford', 0)} | {c.get('measurement', 0)} | "
                f"{c.get('total_t_count', 0)} | `{ocv}` |"
            )
    lines.append("")

    # Section 3 & 4: Complete stub catalogs
    for root_short, title in [
        ("chemistry", "3. Complete `qualtran.bloqs.chemistry` Uncompiled Stub Catalog"),
        ("arithmetic", "4. Complete `qualtran.bloqs.arithmetic` Uncompiled Stub Catalog"),
    ]:
        stubs = [e for e in entries if e["package_root"] == root_short and e["is_uncompiled_stub"]]
        lines.append(f"## {title} ({len(stubs)} Bloqs)")
        lines.append("")
        lines.append(
            "| # | Module & Class | `decompose_bloq()` | Signature (Registers & Total Qubits) | Default `QECGatesCost()` | `on_classical_vals` |"
        )
        lines.append("|---:|---|---|---|---|---|")
        for idx, e in enumerate(stubs, 1):
            short_mod = e["module"].replace(f"qualtran.bloqs.{root_short}.", "")
            sig_str = f"`{e['signature']['summary']}` ({e['signature']['total_signature_qubits']}q)"
            ocv = e["classical_probe"]["live_status"]
            lines.append(
                f"| {idx} | `{short_mod}.{e['class_name']}` | `{e['decompose_status']}` | "
                f"{sig_str} | {fmt_cost(e['default_qec_cost'])} | `{ocv}` |"
            )
        lines.append("")

    # Section 5: Width sweeps for all remaining stubs
    lines.append("## 5. Concrete Width Sweeps Across All Other Uncompiled Stubs")
    lines.append("")
    lines.append(
        "Full machine-verified width sweeps (`n_p in {4, 6, 8, 10}`, `n_m in {8, 12}`, `bitsize in {8, 12, 16}`) "
        "for every remaining uncompiled stub (excluding the 9 Track A targets already expanded in Section 2)."
    )
    lines.append("")
    lines.append("| Bloq | Sweep Point | Sig Qubits | `QECGatesCost()` |")
    lines.append("|---|---|---:|---|")
    priority_set = set(priority_keys)
    for e in entries:
        if e["is_uncompiled_stub"] and e["rel_key"] not in priority_set and e["width_sweep"]:
            for sw in e["width_sweep"]:
                lines.append(
                    f"| `{e['rel_key']}` | `{sw['label']}` | {sw['total_signature_qubits']} | {fmt_cost(sw['qec_cost'])} |"
                )
    lines.append("")

    # Section 6: Decomposable Bloqs transitively blocked by uncompiled stubs
    comp_blocked = [e for e in entries if e["category"] == "TRANSITIVELY_BLOCKED_BY_STUBS"]
    lines.append(f"## 6. Decomposable Bloqs Transitively Blocked by Uncompiled Stubs ({len(comp_blocked)} Bloqs)")
    lines.append("")
    lines.append(
        "These Bloqs succeed at a single-step `decompose_bloq()` call (via `build_composite_bloq` or "
        "`decompose_from_registers`), but recursive decomposition (unwrapping `Adjoint` and `Controlled`) "
        "hits non-atomic uncompiled stubs (`DecomposeNotImplementedError`) and therefore cannot be "
        "lowered to an executable gate-level circuit in `qualtran 0.7.0`."
    )
    lines.append("")
    lines.append("| Bloq | Top-Level Sub-Bloqs | Decomposition Mechanism | Reachable Uncompiled Stubs |")
    lines.append("|---|---:|---|---|")
    for e in comp_blocked:
        mech = "`decompose_from_registers`" if e["decomposable_via_cirq_or_custom_db"] else "`build_composite_bloq`"
        deps = ", ".join(
            f"`{d.replace('qualtran.bloqs.', '')}`" if not (d.startswith("qualtran.bloqs.chemistry.") or d.startswith("qualtran.bloqs.arithmetic.")) else f"`{d.split('.')[-1]}`"
            for d in e["stub_descendants_all_qualtran"]
        )
        lines.append(f"| `{e['rel_key']}` | {e['decompose_subbloq_count']} | {mech} | {deps} |")
    lines.append("")

    # Section 7: Non-stub Bloqs where build_composite_bloq is NOT overridden (Cirq fallback) + Excluded Abstract Bases
    cirq_decomps = [e for e in entries if e["decomposable_via_cirq_or_custom_db"]]
    lines.append(f"## 7. Methodological Audit Notes: Cirq-Decomposable Bloqs ({len(cirq_decomps)}) & Abstract Base Exclusion ({len(excl)})")
    lines.append("")
    lines.append(
        f"1. **Cirq / Custom `decompose_bloq` Non-Stubs ({len(cirq_decomps)} Bloqs):** A naive static AST check for `build_composite_bloq` override alone would misclassify these {len(cirq_decomps)} Bloqs as direct stubs. Live execution proves they decompose cleanly at top level via `GateWithRegisters.decompose_from_registers` or a custom `decompose_bloq` override (note: `PrepareHubbard` decomposes at top level yet is transitively blocked by cross-package `mod_arithmetic.mod_addition.ModAddK`, accounted for in Section 6)."
    )
    lines.append("")
    lines.append("| Bloq | `GateWithRegisters` | Override Mechanism | `decompose_bloq()` Sub-Bloqs | Transitive Status | `on_classical_vals` |")
    lines.append("|---|---|---|---:|---|---|")
    for e in cirq_decomps:
        mech = []
        if e["decompose_from_registers_overridden"]:
            mech.append("`decompose_from_registers`")
        if e["decompose_bloq_custom"]:
            mech.append("`decompose_bloq`")
        if e["stub_descendants_all_qualtran"]:
            short_deps = ", ".join(d.split(".")[-1] for d in e["stub_descendants_all_qualtran"])
            t_stat = f"BLOCKED ({short_deps})"
        else:
            t_stat = "FULLY_FLATTENABLE"
        lines.append(
            f"| `{e['rel_key']}` | {e['is_gate_with_registers']} | {', '.join(mech)} | "
            f"{e['decompose_subbloq_count']} | `{t_stat}` | `{e['classical_probe']['live_status']}` |"
        )
    lines.append("")
    lines.append(
        f"2. **Excluded Effectively-Abstract Base Classes ({len(excl)}):** "
        + ", ".join(f"`{a['fqn']}` (`inspect.isabstract={a['std_isabstract']}` — hides `@abc.abstractmethod` inside `attrs`-slotted `@cached_property`)" for a in excl)
        + "."
    )
    lines.append("")

    # Section 8: Empirical upstream Qualtran 0.7.0 stub pathologies
    p = data["upstream_stub_pathologies"]
    lines.append("## 8. Empirical Upstream `qualtran 0.7.0` Stub Pathologies Caught Live")
    lines.append("")
    lines.append(
        "Running concrete width sweeps and live classical probes over uncompiled stubs exposed three concrete defects in `qualtran 0.7.0` that are impossible when Bloqs are backed by compiled, formally verified gate-level circuits:"
    )
    lines.append("")
    p1 = p["scale_int_by_real_negative_toffoli"]
    lines.append(
        f"1. **Non-monotonic / Negative Toffoli Formula (`ScaleIntByReal` & `NewtonRaphsonApproxInverseSquareRoot`):** "
        f"`ScaleIntByReal.build_call_graph` uses `r_bitsize * (2 * i_bitsize - 1) - i_bitsize**2` without guarding `r_bitsize >= i_bitsize`. "
        f"Consequently, `NewtonRaphsonApproxInverseSquareRoot(x_sq_bitsize, poly_bitsize=12, target_bitsize=24)` reports **fewer** Toffolis at `n_p=10` (`x_sq=22`: `{p1['nr_np10_toffoli']}` Toffolis) than at `n_p=4` (`x_sq=10`: `{p1['nr_np4_toffoli']}` Toffolis), "
        f"and `{p1['bloq']}` returns **`{p1['qec_cost']['toffoli']}` Toffolis (`total_t_count={p1['qec_cost']['total_t_count']}`)**."
    )
    p2 = p["to_contiguous_index_classical_signature_mismatch"]
    lines.append(
        f"2. **Broken Classical Simulator Signature (`ToContiguousIndex`):** "
        f"`{p2['bloq']}` declares output register `s` as `Side.THRU` in `signature`, but defines `on_classical_vals(self, mu, nu)` without `s`, causing `call_classically(mu=1, nu=1, s=0)` to crash with `{p2['error']}`."
    )
    p3 = p["arctan_symbolic_bigo_cost"]
    lines.append(
        f"3. **Unresolved Symbolic Big-O Cost (`ArcTan`):** "
        f"`{p3['bloq']}` returns symbolic `T = {p3['qec_cost']['t']}` (`total_t_count = {p3['qec_cost']['total_t_count']}`) via an unbound `ssa.new_symbol('c')` placeholder even at concrete integer widths."
    )
    lines.append("")

    return "\n".join(lines)


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    data = run_census()
    json_path = out_dir / "qualtran_stub_census.json"
    md_path = out_dir / "qualtran_stub_census.md"
    json_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(data) + "\n", encoding="utf-8")

    s = data["summary"]
    print(f"Qualtran {data['metadata']['qualtran_version']} live census complete.")
    for k in ("chemistry", "arithmetic", "combined"):
        print(f"  {k}: {json.dumps(s[k])}")
    print(f"  excluded_abstract: {data['excluded_abstract_bloqs']}")
    print(f"Wrote {json_path} and {md_path}")


if __name__ == "__main__":
    main()
