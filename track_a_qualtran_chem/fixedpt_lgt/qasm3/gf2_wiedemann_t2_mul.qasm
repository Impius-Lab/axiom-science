OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: gf2_wiedemann_t2_mul
// Register layout (LSB-first): inputs=q[0..16] (widths [8, 8]), outputs=q[16..24], ancillas=q[24..43]
// Metrics: toffoli=15 (depth=5), cnot=61 (depth=11), x=0, total_t_count=60, ancilla_garbage_zero=true
qubit[43] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
ccx q[0], q[8], q[24];
ccx q[1], q[9], q[25];
cx q[0], q[26];
cx q[1], q[26];
cx q[8], q[27];
cx q[9], q[27];
ccx q[26], q[27], q[28];
cx q[24], q[29];
cx q[25], q[29];
cx q[24], q[30];
cx q[28], q[30];
ccx q[2], q[10], q[31];
cx q[2], q[32];
cx q[3], q[32];
cx q[10], q[33];
cx q[11], q[33];
ccx q[32], q[33], q[34];
cx q[31], q[35];
cx q[34], q[35];
cx q[0], q[36];
cx q[2], q[36];
cx q[1], q[37];
cx q[3], q[37];
cx q[8], q[38];
cx q[10], q[38];
cx q[9], q[39];
cx q[11], q[39];
ccx q[36], q[38], q[40];
cx q[36], q[41];
cx q[37], q[41];
cx q[38], q[42];
cx q[39], q[42];

// Phase 2: Reversible XOR-accumulate into output register
cx q[29], q[16];
cx q[35], q[16];
cx q[30], q[17];
cx q[31], q[17];
ccx q[3], q[11], q[17];
cx q[35], q[17];
cx q[29], q[18];
cx q[40], q[18];
ccx q[37], q[39], q[18];
cx q[30], q[19];
cx q[40], q[19];
ccx q[41], q[42], q[19];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
cx q[39], q[42];
cx q[38], q[42];
cx q[37], q[41];
cx q[36], q[41];
ccx q[36], q[38], q[40];
cx q[11], q[39];
cx q[9], q[39];
cx q[10], q[38];
cx q[8], q[38];
cx q[3], q[37];
cx q[1], q[37];
cx q[2], q[36];
cx q[0], q[36];
cx q[34], q[35];
cx q[31], q[35];
ccx q[32], q[33], q[34];
cx q[11], q[33];
cx q[10], q[33];
cx q[3], q[32];
cx q[2], q[32];
ccx q[2], q[10], q[31];
cx q[28], q[30];
cx q[24], q[30];
cx q[25], q[29];
cx q[24], q[29];
ccx q[26], q[27], q[28];
cx q[9], q[27];
cx q[8], q[27];
cx q[1], q[26];
cx q[0], q[26];
ccx q[1], q[9], q[25];
ccx q[0], q[8], q[24];
