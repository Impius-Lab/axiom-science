"""AXIOM v10.0 Verified Reversible Quantum Bloq (Google Qualtran)."""

from attrs import frozen
from qualtran import Bloq, BloqBuilder, Register, Signature, Soquet, SoquetT
from qualtran.bloqs.basic_gates import CNOT, Toffoli, XGate
from qualtran.resource_counting import GateCounts, QECGatesCost, get_cost_value


@frozen
class Z3LgtPlaquetteModBloq(Bloq):
    """Bennett-uncomputed zero-ancilla-garbage oracle for AXIOM `z3_lgt_plaquette_mod`."""

    @property
    def signature(self) -> Signature:
        return Signature([Register("inp", 8), Register("out", 8)])

    def build_composite_bloq(
        self, bb: BloqBuilder, inp: Soquet, out: Soquet
    ) -> dict[str, SoquetT]:
        in_qubits = list(bb.split(inp))
        out_qubits = list(bb.split(out))
        anc_qubits = [bb.allocate(n=1) for _ in range(25)]
        q = in_qubits + out_qubits + anc_qubits

        # Phase 1: Forward Bennett compute (inputs -> clean |0> ancillas)
        [q[0], q[2]], q[16] = bb.add(Toffoli(), ctrl=[q[0], q[2]], target=q[16])
        [q[1], q[3]], q[17] = bb.add(Toffoli(), ctrl=[q[1], q[3]], target=q[17])
        q[0], q[18] = bb.add(CNOT(), ctrl=q[0], target=q[18])
        q[1], q[18] = bb.add(CNOT(), ctrl=q[1], target=q[18])
        q[2], q[19] = bb.add(CNOT(), ctrl=q[2], target=q[19])
        q[3], q[19] = bb.add(CNOT(), ctrl=q[3], target=q[19])
        [q[18], q[19]], q[20] = bb.add(Toffoli(), ctrl=[q[18], q[19]], target=q[20])
        q[0], q[21] = bb.add(CNOT(), ctrl=q[0], target=q[21])
        q[2], q[21] = bb.add(CNOT(), ctrl=q[2], target=q[21])
        q[20], q[22] = bb.add(CNOT(), ctrl=q[20], target=q[22])
        q[21], q[22] = bb.add(CNOT(), ctrl=q[21], target=q[22])
        q[16], q[23] = bb.add(CNOT(), ctrl=q[16], target=q[23])
        q[22], q[23] = bb.add(CNOT(), ctrl=q[22], target=q[23])
        q[1], q[24] = bb.add(CNOT(), ctrl=q[1], target=q[24])
        q[3], q[24] = bb.add(CNOT(), ctrl=q[3], target=q[24])
        q[20], q[25] = bb.add(CNOT(), ctrl=q[20], target=q[25])
        q[24], q[25] = bb.add(CNOT(), ctrl=q[24], target=q[25])
        q[17], q[26] = bb.add(CNOT(), ctrl=q[17], target=q[26])
        q[25], q[26] = bb.add(CNOT(), ctrl=q[25], target=q[26])
        [q[4], q[6]], q[27] = bb.add(Toffoli(), ctrl=[q[4], q[6]], target=q[27])
        [q[5], q[7]], q[28] = bb.add(Toffoli(), ctrl=[q[5], q[7]], target=q[28])
        q[4], q[29] = bb.add(CNOT(), ctrl=q[4], target=q[29])
        q[5], q[29] = bb.add(CNOT(), ctrl=q[5], target=q[29])
        q[6], q[30] = bb.add(CNOT(), ctrl=q[6], target=q[30])
        q[7], q[30] = bb.add(CNOT(), ctrl=q[7], target=q[30])
        [q[29], q[30]], q[31] = bb.add(Toffoli(), ctrl=[q[29], q[30]], target=q[31])
        q[4], q[32] = bb.add(CNOT(), ctrl=q[4], target=q[32])
        q[6], q[32] = bb.add(CNOT(), ctrl=q[6], target=q[32])
        q[31], q[33] = bb.add(CNOT(), ctrl=q[31], target=q[33])
        q[32], q[33] = bb.add(CNOT(), ctrl=q[32], target=q[33])
        q[27], q[34] = bb.add(CNOT(), ctrl=q[27], target=q[34])
        q[33], q[34] = bb.add(CNOT(), ctrl=q[33], target=q[34])
        q[5], q[35] = bb.add(CNOT(), ctrl=q[5], target=q[35])
        q[7], q[35] = bb.add(CNOT(), ctrl=q[7], target=q[35])
        q[31], q[36] = bb.add(CNOT(), ctrl=q[31], target=q[36])
        q[35], q[36] = bb.add(CNOT(), ctrl=q[35], target=q[36])
        q[28], q[37] = bb.add(CNOT(), ctrl=q[28], target=q[37])
        q[36], q[37] = bb.add(CNOT(), ctrl=q[36], target=q[37])
        q[23], q[38] = bb.add(CNOT(), ctrl=q[23], target=q[38])
        q[26], q[38] = bb.add(CNOT(), ctrl=q[26], target=q[38])
        q[34], q[39] = bb.add(CNOT(), ctrl=q[34], target=q[39])
        q[37], q[39] = bb.add(CNOT(), ctrl=q[37], target=q[39])
        [q[38], q[39]], q[40] = bb.add(Toffoli(), ctrl=[q[38], q[39]], target=q[40])

        # Phase 2: Reversible XOR-accumulate into output register
        [q[23], q[37]], q[8] = bb.add(Toffoli(), ctrl=[q[23], q[37]], target=q[8])
        q[40], q[8] = bb.add(CNOT(), ctrl=q[40], target=q[8])
        q[23], q[8] = bb.add(CNOT(), ctrl=q[23], target=q[8])
        q[37], q[8] = bb.add(CNOT(), ctrl=q[37], target=q[8])
        [q[26], q[34]], q[9] = bb.add(Toffoli(), ctrl=[q[26], q[34]], target=q[9])
        q[40], q[9] = bb.add(CNOT(), ctrl=q[40], target=q[9])
        q[26], q[9] = bb.add(CNOT(), ctrl=q[26], target=q[9])
        q[34], q[9] = bb.add(CNOT(), ctrl=q[34], target=q[9])

        # Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
        [q[38], q[39]], q[40] = bb.add(Toffoli(), ctrl=[q[38], q[39]], target=q[40])
        q[37], q[39] = bb.add(CNOT(), ctrl=q[37], target=q[39])
        q[34], q[39] = bb.add(CNOT(), ctrl=q[34], target=q[39])
        q[26], q[38] = bb.add(CNOT(), ctrl=q[26], target=q[38])
        q[23], q[38] = bb.add(CNOT(), ctrl=q[23], target=q[38])
        q[36], q[37] = bb.add(CNOT(), ctrl=q[36], target=q[37])
        q[28], q[37] = bb.add(CNOT(), ctrl=q[28], target=q[37])
        q[35], q[36] = bb.add(CNOT(), ctrl=q[35], target=q[36])
        q[31], q[36] = bb.add(CNOT(), ctrl=q[31], target=q[36])
        q[7], q[35] = bb.add(CNOT(), ctrl=q[7], target=q[35])
        q[5], q[35] = bb.add(CNOT(), ctrl=q[5], target=q[35])
        q[33], q[34] = bb.add(CNOT(), ctrl=q[33], target=q[34])
        q[27], q[34] = bb.add(CNOT(), ctrl=q[27], target=q[34])
        q[32], q[33] = bb.add(CNOT(), ctrl=q[32], target=q[33])
        q[31], q[33] = bb.add(CNOT(), ctrl=q[31], target=q[33])
        q[6], q[32] = bb.add(CNOT(), ctrl=q[6], target=q[32])
        q[4], q[32] = bb.add(CNOT(), ctrl=q[4], target=q[32])
        [q[29], q[30]], q[31] = bb.add(Toffoli(), ctrl=[q[29], q[30]], target=q[31])
        q[7], q[30] = bb.add(CNOT(), ctrl=q[7], target=q[30])
        q[6], q[30] = bb.add(CNOT(), ctrl=q[6], target=q[30])
        q[5], q[29] = bb.add(CNOT(), ctrl=q[5], target=q[29])
        q[4], q[29] = bb.add(CNOT(), ctrl=q[4], target=q[29])
        [q[5], q[7]], q[28] = bb.add(Toffoli(), ctrl=[q[5], q[7]], target=q[28])
        [q[4], q[6]], q[27] = bb.add(Toffoli(), ctrl=[q[4], q[6]], target=q[27])
        q[25], q[26] = bb.add(CNOT(), ctrl=q[25], target=q[26])
        q[17], q[26] = bb.add(CNOT(), ctrl=q[17], target=q[26])
        q[24], q[25] = bb.add(CNOT(), ctrl=q[24], target=q[25])
        q[20], q[25] = bb.add(CNOT(), ctrl=q[20], target=q[25])
        q[3], q[24] = bb.add(CNOT(), ctrl=q[3], target=q[24])
        q[1], q[24] = bb.add(CNOT(), ctrl=q[1], target=q[24])
        q[22], q[23] = bb.add(CNOT(), ctrl=q[22], target=q[23])
        q[16], q[23] = bb.add(CNOT(), ctrl=q[16], target=q[23])
        q[21], q[22] = bb.add(CNOT(), ctrl=q[21], target=q[22])
        q[20], q[22] = bb.add(CNOT(), ctrl=q[20], target=q[22])
        q[2], q[21] = bb.add(CNOT(), ctrl=q[2], target=q[21])
        q[0], q[21] = bb.add(CNOT(), ctrl=q[0], target=q[21])
        [q[18], q[19]], q[20] = bb.add(Toffoli(), ctrl=[q[18], q[19]], target=q[20])
        q[3], q[19] = bb.add(CNOT(), ctrl=q[3], target=q[19])
        q[2], q[19] = bb.add(CNOT(), ctrl=q[2], target=q[19])
        q[1], q[18] = bb.add(CNOT(), ctrl=q[1], target=q[18])
        q[0], q[18] = bb.add(CNOT(), ctrl=q[0], target=q[18])
        [q[1], q[3]], q[17] = bb.add(Toffoli(), ctrl=[q[1], q[3]], target=q[17])
        [q[0], q[2]], q[16] = bb.add(Toffoli(), ctrl=[q[0], q[2]], target=q[16])

        for aq in q[16:]:
            bb.free(aq)
        return {"inp": bb.join(q[0:8]), "out": bb.join(q[8:16])}


def resource_counts() -> GateCounts:
    """Compute modern Qualtran QEC gate counts via QECGatesCost()."""
    return get_cost_value(Z3LgtPlaquetteModBloq(), QECGatesCost())


if __name__ == "__main__":
    counts = resource_counts()
    print(f"QECGatesCost: {counts}, total_t_count={counts.total_t_count()}")
