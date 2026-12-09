"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class TestNuLessThanMuBoxNp4Bloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `test_nu_less_than_mu_box_np4`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 32), Register("out", 1)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = [out]
        anc_qubits = [bb.allocate(n=1) for _ in range(24)]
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
        q[46], q[47] = bb.add(CNOT(), ctrl=q[46], target=q[47])
        q[47] = bb.add(XGate(), q=q[47])
        q[25], q[48] = bb.add(CNOT(), ctrl=q[25], target=q[48])
        q[48] = bb.add(XGate(), q=q[48])
        [q[38], q[48]], q[49] = bb.add(Toffoli(), ctrl=[q[38], q[48]], target=q[49])
        q[49], q[50] = bb.add(CNOT(), ctrl=q[49], target=q[50])
        q[50] = bb.add(XGate(), q=q[50])
        q[26], q[51] = bb.add(CNOT(), ctrl=q[26], target=q[51])
        q[51] = bb.add(XGate(), q=q[51])
        [q[41], q[51]], q[52] = bb.add(Toffoli(), ctrl=[q[41], q[51]], target=q[52])
        q[52], q[53] = bb.add(CNOT(), ctrl=q[52], target=q[53])
        q[53] = bb.add(XGate(), q=q[53])
        q[27], q[54] = bb.add(CNOT(), ctrl=q[27], target=q[54])
        q[54] = bb.add(XGate(), q=q[54])
        [q[44], q[54]], q[55] = bb.add(Toffoli(), ctrl=[q[44], q[54]], target=q[55])
        q[55], q[56] = bb.add(CNOT(), ctrl=q[55], target=q[56])
        q[56] = bb.add(XGate(), q=q[56])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[3], q[56]], q[32] = bb.add(Toffoli(), ctrl=[q[3], q[56]], target=q[32])
        [q[2], q[53]], q[32] = bb.add(Toffoli(), ctrl=[q[2], q[53]], target=q[32])
        [q[0], q[47]], q[32] = bb.add(Toffoli(), ctrl=[q[0], q[47]], target=q[32])
        [q[1], q[50]], q[32] = bb.add(Toffoli(), ctrl=[q[1], q[50]], target=q[32])
        q[32] = bb.add(XGate(), q=q[32])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        q[56] = bb.add(XGate(), q=q[56])
        q[55], q[56] = bb.add(CNOT(), ctrl=q[55], target=q[56])
        [q[44], q[54]], q[55] = bb.add(Toffoli(), ctrl=[q[44], q[54]], target=q[55])
        q[54] = bb.add(XGate(), q=q[54])
        q[27], q[54] = bb.add(CNOT(), ctrl=q[27], target=q[54])
        q[53] = bb.add(XGate(), q=q[53])
        q[52], q[53] = bb.add(CNOT(), ctrl=q[52], target=q[53])
        [q[41], q[51]], q[52] = bb.add(Toffoli(), ctrl=[q[41], q[51]], target=q[52])
        q[51] = bb.add(XGate(), q=q[51])
        q[26], q[51] = bb.add(CNOT(), ctrl=q[26], target=q[51])
        q[50] = bb.add(XGate(), q=q[50])
        q[49], q[50] = bb.add(CNOT(), ctrl=q[49], target=q[50])
        [q[38], q[48]], q[49] = bb.add(Toffoli(), ctrl=[q[38], q[48]], target=q[49])
        q[48] = bb.add(XGate(), q=q[48])
        q[25], q[48] = bb.add(CNOT(), ctrl=q[25], target=q[48])
        q[47] = bb.add(XGate(), q=q[47])
        q[46], q[47] = bb.add(CNOT(), ctrl=q[46], target=q[47])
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
    return get_cost_value(TestNuLessThanMuBoxNp4Bloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
