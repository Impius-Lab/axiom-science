OPENQASM 3.0;
include "stdgates.inc";

// AXIOM v10.0 Bennett-Uncomputed Reversible Oracle: test_nu_less_than_mu_box_np4
// Register layout (LSB-first): inputs=q[0..32] (widths [8, 8, 8, 8]), outputs=q[32..33], ancillas=q[33..57]
// Metrics: toffoli=20 (depth=8), cnot=32 (depth=4), x=33, total_t_count=80, ancilla_garbage_zero=true
qubit[57] q;

// Phase 1: Forward Bennett compute (inputs -> clean ancillas)
cx q[8], q[33];
x q[33];
cx q[16], q[34];
x q[34];
ccx q[33], q[34], q[35];
cx q[9], q[36];
x q[36];
cx q[17], q[37];
x q[37];
ccx q[36], q[37], q[38];
cx q[10], q[39];
x q[39];
cx q[18], q[40];
x q[40];
ccx q[39], q[40], q[41];
cx q[11], q[42];
x q[42];
cx q[19], q[43];
x q[43];
ccx q[42], q[43], q[44];
cx q[24], q[45];
x q[45];
ccx q[35], q[45], q[46];
cx q[46], q[47];
x q[47];
cx q[25], q[48];
x q[48];
ccx q[38], q[48], q[49];
cx q[49], q[50];
x q[50];
cx q[26], q[51];
x q[51];
ccx q[41], q[51], q[52];
cx q[52], q[53];
x q[53];
cx q[27], q[54];
x q[54];
ccx q[44], q[54], q[55];
cx q[55], q[56];
x q[56];

// Phase 2: Reversible XOR-accumulate into output register
ccx q[3], q[56], q[32];
ccx q[2], q[53], q[32];
ccx q[0], q[47], q[32];
ccx q[1], q[50], q[32];
x q[32];

// Phase 3: Reverse Bennett uncompute (ancillas -> |0>, U^2 = I)
x q[56];
cx q[55], q[56];
ccx q[44], q[54], q[55];
x q[54];
cx q[27], q[54];
x q[53];
cx q[52], q[53];
ccx q[41], q[51], q[52];
x q[51];
cx q[26], q[51];
x q[50];
cx q[49], q[50];
ccx q[38], q[48], q[49];
x q[48];
cx q[25], q[48];
x q[47];
cx q[46], q[47];
ccx q[35], q[45], q[46];
x q[45];
cx q[24], q[45];
ccx q[42], q[43], q[44];
x q[43];
cx q[19], q[43];
x q[42];
cx q[11], q[42];
ccx q[39], q[40], q[41];
x q[40];
cx q[18], q[40];
x q[39];
cx q[10], q[39];
ccx q[36], q[37], q[38];
x q[37];
cx q[17], q[37];
x q[36];
cx q[9], q[36];
ccx q[33], q[34], q[35];
x q[34];
cx q[16], q[34];
x q[33];
cx q[8], q[33];
