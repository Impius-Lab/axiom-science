"""Bug (i): Corrupted Phase-3 Bennett uncompute Bloq (1 omitted Toffoli).

Derived from `bug_i_clean_bloq.py` (`FlagZero4bitBloq`) by omitting a single
Phase-3 uncomputation gate (`[q[8], q[9]], q[10] = bb.add(Toffoli(), ...)`).

Classical output-only fuzzing observes 100% bit-exact `out` values across ALL
2^4 = 16 computational-basis inputs (0% catch rate at 10^4, 10^5, 10^6 shots),
while live Cirq/Qualtran statevector verification deterministically catches:
  - Nonzero ancilla garbage leakage (norm = 1.0 on inputs with b2=0, b3=0)
  - Broken involution U_f^2 != I (||U_f^2 |0000,0,0> - |0000,0,0>||_2 = sqrt(2)).
"""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, QBit, QUInt, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate


@frozen
class CorruptedFlagZero4bitBloq(Bloq):
    """Intentionally corrupted uncompute variant of FlagZero4bitBloq."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", QUInt(4)), Register("out", QBit())])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(6)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        q[0], q[5] = bb.add(CNOT(), ctrl=q[0], target=q[5])
        q[5] = bb.add(XGate(), q=q[5])
        q[1], q[6] = bb.add(CNOT(), ctrl=q[1], target=q[6])
        q[6] = bb.add(XGate(), q=q[6])
        [q[5], q[6]], q[7] = bb.add(Toffoli(), ctrl=[q[5], q[6]], target=q[7])
        q[2], q[8] = bb.add(CNOT(), ctrl=q[2], target=q[8])
        q[8] = bb.add(XGate(), q=q[8])
        q[3], q[9] = bb.add(CNOT(), ctrl=q[3], target=q[9])
        q[9] = bb.add(XGate(), q=q[9])
        [q[8], q[9]], q[10] = bb.add(Toffoli(), ctrl=[q[8], q[9]], target=q[10])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[7], q[10]], q[4] = bb.add(Toffoli(), ctrl=[q[7], q[10]], target=q[4])

        # Phase 3: CORRUPTED Bennett uncompute — missing [q[8], q[9]], q[10] Toffoli!
        q[9] = bb.add(XGate(), q=q[9])
        q[3], q[9] = bb.add(CNOT(), ctrl=q[3], target=q[9])
        q[8] = bb.add(XGate(), q=q[8])
        q[2], q[8] = bb.add(CNOT(), ctrl=q[2], target=q[8])
        [q[5], q[6]], q[7] = bb.add(Toffoli(), ctrl=[q[5], q[6]], target=q[7])
        q[6] = bb.add(XGate(), q=q[6])
        q[1], q[6] = bb.add(CNOT(), ctrl=q[1], target=q[6])
        q[5] = bb.add(XGate(), q=q[5])
        q[0], q[5] = bb.add(CNOT(), ctrl=q[0], target=q[5])

        for aq in q[5:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:4]), "out": q[4]}
