"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class TestNuLessThanMuFusedNp4Bloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `test_nu_less_than_mu_fused_np4`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 32), Register("out", 1)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(38)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        q[8], q[33] = bb.add(CNOT(), ctrl=q[8], target=q[33])
        q[33] = bb.add(XGate(), q=q[33])
        q[16], q[34] = bb.add(CNOT(), ctrl=q[16], target=q[34])
        q[34] = bb.add(XGate(), q=q[34])
        [q[33], q[34]], q[35] = bb.add(Toffoli(), ctrl=[q[33], q[34]], target=q[35])
        q[9], q[36] = bb.add(CNOT(), ctrl=q[9], target=q[36])
        q[36] = bb.add(XGate(), q=q[36])
        q[17], q[37] = bb.add(CNOT(), ctrl=q[17], target=q[37])
        q[37] = bb.add(XGate(), q=q[37])
        [q[36], q[37]], q[38] = bb.add(Toffoli(), ctrl=[q[36], q[37]], target=q[38])
        q[10], q[39] = bb.add(CNOT(), ctrl=q[10], target=q[39])
        q[39] = bb.add(XGate(), q=q[39])
        q[18], q[40] = bb.add(CNOT(), ctrl=q[18], target=q[40])
        q[40] = bb.add(XGate(), q=q[40])
        [q[39], q[40]], q[41] = bb.add(Toffoli(), ctrl=[q[39], q[40]], target=q[41])
        q[11], q[42] = bb.add(CNOT(), ctrl=q[11], target=q[42])
        q[42] = bb.add(XGate(), q=q[42])
        q[19], q[43] = bb.add(CNOT(), ctrl=q[19], target=q[43])
        q[43] = bb.add(XGate(), q=q[43])
        [q[42], q[43]], q[44] = bb.add(Toffoli(), ctrl=[q[42], q[43]], target=q[44])
        q[24], q[45] = bb.add(CNOT(), ctrl=q[24], target=q[45])
        q[45] = bb.add(XGate(), q=q[45])
        [q[35], q[45]], q[46] = bb.add(Toffoli(), ctrl=[q[35], q[45]], target=q[46])
        q[25], q[47] = bb.add(CNOT(), ctrl=q[25], target=q[47])
        q[47] = bb.add(XGate(), q=q[47])
        [q[38], q[47]], q[48] = bb.add(Toffoli(), ctrl=[q[38], q[47]], target=q[48])
        q[48], q[49] = bb.add(CNOT(), ctrl=q[48], target=q[49])
        q[49] = bb.add(XGate(), q=q[49])
        q[26], q[50] = bb.add(CNOT(), ctrl=q[26], target=q[50])
        q[50] = bb.add(XGate(), q=q[50])
        [q[41], q[50]], q[51] = bb.add(Toffoli(), ctrl=[q[41], q[50]], target=q[51])
        q[51], q[52] = bb.add(CNOT(), ctrl=q[51], target=q[52])
        q[52] = bb.add(XGate(), q=q[52])
        q[27], q[53] = bb.add(CNOT(), ctrl=q[27], target=q[53])
        q[53] = bb.add(XGate(), q=q[53])
        [q[44], q[53]], q[54] = bb.add(Toffoli(), ctrl=[q[44], q[53]], target=q[54])
        q[54], q[55] = bb.add(CNOT(), ctrl=q[54], target=q[55])
        q[55] = bb.add(XGate(), q=q[55])
        [q[0], q[46]], q[56] = bb.add(Toffoli(), ctrl=[q[0], q[46]], target=q[56])
        q[56], q[57] = bb.add(CNOT(), ctrl=q[56], target=q[57])
        q[57] = bb.add(XGate(), q=q[57])
        q[1], q[58] = bb.add(CNOT(), ctrl=q[1], target=q[58])
        q[58] = bb.add(XGate(), q=q[58])
        q[49], q[59] = bb.add(CNOT(), ctrl=q[49], target=q[59])
        q[57], q[59] = bb.add(CNOT(), ctrl=q[57], target=q[59])
        q[57], q[60] = bb.add(CNOT(), ctrl=q[57], target=q[60])
        q[58], q[60] = bb.add(CNOT(), ctrl=q[58], target=q[60])
        [q[59], q[60]], q[61] = bb.add(Toffoli(), ctrl=[q[59], q[60]], target=q[61])
        q[57], q[62] = bb.add(CNOT(), ctrl=q[57], target=q[62])
        q[61], q[62] = bb.add(CNOT(), ctrl=q[61], target=q[62])
        q[2], q[63] = bb.add(CNOT(), ctrl=q[2], target=q[63])
        q[63] = bb.add(XGate(), q=q[63])
        q[52], q[64] = bb.add(CNOT(), ctrl=q[52], target=q[64])
        q[62], q[64] = bb.add(CNOT(), ctrl=q[62], target=q[64])
        q[62], q[65] = bb.add(CNOT(), ctrl=q[62], target=q[65])
        q[63], q[65] = bb.add(CNOT(), ctrl=q[63], target=q[65])
        [q[64], q[65]], q[66] = bb.add(Toffoli(), ctrl=[q[64], q[65]], target=q[66])
        q[62], q[67] = bb.add(CNOT(), ctrl=q[62], target=q[67])
        q[66], q[67] = bb.add(CNOT(), ctrl=q[66], target=q[67])
        q[3], q[68] = bb.add(CNOT(), ctrl=q[3], target=q[68])
        q[68] = bb.add(XGate(), q=q[68])
        q[55], q[69] = bb.add(CNOT(), ctrl=q[55], target=q[69])
        q[67], q[69] = bb.add(CNOT(), ctrl=q[67], target=q[69])
        q[67], q[70] = bb.add(CNOT(), ctrl=q[67], target=q[70])
        q[68], q[70] = bb.add(CNOT(), ctrl=q[68], target=q[70])

        # Phase 2: Reversible XOR-accumulate into output register
        q[67], q[32] = bb.add(CNOT(), ctrl=q[67], target=q[32])
        [q[69], q[70]], q[32] = bb.add(Toffoli(), ctrl=[q[69], q[70]], target=q[32])
        q[32] = bb.add(XGate(), q=q[32])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        q[68], q[70] = bb.add(CNOT(), ctrl=q[68], target=q[70])
        q[67], q[70] = bb.add(CNOT(), ctrl=q[67], target=q[70])
        q[67], q[69] = bb.add(CNOT(), ctrl=q[67], target=q[69])
        q[55], q[69] = bb.add(CNOT(), ctrl=q[55], target=q[69])
        q[68] = bb.add(XGate(), q=q[68])
        q[3], q[68] = bb.add(CNOT(), ctrl=q[3], target=q[68])
        q[66], q[67] = bb.add(CNOT(), ctrl=q[66], target=q[67])
        q[62], q[67] = bb.add(CNOT(), ctrl=q[62], target=q[67])
        [q[64], q[65]], q[66] = bb.add(Toffoli(), ctrl=[q[64], q[65]], target=q[66])
        q[63], q[65] = bb.add(CNOT(), ctrl=q[63], target=q[65])
        q[62], q[65] = bb.add(CNOT(), ctrl=q[62], target=q[65])
        q[62], q[64] = bb.add(CNOT(), ctrl=q[62], target=q[64])
        q[52], q[64] = bb.add(CNOT(), ctrl=q[52], target=q[64])
        q[63] = bb.add(XGate(), q=q[63])
        q[2], q[63] = bb.add(CNOT(), ctrl=q[2], target=q[63])
        q[61], q[62] = bb.add(CNOT(), ctrl=q[61], target=q[62])
        q[57], q[62] = bb.add(CNOT(), ctrl=q[57], target=q[62])
        [q[59], q[60]], q[61] = bb.add(Toffoli(), ctrl=[q[59], q[60]], target=q[61])
        q[58], q[60] = bb.add(CNOT(), ctrl=q[58], target=q[60])
        q[57], q[60] = bb.add(CNOT(), ctrl=q[57], target=q[60])
        q[57], q[59] = bb.add(CNOT(), ctrl=q[57], target=q[59])
        q[49], q[59] = bb.add(CNOT(), ctrl=q[49], target=q[59])
        q[58] = bb.add(XGate(), q=q[58])
        q[1], q[58] = bb.add(CNOT(), ctrl=q[1], target=q[58])
        q[57] = bb.add(XGate(), q=q[57])
        q[56], q[57] = bb.add(CNOT(), ctrl=q[56], target=q[57])
        [q[0], q[46]], q[56] = bb.add(Toffoli(), ctrl=[q[0], q[46]], target=q[56])
        q[55] = bb.add(XGate(), q=q[55])
        q[54], q[55] = bb.add(CNOT(), ctrl=q[54], target=q[55])
        [q[44], q[53]], q[54] = bb.add(Toffoli(), ctrl=[q[44], q[53]], target=q[54])
        q[53] = bb.add(XGate(), q=q[53])
        q[27], q[53] = bb.add(CNOT(), ctrl=q[27], target=q[53])
        q[52] = bb.add(XGate(), q=q[52])
        q[51], q[52] = bb.add(CNOT(), ctrl=q[51], target=q[52])
        [q[41], q[50]], q[51] = bb.add(Toffoli(), ctrl=[q[41], q[50]], target=q[51])
        q[50] = bb.add(XGate(), q=q[50])
        q[26], q[50] = bb.add(CNOT(), ctrl=q[26], target=q[50])
        q[49] = bb.add(XGate(), q=q[49])
        q[48], q[49] = bb.add(CNOT(), ctrl=q[48], target=q[49])
        [q[38], q[47]], q[48] = bb.add(Toffoli(), ctrl=[q[38], q[47]], target=q[48])
        q[47] = bb.add(XGate(), q=q[47])
        q[25], q[47] = bb.add(CNOT(), ctrl=q[25], target=q[47])
        [q[35], q[45]], q[46] = bb.add(Toffoli(), ctrl=[q[35], q[45]], target=q[46])
        q[45] = bb.add(XGate(), q=q[45])
        q[24], q[45] = bb.add(CNOT(), ctrl=q[24], target=q[45])
        [q[42], q[43]], q[44] = bb.add(Toffoli(), ctrl=[q[42], q[43]], target=q[44])
        q[43] = bb.add(XGate(), q=q[43])
        q[19], q[43] = bb.add(CNOT(), ctrl=q[19], target=q[43])
        q[42] = bb.add(XGate(), q=q[42])
        q[11], q[42] = bb.add(CNOT(), ctrl=q[11], target=q[42])
        [q[39], q[40]], q[41] = bb.add(Toffoli(), ctrl=[q[39], q[40]], target=q[41])
        q[40] = bb.add(XGate(), q=q[40])
        q[18], q[40] = bb.add(CNOT(), ctrl=q[18], target=q[40])
        q[39] = bb.add(XGate(), q=q[39])
        q[10], q[39] = bb.add(CNOT(), ctrl=q[10], target=q[39])
        [q[36], q[37]], q[38] = bb.add(Toffoli(), ctrl=[q[36], q[37]], target=q[38])
        q[37] = bb.add(XGate(), q=q[37])
        q[17], q[37] = bb.add(CNOT(), ctrl=q[17], target=q[37])
        q[36] = bb.add(XGate(), q=q[36])
        q[9], q[36] = bb.add(CNOT(), ctrl=q[9], target=q[36])
        [q[33], q[34]], q[35] = bb.add(Toffoli(), ctrl=[q[33], q[34]], target=q[35])
        q[34] = bb.add(XGate(), q=q[34])
        q[16], q[34] = bb.add(CNOT(), ctrl=q[16], target=q[34])
        q[33] = bb.add(XGate(), q=q[33])
        q[8], q[33] = bb.add(CNOT(), ctrl=q[8], target=q[33])

        for aq in q[33:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:32]), "out": q[32]}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(TestNuLessThanMuFusedNp4Bloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
