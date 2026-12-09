"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class FlagZeroAsFailureEq80Np6Bloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `flag_zero_as_failure_eq80_np6`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 24), Register("out", 1)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(40)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        q[0], q[25] = bb.add(CNOT(), ctrl=q[0], target=q[25])
        q[25] = bb.add(XGate(), q=q[25])
        q[1], q[26] = bb.add(CNOT(), ctrl=q[1], target=q[26])
        q[26] = bb.add(XGate(), q=q[26])
        [q[25], q[26]], q[27] = bb.add(Toffoli(), ctrl=[q[25], q[26]], target=q[27])
        q[2], q[28] = bb.add(CNOT(), ctrl=q[2], target=q[28])
        q[28] = bb.add(XGate(), q=q[28])
        q[3], q[29] = bb.add(CNOT(), ctrl=q[3], target=q[29])
        q[29] = bb.add(XGate(), q=q[29])
        [q[28], q[29]], q[30] = bb.add(Toffoli(), ctrl=[q[28], q[29]], target=q[30])
        q[4], q[31] = bb.add(CNOT(), ctrl=q[4], target=q[31])
        q[31] = bb.add(XGate(), q=q[31])
        q[5], q[32] = bb.add(CNOT(), ctrl=q[5], target=q[32])
        q[32] = bb.add(XGate(), q=q[32])
        [q[31], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[31], q[32]], target=q[33])
        [q[27], q[30]], q[34] = bb.add(Toffoli(), ctrl=[q[27], q[30]], target=q[34])
        [q[6], q[33]], q[35] = bb.add(Toffoli(), ctrl=[q[6], q[33]], target=q[35])
        [q[34], q[35]], q[36] = bb.add(Toffoli(), ctrl=[q[34], q[35]], target=q[36])
        q[36], q[37] = bb.add(CNOT(), ctrl=q[36], target=q[37])
        q[37] = bb.add(XGate(), q=q[37])
        q[8], q[38] = bb.add(CNOT(), ctrl=q[8], target=q[38])
        q[38] = bb.add(XGate(), q=q[38])
        q[9], q[39] = bb.add(CNOT(), ctrl=q[9], target=q[39])
        q[39] = bb.add(XGate(), q=q[39])
        [q[38], q[39]], q[40] = bb.add(Toffoli(), ctrl=[q[38], q[39]], target=q[40])
        q[10], q[41] = bb.add(CNOT(), ctrl=q[10], target=q[41])
        q[41] = bb.add(XGate(), q=q[41])
        q[11], q[42] = bb.add(CNOT(), ctrl=q[11], target=q[42])
        q[42] = bb.add(XGate(), q=q[42])
        [q[41], q[42]], q[43] = bb.add(Toffoli(), ctrl=[q[41], q[42]], target=q[43])
        q[12], q[44] = bb.add(CNOT(), ctrl=q[12], target=q[44])
        q[44] = bb.add(XGate(), q=q[44])
        q[13], q[45] = bb.add(CNOT(), ctrl=q[13], target=q[45])
        q[45] = bb.add(XGate(), q=q[45])
        [q[44], q[45]], q[46] = bb.add(Toffoli(), ctrl=[q[44], q[45]], target=q[46])
        [q[40], q[43]], q[47] = bb.add(Toffoli(), ctrl=[q[40], q[43]], target=q[47])
        [q[14], q[46]], q[48] = bb.add(Toffoli(), ctrl=[q[14], q[46]], target=q[48])
        [q[47], q[48]], q[49] = bb.add(Toffoli(), ctrl=[q[47], q[48]], target=q[49])
        q[49], q[50] = bb.add(CNOT(), ctrl=q[49], target=q[50])
        q[50] = bb.add(XGate(), q=q[50])
        [q[37], q[50]], q[51] = bb.add(Toffoli(), ctrl=[q[37], q[50]], target=q[51])
        q[16], q[52] = bb.add(CNOT(), ctrl=q[16], target=q[52])
        q[52] = bb.add(XGate(), q=q[52])
        q[17], q[53] = bb.add(CNOT(), ctrl=q[17], target=q[53])
        q[53] = bb.add(XGate(), q=q[53])
        [q[52], q[53]], q[54] = bb.add(Toffoli(), ctrl=[q[52], q[53]], target=q[54])
        q[18], q[55] = bb.add(CNOT(), ctrl=q[18], target=q[55])
        q[55] = bb.add(XGate(), q=q[55])
        q[19], q[56] = bb.add(CNOT(), ctrl=q[19], target=q[56])
        q[56] = bb.add(XGate(), q=q[56])
        [q[55], q[56]], q[57] = bb.add(Toffoli(), ctrl=[q[55], q[56]], target=q[57])
        q[20], q[58] = bb.add(CNOT(), ctrl=q[20], target=q[58])
        q[58] = bb.add(XGate(), q=q[58])
        q[21], q[59] = bb.add(CNOT(), ctrl=q[21], target=q[59])
        q[59] = bb.add(XGate(), q=q[59])
        [q[58], q[59]], q[60] = bb.add(Toffoli(), ctrl=[q[58], q[59]], target=q[60])
        [q[54], q[57]], q[61] = bb.add(Toffoli(), ctrl=[q[54], q[57]], target=q[61])
        [q[22], q[60]], q[62] = bb.add(Toffoli(), ctrl=[q[22], q[60]], target=q[62])
        [q[61], q[62]], q[63] = bb.add(Toffoli(), ctrl=[q[61], q[62]], target=q[63])
        q[63], q[64] = bb.add(CNOT(), ctrl=q[63], target=q[64])
        q[64] = bb.add(XGate(), q=q[64])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[51], q[64]], q[24] = bb.add(Toffoli(), ctrl=[q[51], q[64]], target=q[24])
        q[24] = bb.add(XGate(), q=q[24])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        q[64] = bb.add(XGate(), q=q[64])
        q[63], q[64] = bb.add(CNOT(), ctrl=q[63], target=q[64])
        [q[61], q[62]], q[63] = bb.add(Toffoli(), ctrl=[q[61], q[62]], target=q[63])
        [q[22], q[60]], q[62] = bb.add(Toffoli(), ctrl=[q[22], q[60]], target=q[62])
        [q[54], q[57]], q[61] = bb.add(Toffoli(), ctrl=[q[54], q[57]], target=q[61])
        [q[58], q[59]], q[60] = bb.add(Toffoli(), ctrl=[q[58], q[59]], target=q[60])
        q[59] = bb.add(XGate(), q=q[59])
        q[21], q[59] = bb.add(CNOT(), ctrl=q[21], target=q[59])
        q[58] = bb.add(XGate(), q=q[58])
        q[20], q[58] = bb.add(CNOT(), ctrl=q[20], target=q[58])
        [q[55], q[56]], q[57] = bb.add(Toffoli(), ctrl=[q[55], q[56]], target=q[57])
        q[56] = bb.add(XGate(), q=q[56])
        q[19], q[56] = bb.add(CNOT(), ctrl=q[19], target=q[56])
        q[55] = bb.add(XGate(), q=q[55])
        q[18], q[55] = bb.add(CNOT(), ctrl=q[18], target=q[55])
        [q[52], q[53]], q[54] = bb.add(Toffoli(), ctrl=[q[52], q[53]], target=q[54])
        q[53] = bb.add(XGate(), q=q[53])
        q[17], q[53] = bb.add(CNOT(), ctrl=q[17], target=q[53])
        q[52] = bb.add(XGate(), q=q[52])
        q[16], q[52] = bb.add(CNOT(), ctrl=q[16], target=q[52])
        [q[37], q[50]], q[51] = bb.add(Toffoli(), ctrl=[q[37], q[50]], target=q[51])
        q[50] = bb.add(XGate(), q=q[50])
        q[49], q[50] = bb.add(CNOT(), ctrl=q[49], target=q[50])
        [q[47], q[48]], q[49] = bb.add(Toffoli(), ctrl=[q[47], q[48]], target=q[49])
        [q[14], q[46]], q[48] = bb.add(Toffoli(), ctrl=[q[14], q[46]], target=q[48])
        [q[40], q[43]], q[47] = bb.add(Toffoli(), ctrl=[q[40], q[43]], target=q[47])
        [q[44], q[45]], q[46] = bb.add(Toffoli(), ctrl=[q[44], q[45]], target=q[46])
        q[45] = bb.add(XGate(), q=q[45])
        q[13], q[45] = bb.add(CNOT(), ctrl=q[13], target=q[45])
        q[44] = bb.add(XGate(), q=q[44])
        q[12], q[44] = bb.add(CNOT(), ctrl=q[12], target=q[44])
        [q[41], q[42]], q[43] = bb.add(Toffoli(), ctrl=[q[41], q[42]], target=q[43])
        q[42] = bb.add(XGate(), q=q[42])
        q[11], q[42] = bb.add(CNOT(), ctrl=q[11], target=q[42])
        q[41] = bb.add(XGate(), q=q[41])
        q[10], q[41] = bb.add(CNOT(), ctrl=q[10], target=q[41])
        [q[38], q[39]], q[40] = bb.add(Toffoli(), ctrl=[q[38], q[39]], target=q[40])
        q[39] = bb.add(XGate(), q=q[39])
        q[9], q[39] = bb.add(CNOT(), ctrl=q[9], target=q[39])
        q[38] = bb.add(XGate(), q=q[38])
        q[8], q[38] = bb.add(CNOT(), ctrl=q[8], target=q[38])
        q[37] = bb.add(XGate(), q=q[37])
        q[36], q[37] = bb.add(CNOT(), ctrl=q[36], target=q[37])
        [q[34], q[35]], q[36] = bb.add(Toffoli(), ctrl=[q[34], q[35]], target=q[36])
        [q[6], q[33]], q[35] = bb.add(Toffoli(), ctrl=[q[6], q[33]], target=q[35])
        [q[27], q[30]], q[34] = bb.add(Toffoli(), ctrl=[q[27], q[30]], target=q[34])
        [q[31], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[31], q[32]], target=q[33])
        q[32] = bb.add(XGate(), q=q[32])
        q[5], q[32] = bb.add(CNOT(), ctrl=q[5], target=q[32])
        q[31] = bb.add(XGate(), q=q[31])
        q[4], q[31] = bb.add(CNOT(), ctrl=q[4], target=q[31])
        [q[28], q[29]], q[30] = bb.add(Toffoli(), ctrl=[q[28], q[29]], target=q[30])
        q[29] = bb.add(XGate(), q=q[29])
        q[3], q[29] = bb.add(CNOT(), ctrl=q[3], target=q[29])
        q[28] = bb.add(XGate(), q=q[28])
        q[2], q[28] = bb.add(CNOT(), ctrl=q[2], target=q[28])
        [q[25], q[26]], q[27] = bb.add(Toffoli(), ctrl=[q[25], q[26]], target=q[27])
        q[26] = bb.add(XGate(), q=q[26])
        q[1], q[26] = bb.add(CNOT(), ctrl=q[1], target=q[26])
        q[25] = bb.add(XGate(), q=q[25])
        q[0], q[25] = bb.add(CNOT(), ctrl=q[0], target=q[25])

        for aq in q[25:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:24]), "out": q[24]}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(FlagZeroAsFailureEq80Np6Bloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
