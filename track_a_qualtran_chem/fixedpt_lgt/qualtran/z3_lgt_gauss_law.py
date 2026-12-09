"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class Z3LgtGaussLawBloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `z3_lgt_gauss_law`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 8), Register("out", 1)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(26)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        [q[0], q[2]], q[9] = bb.add(Toffoli(), ctrl=[q[0], q[2]], target=q[9])
        [q[1], q[3]], q[10] = bb.add(Toffoli(), ctrl=[q[1], q[3]], target=q[10])
        q[0], q[11] = bb.add(CNOT(), ctrl=q[0], target=q[11])
        q[1], q[11] = bb.add(CNOT(), ctrl=q[1], target=q[11])
        q[2], q[12] = bb.add(CNOT(), ctrl=q[2], target=q[12])
        q[3], q[12] = bb.add(CNOT(), ctrl=q[3], target=q[12])
        [q[11], q[12]], q[13] = bb.add(Toffoli(), ctrl=[q[11], q[12]], target=q[13])
        q[0], q[14] = bb.add(CNOT(), ctrl=q[0], target=q[14])
        q[2], q[14] = bb.add(CNOT(), ctrl=q[2], target=q[14])
        q[13], q[15] = bb.add(CNOT(), ctrl=q[13], target=q[15])
        q[14], q[15] = bb.add(CNOT(), ctrl=q[14], target=q[15])
        q[9], q[16] = bb.add(CNOT(), ctrl=q[9], target=q[16])
        q[15], q[16] = bb.add(CNOT(), ctrl=q[15], target=q[16])
        q[1], q[17] = bb.add(CNOT(), ctrl=q[1], target=q[17])
        q[3], q[17] = bb.add(CNOT(), ctrl=q[3], target=q[17])
        q[13], q[18] = bb.add(CNOT(), ctrl=q[13], target=q[18])
        q[17], q[18] = bb.add(CNOT(), ctrl=q[17], target=q[18])
        q[10], q[19] = bb.add(CNOT(), ctrl=q[10], target=q[19])
        q[18], q[19] = bb.add(CNOT(), ctrl=q[18], target=q[19])
        [q[4], q[6]], q[20] = bb.add(Toffoli(), ctrl=[q[4], q[6]], target=q[20])
        [q[5], q[7]], q[21] = bb.add(Toffoli(), ctrl=[q[5], q[7]], target=q[21])
        q[4], q[22] = bb.add(CNOT(), ctrl=q[4], target=q[22])
        q[5], q[22] = bb.add(CNOT(), ctrl=q[5], target=q[22])
        q[6], q[23] = bb.add(CNOT(), ctrl=q[6], target=q[23])
        q[7], q[23] = bb.add(CNOT(), ctrl=q[7], target=q[23])
        [q[22], q[23]], q[24] = bb.add(Toffoli(), ctrl=[q[22], q[23]], target=q[24])
        q[4], q[25] = bb.add(CNOT(), ctrl=q[4], target=q[25])
        q[6], q[25] = bb.add(CNOT(), ctrl=q[6], target=q[25])
        q[24], q[26] = bb.add(CNOT(), ctrl=q[24], target=q[26])
        q[25], q[26] = bb.add(CNOT(), ctrl=q[25], target=q[26])
        q[20], q[27] = bb.add(CNOT(), ctrl=q[20], target=q[27])
        q[26], q[27] = bb.add(CNOT(), ctrl=q[26], target=q[27])
        q[5], q[28] = bb.add(CNOT(), ctrl=q[5], target=q[28])
        q[7], q[28] = bb.add(CNOT(), ctrl=q[7], target=q[28])
        q[24], q[29] = bb.add(CNOT(), ctrl=q[24], target=q[29])
        q[28], q[29] = bb.add(CNOT(), ctrl=q[28], target=q[29])
        q[21], q[30] = bb.add(CNOT(), ctrl=q[21], target=q[30])
        q[29], q[30] = bb.add(CNOT(), ctrl=q[29], target=q[30])
        q[16], q[31] = bb.add(CNOT(), ctrl=q[16], target=q[31])
        q[27], q[31] = bb.add(CNOT(), ctrl=q[27], target=q[31])
        q[19], q[32] = bb.add(CNOT(), ctrl=q[19], target=q[32])
        q[30], q[32] = bb.add(CNOT(), ctrl=q[30], target=q[32])
        q[31], q[33] = bb.add(CNOT(), ctrl=q[31], target=q[33])
        q[33] = bb.add(XGate(), q=q[33])
        q[32], q[34] = bb.add(CNOT(), ctrl=q[32], target=q[34])
        q[34] = bb.add(XGate(), q=q[34])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[33], q[34]], q[8] = bb.add(Toffoli(), ctrl=[q[33], q[34]], target=q[8])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        q[34] = bb.add(XGate(), q=q[34])
        q[32], q[34] = bb.add(CNOT(), ctrl=q[32], target=q[34])
        q[33] = bb.add(XGate(), q=q[33])
        q[31], q[33] = bb.add(CNOT(), ctrl=q[31], target=q[33])
        q[30], q[32] = bb.add(CNOT(), ctrl=q[30], target=q[32])
        q[19], q[32] = bb.add(CNOT(), ctrl=q[19], target=q[32])
        q[27], q[31] = bb.add(CNOT(), ctrl=q[27], target=q[31])
        q[16], q[31] = bb.add(CNOT(), ctrl=q[16], target=q[31])
        q[29], q[30] = bb.add(CNOT(), ctrl=q[29], target=q[30])
        q[21], q[30] = bb.add(CNOT(), ctrl=q[21], target=q[30])
        q[28], q[29] = bb.add(CNOT(), ctrl=q[28], target=q[29])
        q[24], q[29] = bb.add(CNOT(), ctrl=q[24], target=q[29])
        q[7], q[28] = bb.add(CNOT(), ctrl=q[7], target=q[28])
        q[5], q[28] = bb.add(CNOT(), ctrl=q[5], target=q[28])
        q[26], q[27] = bb.add(CNOT(), ctrl=q[26], target=q[27])
        q[20], q[27] = bb.add(CNOT(), ctrl=q[20], target=q[27])
        q[25], q[26] = bb.add(CNOT(), ctrl=q[25], target=q[26])
        q[24], q[26] = bb.add(CNOT(), ctrl=q[24], target=q[26])
        q[6], q[25] = bb.add(CNOT(), ctrl=q[6], target=q[25])
        q[4], q[25] = bb.add(CNOT(), ctrl=q[4], target=q[25])
        [q[22], q[23]], q[24] = bb.add(Toffoli(), ctrl=[q[22], q[23]], target=q[24])
        q[7], q[23] = bb.add(CNOT(), ctrl=q[7], target=q[23])
        q[6], q[23] = bb.add(CNOT(), ctrl=q[6], target=q[23])
        q[5], q[22] = bb.add(CNOT(), ctrl=q[5], target=q[22])
        q[4], q[22] = bb.add(CNOT(), ctrl=q[4], target=q[22])
        [q[5], q[7]], q[21] = bb.add(Toffoli(), ctrl=[q[5], q[7]], target=q[21])
        [q[4], q[6]], q[20] = bb.add(Toffoli(), ctrl=[q[4], q[6]], target=q[20])
        q[18], q[19] = bb.add(CNOT(), ctrl=q[18], target=q[19])
        q[10], q[19] = bb.add(CNOT(), ctrl=q[10], target=q[19])
        q[17], q[18] = bb.add(CNOT(), ctrl=q[17], target=q[18])
        q[13], q[18] = bb.add(CNOT(), ctrl=q[13], target=q[18])
        q[3], q[17] = bb.add(CNOT(), ctrl=q[3], target=q[17])
        q[1], q[17] = bb.add(CNOT(), ctrl=q[1], target=q[17])
        q[15], q[16] = bb.add(CNOT(), ctrl=q[15], target=q[16])
        q[9], q[16] = bb.add(CNOT(), ctrl=q[9], target=q[16])
        q[14], q[15] = bb.add(CNOT(), ctrl=q[14], target=q[15])
        q[13], q[15] = bb.add(CNOT(), ctrl=q[13], target=q[15])
        q[2], q[14] = bb.add(CNOT(), ctrl=q[2], target=q[14])
        q[0], q[14] = bb.add(CNOT(), ctrl=q[0], target=q[14])
        [q[11], q[12]], q[13] = bb.add(Toffoli(), ctrl=[q[11], q[12]], target=q[13])
        q[3], q[12] = bb.add(CNOT(), ctrl=q[3], target=q[12])
        q[2], q[12] = bb.add(CNOT(), ctrl=q[2], target=q[12])
        q[1], q[11] = bb.add(CNOT(), ctrl=q[1], target=q[11])
        q[0], q[11] = bb.add(CNOT(), ctrl=q[0], target=q[11])
        [q[1], q[3]], q[10] = bb.add(Toffoli(), ctrl=[q[1], q[3]], target=q[10])
        [q[0], q[2]], q[9] = bb.add(Toffoli(), ctrl=[q[0], q[2]], target=q[9])

        for aq in q[9:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:8]), "out": q[8]}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(Z3LgtGaussLawBloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
