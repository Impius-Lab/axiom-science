OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: z3_lgt_gauss_law
// Register layout (LSB-first): inputs=q[0..8] (widths [8]), outputs=q[8..9], ancillas=q[9..35]
// Metrics: toffoli=13 (depth=5), cnot=76 (depth=18), x=4, total_t_count=52, ancilla_garbage_zero=true
qubit[35] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
ccx q[0], q[2], q[9];
ccx q[1], q[3], q[10];
cx q[0], q[11];
cx q[1], q[11];
cx q[2], q[12];
cx q[3], q[12];
ccx q[11], q[12], q[13];
cx q[0], q[14];
cx q[2], q[14];
cx q[13], q[15];
cx q[14], q[15];
cx q[9], q[16];
cx q[15], q[16];
cx q[1], q[17];
cx q[3], q[17];
cx q[13], q[18];
cx q[17], q[18];
cx q[10], q[19];
cx q[18], q[19];
ccx q[4], q[6], q[20];
ccx q[5], q[7], q[21];
cx q[4], q[22];
cx q[5], q[22];
cx q[6], q[23];
cx q[7], q[23];
ccx q[22], q[23], q[24];
cx q[4], q[25];
cx q[6], q[25];
cx q[24], q[26];
cx q[25], q[26];
cx q[20], q[27];
cx q[26], q[27];
cx q[5], q[28];
cx q[7], q[28];
cx q[24], q[29];
cx q[28], q[29];
cx q[21], q[30];
cx q[29], q[30];
cx q[16], q[31];
cx q[27], q[31];
cx q[19], q[32];
cx q[30], q[32];
cx q[31], q[33];
x q[33];
cx q[32], q[34];
x q[34];

// Phase 2: Reversible XOR-accumulate into output register
ccx q[33], q[34], q[8];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
x q[34];
cx q[32], q[34];
x q[33];
cx q[31], q[33];
cx q[30], q[32];
cx q[19], q[32];
cx q[27], q[31];
cx q[16], q[31];
cx q[29], q[30];
cx q[21], q[30];
cx q[28], q[29];
cx q[24], q[29];
cx q[7], q[28];
cx q[5], q[28];
cx q[26], q[27];
cx q[20], q[27];
cx q[25], q[26];
cx q[24], q[26];
cx q[6], q[25];
cx q[4], q[25];
ccx q[22], q[23], q[24];
cx q[7], q[23];
cx q[6], q[23];
cx q[5], q[22];
cx q[4], q[22];
ccx q[5], q[7], q[21];
ccx q[4], q[6], q[20];
cx q[18], q[19];
cx q[10], q[19];
cx q[17], q[18];
cx q[13], q[18];
cx q[3], q[17];
cx q[1], q[17];
cx q[15], q[16];
cx q[9], q[16];
cx q[14], q[15];
cx q[13], q[15];
cx q[2], q[14];
cx q[0], q[14];
ccx q[11], q[12], q[13];
cx q[3], q[12];
cx q[2], q[12];
cx q[1], q[11];
cx q[0], q[11];
ccx q[1], q[3], q[10];
ccx q[0], q[2], q[9];
