OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: z3_lgt_plaquette_mod
// Register layout (LSB-first): inputs=q[0..8] (widths [8]), outputs=q[8..16], ancillas=q[16..41]
// Metrics: toffoli=16 (depth=6), cnot=78 (depth=17), x=0, total_t_count=64, ancilla_garbage_zero=true
qubit[41] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
ccx q[0], q[2], q[16];
ccx q[1], q[3], q[17];
cx q[0], q[18];
cx q[1], q[18];
cx q[2], q[19];
cx q[3], q[19];
ccx q[18], q[19], q[20];
cx q[0], q[21];
cx q[2], q[21];
cx q[20], q[22];
cx q[21], q[22];
cx q[16], q[23];
cx q[22], q[23];
cx q[1], q[24];
cx q[3], q[24];
cx q[20], q[25];
cx q[24], q[25];
cx q[17], q[26];
cx q[25], q[26];
ccx q[4], q[6], q[27];
ccx q[5], q[7], q[28];
cx q[4], q[29];
cx q[5], q[29];
cx q[6], q[30];
cx q[7], q[30];
ccx q[29], q[30], q[31];
cx q[4], q[32];
cx q[6], q[32];
cx q[31], q[33];
cx q[32], q[33];
cx q[27], q[34];
cx q[33], q[34];
cx q[5], q[35];
cx q[7], q[35];
cx q[31], q[36];
cx q[35], q[36];
cx q[28], q[37];
cx q[36], q[37];
cx q[23], q[38];
cx q[26], q[38];
cx q[34], q[39];
cx q[37], q[39];
ccx q[38], q[39], q[40];

// Phase 2: Reversible XOR-accumulate into output register
ccx q[23], q[37], q[8];
cx q[40], q[8];
cx q[23], q[8];
cx q[37], q[8];
ccx q[26], q[34], q[9];
cx q[40], q[9];
cx q[26], q[9];
cx q[34], q[9];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
ccx q[38], q[39], q[40];
cx q[37], q[39];
cx q[34], q[39];
cx q[26], q[38];
cx q[23], q[38];
cx q[36], q[37];
cx q[28], q[37];
cx q[35], q[36];
cx q[31], q[36];
cx q[7], q[35];
cx q[5], q[35];
cx q[33], q[34];
cx q[27], q[34];
cx q[32], q[33];
cx q[31], q[33];
cx q[6], q[32];
cx q[4], q[32];
ccx q[29], q[30], q[31];
cx q[7], q[30];
cx q[6], q[30];
cx q[5], q[29];
cx q[4], q[29];
ccx q[5], q[7], q[28];
ccx q[4], q[6], q[27];
cx q[25], q[26];
cx q[17], q[26];
cx q[24], q[25];
cx q[20], q[25];
cx q[3], q[24];
cx q[1], q[24];
cx q[22], q[23];
cx q[16], q[23];
cx q[21], q[22];
cx q[20], q[22];
cx q[2], q[21];
cx q[0], q[21];
ccx q[18], q[19], q[20];
cx q[3], q[19];
cx q[2], q[19];
cx q[1], q[18];
cx q[0], q[18];
ccx q[1], q[3], q[17];
ccx q[0], q[2], q[16];
