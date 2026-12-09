OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: gf2_bmm2x2_flipgraph
// Register layout (LSB-first): inputs=q[0..16] (widths [8, 8]), outputs=q[16..24], ancillas=q[24..40]
// Metrics: toffoli=11 (depth=4), cnot=55 (depth=20), x=0, total_t_count=44, ancilla_garbage_zero=true
qubit[40] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
cx q[0], q[24];
cx q[2], q[24];
ccx q[8], q[24], q[25];
cx q[0], q[26];
cx q[3], q[26];
cx q[8], q[27];
cx q[9], q[27];
cx q[11], q[28];
cx q[27], q[28];
ccx q[26], q[28], q[29];
cx q[1], q[30];
cx q[3], q[30];
cx q[0], q[31];
cx q[1], q[31];
cx q[9], q[32];
cx q[11], q[32];
ccx q[0], q[32], q[33];
cx q[2], q[34];
cx q[3], q[34];
cx q[10], q[35];
cx q[27], q[35];
cx q[11], q[36];
cx q[35], q[36];
ccx q[3], q[36], q[37];
cx q[25], q[38];
cx q[29], q[38];
cx q[33], q[39];
cx q[38], q[39];

// Phase 2: Reversible XOR-accumulate into output register
cx q[37], q[16];
cx q[33], q[16];
cx q[29], q[16];
ccx q[10], q[30], q[16];
ccx q[11], q[31], q[17];
cx q[33], q[17];
cx q[37], q[18];
cx q[39], q[18];
ccx q[27], q[34], q[19];
cx q[39], q[19];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
cx q[38], q[39];
cx q[33], q[39];
cx q[29], q[38];
cx q[25], q[38];
ccx q[3], q[36], q[37];
cx q[35], q[36];
cx q[11], q[36];
cx q[27], q[35];
cx q[10], q[35];
cx q[3], q[34];
cx q[2], q[34];
ccx q[0], q[32], q[33];
cx q[11], q[32];
cx q[9], q[32];
cx q[1], q[31];
cx q[0], q[31];
cx q[3], q[30];
cx q[1], q[30];
ccx q[26], q[28], q[29];
cx q[27], q[28];
cx q[11], q[28];
cx q[9], q[27];
cx q[8], q[27];
cx q[3], q[26];
cx q[0], q[26];
ccx q[8], q[24], q[25];
cx q[2], q[24];
cx q[0], q[24];
