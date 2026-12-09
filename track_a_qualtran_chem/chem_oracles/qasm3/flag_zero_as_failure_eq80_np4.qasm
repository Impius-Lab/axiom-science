OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: flag_zero_as_failure_eq80_np4
// Register layout (LSB-first): inputs=q[0..24] (widths [8, 8, 8]), outputs=q[24..25], ancillas=q[25..53]
// Metrics: toffoli=27 (depth=9), cnot=30 (depth=4), x=31, total_t_count=108, ancilla_garbage_zero=true
qubit[53] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
cx q[0], q[25];
x q[25];
cx q[1], q[26];
x q[26];
ccx q[25], q[26], q[27];
cx q[2], q[28];
x q[28];
cx q[3], q[29];
x q[29];
ccx q[28], q[29], q[30];
ccx q[27], q[30], q[31];
ccx q[4], q[31], q[32];
cx q[32], q[33];
x q[33];
cx q[8], q[34];
x q[34];
cx q[9], q[35];
x q[35];
ccx q[34], q[35], q[36];
cx q[10], q[37];
x q[37];
cx q[11], q[38];
x q[38];
ccx q[37], q[38], q[39];
ccx q[36], q[39], q[40];
ccx q[12], q[40], q[41];
cx q[41], q[42];
x q[42];
ccx q[33], q[42], q[43];
cx q[16], q[44];
x q[44];
cx q[17], q[45];
x q[45];
ccx q[44], q[45], q[46];
cx q[18], q[47];
x q[47];
cx q[19], q[48];
x q[48];
ccx q[47], q[48], q[49];
ccx q[46], q[49], q[50];
ccx q[20], q[50], q[51];
cx q[51], q[52];
x q[52];

// Phase 2: Reversible XOR-accumulate into output register
ccx q[43], q[52], q[24];
x q[24];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
x q[52];
cx q[51], q[52];
ccx q[20], q[50], q[51];
ccx q[46], q[49], q[50];
ccx q[47], q[48], q[49];
x q[48];
cx q[19], q[48];
x q[47];
cx q[18], q[47];
ccx q[44], q[45], q[46];
x q[45];
cx q[17], q[45];
x q[44];
cx q[16], q[44];
ccx q[33], q[42], q[43];
x q[42];
cx q[41], q[42];
ccx q[12], q[40], q[41];
ccx q[36], q[39], q[40];
ccx q[37], q[38], q[39];
x q[38];
cx q[11], q[38];
x q[37];
cx q[10], q[37];
ccx q[34], q[35], q[36];
x q[35];
cx q[9], q[35];
x q[34];
cx q[8], q[34];
x q[33];
cx q[32], q[33];
ccx q[4], q[31], q[32];
ccx q[27], q[30], q[31];
ccx q[28], q[29], q[30];
x q[29];
cx q[3], q[29];
x q[28];
cx q[2], q[28];
ccx q[25], q[26], q[27];
x q[26];
cx q[1], q[26];
x q[25];
cx q[0], q[25];
