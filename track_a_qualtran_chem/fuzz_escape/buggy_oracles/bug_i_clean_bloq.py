"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class FlagZero4bitBloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `flag_zero_4bit`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 4), Register("out", 1)])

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

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        [q[8], q[9]], q[10] = bb.add(Toffoli(), ctrl=[q[8], q[9]], target=q[10])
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


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(FlagZero4bitBloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
