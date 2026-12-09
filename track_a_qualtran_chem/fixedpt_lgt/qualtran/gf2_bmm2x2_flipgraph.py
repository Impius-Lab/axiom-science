"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class Gf2Bmm2x2FlipgraphBloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `gf2_bmm2x2_flipgraph`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 16), Register("out", 8)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = list(bb.split(out))
        anc_qubits = [bb.allocate(n=1) for _ in range(16)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        q[0], q[24] = bb.add(CNOT(), ctrl=q[0], target=q[24])
        q[2], q[24] = bb.add(CNOT(), ctrl=q[2], target=q[24])
        [q[8], q[24]], q[25] = bb.add(Toffoli(), ctrl=[q[8], q[24]], target=q[25])
        q[0], q[26] = bb.add(CNOT(), ctrl=q[0], target=q[26])
        q[3], q[26] = bb.add(CNOT(), ctrl=q[3], target=q[26])
        q[8], q[27] = bb.add(CNOT(), ctrl=q[8], target=q[27])
        q[9], q[27] = bb.add(CNOT(), ctrl=q[9], target=q[27])
        q[11], q[28] = bb.add(CNOT(), ctrl=q[11], target=q[28])
        q[27], q[28] = bb.add(CNOT(), ctrl=q[27], target=q[28])
        [q[26], q[28]], q[29] = bb.add(Toffoli(), ctrl=[q[26], q[28]], target=q[29])
        q[1], q[30] = bb.add(CNOT(), ctrl=q[1], target=q[30])
        q[3], q[30] = bb.add(CNOT(), ctrl=q[3], target=q[30])
        q[0], q[31] = bb.add(CNOT(), ctrl=q[0], target=q[31])
        q[1], q[31] = bb.add(CNOT(), ctrl=q[1], target=q[31])
        q[9], q[32] = bb.add(CNOT(), ctrl=q[9], target=q[32])
        q[11], q[32] = bb.add(CNOT(), ctrl=q[11], target=q[32])
        [q[0], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[0], q[32]], target=q[33])
        q[2], q[34] = bb.add(CNOT(), ctrl=q[2], target=q[34])
        q[3], q[34] = bb.add(CNOT(), ctrl=q[3], target=q[34])
        q[10], q[35] = bb.add(CNOT(), ctrl=q[10], target=q[35])
        q[27], q[35] = bb.add(CNOT(), ctrl=q[27], target=q[35])
        q[11], q[36] = bb.add(CNOT(), ctrl=q[11], target=q[36])
        q[35], q[36] = bb.add(CNOT(), ctrl=q[35], target=q[36])
        [q[3], q[36]], q[37] = bb.add(Toffoli(), ctrl=[q[3], q[36]], target=q[37])
        q[25], q[38] = bb.add(CNOT(), ctrl=q[25], target=q[38])
        q[29], q[38] = bb.add(CNOT(), ctrl=q[29], target=q[38])
        q[33], q[39] = bb.add(CNOT(), ctrl=q[33], target=q[39])
        q[38], q[39] = bb.add(CNOT(), ctrl=q[38], target=q[39])

        # Phase 2: Reversible XOR-accumulate into output register
        q[37], q[16] = bb.add(CNOT(), ctrl=q[37], target=q[16])
        q[33], q[16] = bb.add(CNOT(), ctrl=q[33], target=q[16])
        q[29], q[16] = bb.add(CNOT(), ctrl=q[29], target=q[16])
        [q[10], q[30]], q[16] = bb.add(Toffoli(), ctrl=[q[10], q[30]], target=q[16])
        [q[11], q[31]], q[17] = bb.add(Toffoli(), ctrl=[q[11], q[31]], target=q[17])
        q[33], q[17] = bb.add(CNOT(), ctrl=q[33], target=q[17])
        q[37], q[18] = bb.add(CNOT(), ctrl=q[37], target=q[18])
        q[39], q[18] = bb.add(CNOT(), ctrl=q[39], target=q[18])
        [q[27], q[34]], q[19] = bb.add(Toffoli(), ctrl=[q[27], q[34]], target=q[19])
        q[39], q[19] = bb.add(CNOT(), ctrl=q[39], target=q[19])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        q[38], q[39] = bb.add(CNOT(), ctrl=q[38], target=q[39])
        q[33], q[39] = bb.add(CNOT(), ctrl=q[33], target=q[39])
        q[29], q[38] = bb.add(CNOT(), ctrl=q[29], target=q[38])
        q[25], q[38] = bb.add(CNOT(), ctrl=q[25], target=q[38])
        [q[3], q[36]], q[37] = bb.add(Toffoli(), ctrl=[q[3], q[36]], target=q[37])
        q[35], q[36] = bb.add(CNOT(), ctrl=q[35], target=q[36])
        q[11], q[36] = bb.add(CNOT(), ctrl=q[11], target=q[36])
        q[27], q[35] = bb.add(CNOT(), ctrl=q[27], target=q[35])
        q[10], q[35] = bb.add(CNOT(), ctrl=q[10], target=q[35])
        q[3], q[34] = bb.add(CNOT(), ctrl=q[3], target=q[34])
        q[2], q[34] = bb.add(CNOT(), ctrl=q[2], target=q[34])
        [q[0], q[32]], q[33] = bb.add(Toffoli(), ctrl=[q[0], q[32]], target=q[33])
        q[11], q[32] = bb.add(CNOT(), ctrl=q[11], target=q[32])
        q[9], q[32] = bb.add(CNOT(), ctrl=q[9], target=q[32])
        q[1], q[31] = bb.add(CNOT(), ctrl=q[1], target=q[31])
        q[0], q[31] = bb.add(CNOT(), ctrl=q[0], target=q[31])
        q[3], q[30] = bb.add(CNOT(), ctrl=q[3], target=q[30])
        q[1], q[30] = bb.add(CNOT(), ctrl=q[1], target=q[30])
        [q[26], q[28]], q[29] = bb.add(Toffoli(), ctrl=[q[26], q[28]], target=q[29])
        q[27], q[28] = bb.add(CNOT(), ctrl=q[27], target=q[28])
        q[11], q[28] = bb.add(CNOT(), ctrl=q[11], target=q[28])
        q[9], q[27] = bb.add(CNOT(), ctrl=q[9], target=q[27])
        q[8], q[27] = bb.add(CNOT(), ctrl=q[8], target=q[27])
        q[3], q[26] = bb.add(CNOT(), ctrl=q[3], target=q[26])
        q[0], q[26] = bb.add(CNOT(), ctrl=q[0], target=q[26])
        [q[8], q[24]], q[25] = bb.add(Toffoli(), ctrl=[q[8], q[24]], target=q[25])
        q[2], q[24] = bb.add(CNOT(), ctrl=q[2], target=q[24])
        q[0], q[24] = bb.add(CNOT(), ctrl=q[0], target=q[24])

        for aq in q[24:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:16]), "out": bb.join(q[16:24])}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(Gf2Bmm2x2FlipgraphBloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
