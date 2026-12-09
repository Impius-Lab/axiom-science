"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class VerifiedMagLt4Bloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `verified_mag_lt_4`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 16), Register("out", 1)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(22)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        q[2], q[17] = bb.add(CNOT(), ctrl=q[2], target=q[17])
        q[17] = bb.add(XGate(), q=q[17])
        q[3], q[18] = bb.add(CNOT(), ctrl=q[3], target=q[18])
        q[18] = bb.add(XGate(), q=q[18])
        [q[17], q[18]], q[19] = bb.add(Toffoli(), ctrl=[q[17], q[18]], target=q[19])
        q[4], q[20] = bb.add(CNOT(), ctrl=q[4], target=q[20])
        q[20] = bb.add(XGate(), q=q[20])
        q[5], q[21] = bb.add(CNOT(), ctrl=q[5], target=q[21])
        q[21] = bb.add(XGate(), q=q[21])
        [q[20], q[21]], q[22] = bb.add(Toffoli(), ctrl=[q[20], q[21]], target=q[22])
        q[6], q[23] = bb.add(CNOT(), ctrl=q[6], target=q[23])
        q[23] = bb.add(XGate(), q=q[23])
        q[7], q[24] = bb.add(CNOT(), ctrl=q[7], target=q[24])
        q[24] = bb.add(XGate(), q=q[24])
        [q[23], q[24]], q[25] = bb.add(Toffoli(), ctrl=[q[23], q[24]], target=q[25])
        [q[19], q[22]], q[26] = bb.add(Toffoli(), ctrl=[q[19], q[22]], target=q[26])
        [q[25], q[26]], q[27] = bb.add(Toffoli(), ctrl=[q[25], q[26]], target=q[27])
        q[10], q[28] = bb.add(CNOT(), ctrl=q[10], target=q[28])
        q[28] = bb.add(XGate(), q=q[28])
        q[11], q[29] = bb.add(CNOT(), ctrl=q[11], target=q[29])
        q[29] = bb.add(XGate(), q=q[29])
        [q[28], q[29]], q[30] = bb.add(Toffoli(), ctrl=[q[28], q[29]], target=q[30])
        q[12], q[31] = bb.add(CNOT(), ctrl=q[12], target=q[31])
        q[31] = bb.add(XGate(), q=q[31])
        q[13], q[32] = bb.add(CNOT(), ctrl=q[13], target=q[32])
        q[32] = bb.add(XGate(), q=q[32])
        [q[31], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[31], q[32]], target=q[33])
        q[14], q[34] = bb.add(CNOT(), ctrl=q[14], target=q[34])
        q[34] = bb.add(XGate(), q=q[34])
        q[15], q[35] = bb.add(CNOT(), ctrl=q[15], target=q[35])
        q[35] = bb.add(XGate(), q=q[35])
        [q[34], q[35]], q[36] = bb.add(Toffoli(), ctrl=[q[34], q[35]], target=q[36])
        [q[30], q[33]], q[37] = bb.add(Toffoli(), ctrl=[q[30], q[33]], target=q[37])
        [q[36], q[37]], q[38] = bb.add(Toffoli(), ctrl=[q[36], q[37]], target=q[38])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[27], q[38]], q[16] = bb.add(Toffoli(), ctrl=[q[27], q[38]], target=q[16])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        [q[36], q[37]], q[38] = bb.add(Toffoli(), ctrl=[q[36], q[37]], target=q[38])
        [q[30], q[33]], q[37] = bb.add(Toffoli(), ctrl=[q[30], q[33]], target=q[37])
        [q[34], q[35]], q[36] = bb.add(Toffoli(), ctrl=[q[34], q[35]], target=q[36])
        q[35] = bb.add(XGate(), q=q[35])
        q[15], q[35] = bb.add(CNOT(), ctrl=q[15], target=q[35])
        q[34] = bb.add(XGate(), q=q[34])
        q[14], q[34] = bb.add(CNOT(), ctrl=q[14], target=q[34])
        [q[31], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[31], q[32]], target=q[33])
        q[32] = bb.add(XGate(), q=q[32])
        q[13], q[32] = bb.add(CNOT(), ctrl=q[13], target=q[32])
        q[31] = bb.add(XGate(), q=q[31])
        q[12], q[31] = bb.add(CNOT(), ctrl=q[12], target=q[31])
        [q[28], q[29]], q[30] = bb.add(Toffoli(), ctrl=[q[28], q[29]], target=q[30])
        q[29] = bb.add(XGate(), q=q[29])
        q[11], q[29] = bb.add(CNOT(), ctrl=q[11], target=q[29])
        q[28] = bb.add(XGate(), q=q[28])
        q[10], q[28] = bb.add(CNOT(), ctrl=q[10], target=q[28])
        [q[25], q[26]], q[27] = bb.add(Toffoli(), ctrl=[q[25], q[26]], target=q[27])
        [q[19], q[22]], q[26] = bb.add(Toffoli(), ctrl=[q[19], q[22]], target=q[26])
        [q[23], q[24]], q[25] = bb.add(Toffoli(), ctrl=[q[23], q[24]], target=q[25])
        q[24] = bb.add(XGate(), q=q[24])
        q[7], q[24] = bb.add(CNOT(), ctrl=q[7], target=q[24])
        q[23] = bb.add(XGate(), q=q[23])
        q[6], q[23] = bb.add(CNOT(), ctrl=q[6], target=q[23])
        [q[20], q[21]], q[22] = bb.add(Toffoli(), ctrl=[q[20], q[21]], target=q[22])
        q[21] = bb.add(XGate(), q=q[21])
        q[5], q[21] = bb.add(CNOT(), ctrl=q[5], target=q[21])
        q[20] = bb.add(XGate(), q=q[20])
        q[4], q[20] = bb.add(CNOT(), ctrl=q[4], target=q[20])
        [q[17], q[18]], q[19] = bb.add(Toffoli(), ctrl=[q[17], q[18]], target=q[19])
        q[18] = bb.add(XGate(), q=q[18])
        q[3], q[18] = bb.add(CNOT(), ctrl=q[3], target=q[18])
        q[17] = bb.add(XGate(), q=q[17])
        q[2], q[17] = bb.add(CNOT(), ctrl=q[2], target=q[17])

        for aq in q[17:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:16]), "out": q[16]}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(VerifiedMagLt4Bloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
