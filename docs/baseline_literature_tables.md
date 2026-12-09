# Primary Literature Baseline Tables (Oct–Dec 2026)

All numbers, equations, tables, and quotations below were extracted directly from primary arXiv LaTeX sources (`https://arxiv.org/e-print/<id>`) and cross-checked against arXiv Atom API metadata (`https://export.arxiv.org/api/query`) and compiled PDFs on `2026-12-07`. No secondary summaries or extrapolated numbers are used; any data present only as plotted figures without numeric tables in the primary source is explicitly flagged under **Remaining Gaps**.

---

## 1. Google Quantum AI `kickmix` — `arXiv:2610.23832v2`

- **Title:** *Leveraging verifiable structure in quantum circuits to find more efficient compilations with agentic AI*
- **Authors:** Tanuj Khattar, Nicholas C. Rubin, Craig Gidney, Michael Broughton, Guang Hao Low, Ryan Babbush (Google Quantum AI)
- **arXiv ID & Dates:** `arXiv:2610.23832v2` (submitted `2026-10-16`, updated `2026-10-21`)
- **Primary Source Inspected:** `main.tex` (1,236 lines)

### 1.1 Verbatim Fuzz-Testing & Formal-Verification Methodology Quotes

- **Random fuzzing for large domains (Sec. 2.3, `sec:fiat_shamir`, lines 259–261):**
  > "When the input domain is small, we can test every basis state exhaustively to certify exact correctness on all inputs. When the input domain is too large to enumerate, fuzz testing on a random sample of inputs instead certifies approximate correctness by bounding the probability $\varepsilon$ that the circuit fails on a random input."
- **Clopper–Pearson confidence bound & shot counts (Sec. 2.3, `sec:fiat_shamir`, lines 320–322):**
  > "Setting the right-hand side of Eq. (4) equal to a target false-pass probability $\delta = 2^{-128}$ defines the one-sided Clopper-Pearson upper confidence bound $\varepsilon^+$ on the true failure rate $\varepsilon$ at confidence level $1 - 2^{-128}$. In particular, when a circuit passes all $N$ shots ($k=0$), only the $j=0$ term survives, giving $(1 - \varepsilon^+)^N = \delta$ and $\varepsilon^+ \approx \ln(1/\delta)/N \approx 88.7/N$. For example, if a circuit passes $N = 10{,}240$ shots with zero failures, the chance that it fails on more than $\varepsilon^+ = 1\%$ of inputs is at most $0.99^{10240} < 2^{-128}$, and passing $N = 102{,}400$ shots certifies $\varepsilon^+ < 0.1\%$ at the same $1 - 2^{-128}$ confidence level."
- **Exact scope limitation & formal-proof outlook (Sec. 4, `sec:outlook`, lines 832–836):**
  > "Machine-checkable proofs of circuit correctness: Classical simulation applies only to kickmix circuits, and a flat `.kmb` gate stream only tests a single problem size. Many quantum subroutines, such as state preparation, quantum signal processing, and fermionic rotations, create superpositions internally and cannot be checked by a kickmix simulator. ... Because a proof assistant checks algebraic identities rather than simulating basis states, it can certify arbitrary quantum unitaries regardless of Hilbert space dimension."
- **Antisymmetry assumption excluding $x = 0$ in Benchmark I (Sec. 3.1.2, line 424):**
  > "The range starts at $1$ because we assume an antisymmetrized state as input and thus two electrons cannot occupy the same spatial position on the lattice."

### 1.2 Benchmark I ($1/\sqrt{x}$ Coulomb Potential) Exact Precision, Bitwidth & Gate-Count Specs

| Parameter / Stage | Fusion Baseline ($n_p = 6$) | Competition Benchmark ($n_p = 10$, $\eta = 218$ electrons) | Source Reference |
|---|---|---|---|
| Input $x = w = \Delta x^2 + \Delta y^2 + \Delta z^2$ width | $2n_p + 2 = 14$ bits | $2n_p + 2 = 22$ bits | Sec. 3.1.2, lines 421–423 |
| Input domain $[1, \max x]$ (note: $x=0$ excluded) | $[1, 11{,}532]$ | $[1, 3(2^{10}-2)^2] = [1, 3{,}133{,}452]$ | Sec. 3.1.2, lines 423–424 |
| Upstream `SumOfSquares` cost (outside benchmark) | $3n_p^2 - n_p - 1 = 101$ Toffolis | $3n_p^2 - n_p - 1 = 289$ Toffolis | Sec. 3.1.2, line 421 (citing Su et al. 2021 Lemma 8) |
| Target accuracy contract | $24$-bit relative error ($\text{tol}(x) = 2^{-24}\beta/\sqrt{x}$ turns, $\beta=1$) | $24$-bit relative error ($\text{tol}(x) = 2^{-24}\beta/\sqrt{x}$ turns, $\beta=1$) | Sec. 3.1.1 (line 407) & 3.1.3 (lines 528–532) |
| Reference worst-case relative error | — | $2.84 \times 10^{-8} = 2^{-25.07}$ (attained at $x = 2{,}588{,}411$) | Sec. 3.1.2, line 525 |
| Verification contract | — | Exhaustive over all $x \in [1, 3{,}133{,}452]$ with `shots_per_x = 64` ($200{,}540{,}928$ total shots, $k=0$ failures); phase checked in `uint64` ($2^{-64}$ turns) | Sec. 3.1.3, lines 530–532 |
| Internal fixed-point precisions | $\Delta x$: $12$ frac bits; QROM coeffs/$y_0$: $17$ frac bits; $y_0^2$: $28$ frac bits; $z$: $30$q ($2$ int + $28$ frac); $p$: $30$q ($1$ int + $29$ frac); $y_1$: $30+n_p = 36$q; shared scratch: $30$q | $\Delta x$: $14$ of $20$ frac bits; QROM coeffs/$y_0$: $17$ frac bits; $y_0^2$: $28$ frac bits; $z$: $30$q ($2$ int + $28$ frac); $p$: $30$q ($1$ int + $29$ frac); $y_1$: $30+n_p = 40$q; shared scratch: $30$q | App. B.3, lines 1222–1223 |
| Stage 1: Normalization forward (`CSWAP` + flag `AND`) | $42 + 6 = 48$ Toffolis ($n_p(n_p+2)$); reverse $42$ `CSWAP`s | $110 + 10 = 120$ Toffolis ($n_p(n_p+2)$); reverse $110$ `CSWAP`s | App. B.2, lines 1127–1129 |
| Stage 2a: 4-entry QROM + $\Delta x_{11}$ bit | $2 + 1 = 3$ Toffolis | $2 + 1 = 3$ Toffolis | App. B.3, lines 1144, 1214 |
| Stage 2b: In-place cubic Horner evaluation ($y_0$) | $954$ Toffolis (forward) | $1{,}071$ Toffolis (forward) | App. B.3, line 1226 |
| Stage 3a: Squaring $T(y_0^2)$ ($28$b) | $442$ Toffolis (forward) | $442$ Toffolis (forward) | App. B.3, line 1229 |
| Stage 3b: Mantissa mult $z = T(x_{\text{norm}} y_0^2)$ + $(3-z)$ | $719 + 28 = 747$ Toffolis (forward) | $1{,}043 + 28 = 1{,}071$ Toffolis (forward) | App. B.3, line 1231 |
| Stage 3c: Final NR mult $p = T(y_0 z)$ + shift $y_1 = p \ll s$ | $867 + 180 = 1{,}047$ Toffolis (forward) | $867 + 300 = 1{,}167$ Toffolis (forward) | App. B.3, line 1232 |
| **Total Reference Circuit ($n_p=10$, compute + MBU uncompute)** | — | **$Q = 260$ qubits, $7{,}735$ Toffolis, $1$ $T$ gate, $37$ non-Clifford `Z_POW` rotations $\implies C = 7{,}988$ Toffoli-equiv, score $Q \times C = 2.08 \times 10^6$** | Sec. 3.1.2, line 525 |

### 1.3 Benchmarks II & III Summary (`arXiv:2610.23832v2`)

| Benchmark | Problem Parameters | Verification Mode | Reference Logical Resources | Source Reference |
|---|---|---|---|---|
| **Benchmark II (DQI OPI Decoder)** | Dual RS code $[4095, 4025, 71]$ over $\mathbb{F}_{2^{12}}$, $\ell = 35$, $840$-qubit syndrome, $49{,}140$-bit record $c$ | Random Fiat–Shamir fuzzing: $N = 102{,}400$ shots ($\delta = 2^{-128}$, $k=0 \implies \varepsilon^+ \approx 8.7\times 10^{-4}$, floor $R(\varepsilon^+) \approx 1.19$) | $Q = 1{,}893$ qubits, $5{,}725{,}461$ Toffolis ($63$-Toffoli $\mathbb{F}_{2^{12}}$ Karatsuba mult; $315$-Toffoli Itoh–Tsujii inversion; vs. $5.2\times 10^6$ with $51$-Toffoli mult in Khattar et al. 2025) | Sec. 3.2.2–3.2.3, lines 639–680, 712, 732 |
| **Benchmark III (FeMoCo DFTHC QROM + Majorana Rotations)** | Frobenius residual $\le 20\text{ mHa}$, floors $\Lambda > 49.0\text{ Ha}$, $E_{\text{gap}} > 3.914898\text{ Ha}$, $\le 128$ qubits per $\textsc{Angles}_k$ oracle | Exhaustive over `selection` address space ($N+RB$), $64$ shots/address forward & reverse, no `Z_POW` allowed | Score $\mathcal{S} = \lambda_{\text{eff}} \times T_{\text{tot}} \times Q_{\text{tot}}$; `Outer`/`Inner`/Givens ($2b_t-1$ Toffolis/adder) priced analytically | Sec. 3.3.2–3.3.4, lines 758–808, 907 |
| **`kickmix` Simulator Throughput** | C++20 SIMD bit-packed ($64$–$512$ trajectories), single CPU core | Classical trajectory + phase tracking | Build: $2\times 10^7$ instr/s; Sim: $6.0\times 10^{10}$ instr/s ($86\text{M}$-gate DQI built in $< 5\text{ s}$; $102{,}400$ shots checked in $150\text{ s}$) | Sec. 2, line 195 |

---

## 2. First-Quantized Sum-of-Squares Chemistry — `arXiv:2611.24885v1`

- **Title:** *Quantum Simulation of First-Quantised Chemistry with a Sum-of-Squares Representation*
- **Authors:** Aleksei V. Ivanov, Christoph Sünderhauf, Jon Kunjummen, Nick S. Blunt, Róbert Izsák (Riverlane, Cambridge, UK)
- **arXiv ID & Dates:** `arXiv:2611.24885v1` (submitted `2026-11-18`)
- **Primary Source Inspected:** `main.tex` (1,856 lines)

### 2.1 First-Quantized vs. Second-Quantized SOSSA QPE Advantage & Toffoli Shares

| Metric / System | Key Quantitative Result (Cold-Storage Architecture, $\sigma_{\text{QPE}} = 1.0\text{ mHa}$, $\max(|\Delta E_{\text{tot}}|, |\Delta E_{\text{corr}}|) < 0.3\text{ mHa}$, $b = 16$) | Source Reference |
|---|---|---|
| **Block-encoding Toffoli share (`[MnO4]-`, Toffoli-optimal `2,195` logical qubits)** | The four multiplexed unitaries $\hat U^{(v)}, \hat V^{(v)}$ and inverses account for **$83\%$** of $C_{\text{B.E.}}$ (reaching their minimal Toffoli count at $\sim 600$ logical qubits). Within $\hat U^{(v)}$: at min qubits, `QROAM` + uncompute is **$99\%$**; at min Toffolis ($\ell=7$ layers, $g=3$ target qubits), `QROAM`+uncomp = **$45\%$**, `SELECT-XOR` = **$40\%$**, `ADD` (phase gradient) = **$13\%$**. | Sec. 5.1, lines 1092–1094 |
| **QPE Toffoli reduction at min SQ qubits (`FQ` vs `SQ`)** | `H4` (def2-SVPD): **$3.4\times$**; `H4` (def2-TZVPP): **$9.8\times$**; `[Fe2S2]2-`: **$15.5\times$**; `[MnO4]-`: **$15.9\times$** (`170` vs `327` min logical qubits; $2.8\times$ at respective mins $\times 5.7\times$ hot-ancilla speedup at `327`q); `[Mn2O2]3+`: **$10.3\times$**; `[Mn2O3]2+`: **$4.8\times$**. | Sec. 5.3.1–5.3.2, lines 1127, 1129 |
| **Logical-qubit crossover where FQ stays cheaper** | `H4` (def2-SVPD): up to `330`q; `H4` (def2-TZVPP): **every** qubit count (`1.1x` cheaper even at Toffoli-optimal end); `[Fe2S2]2-`: `1,081`q; `[MnO4]-`: `1,377`q; `[Mn2O2]3+`: `727`q; `[Mn2O3]2+`: `528`q. | Sec. 5.3.1, line 1127 |
| **Min logical qubit ratio (`FQ` vs `SQ`)** | FQ runs on **$1.4\times$ to $2.0\times$ fewer logical qubits** (e.g., `170` vs `327` for `[MnO4]-`), and at respective minimal qubit counts needs **$1.3\times$ to $3.5\times$ fewer Toffolis**. With cold-storage weighting $\rho = 0.3$: **$2.4\times$ to $8.1\times$** fewer Toffolis (even at $\rho = 0$: $1.3\times$–$3.4\times$). | Sec. 1 (line 98), Sec. 5.3.2 (line 1131) |
| **Effective subnormalization $\lambda_{\text{eff}}$ scaling with $D$** | FQ: $O(D^{0.98})$ (`[Fe2S2]2-`), $O(D^{0.88})$ (`[MnO4]-`) vs. SQ: $O(D^{1.57})$, $O(D^{1.59})$; crossover at $D \approx 45$–$51$; FQ is $1.8\times$–$1.9\times$ smaller at $D = 122$–$128$. | Sec. 5.2, line 1106 |

### 2.2 Verbatim Table I: Six Chemical Systems & SOSSA Factorizations (`tab:factorisations`, lines 1140–1181)

| System | $(N, D)$ | Quant. | $(V, L, M)$ | Unitaries, $N_S$ | $\Lambda$ (Ha) | $E_{\text{gap}}$ (Ha) | $\lambda_{\text{eff}}$ (Ha) | $\Delta E_{\text{tot}}$ (mHa) | $\Delta E_{\text{corr}}$ (mHa) |
|---|---:|---|---|---|---:|---:|---:|---:|---:|
| $\text{H}_4$, def2-SVPD | $(4, 32)$ | FQ | $(4, 32, 32)$ | cyclic, $25$ | $29.79$ | $4.30$ | $15.41$ | $0.278$ | $0.193$ |
| $\text{H}_4$, def2-SVPD | $(4, 32)$ | FQ | $(4, 32, 32)$ | TW + CSD 1-1-2-1, $25$ | $29.84$ | $4.46$ | $15.70$ | $0.017$ | $-0.049$ |
| $\text{H}_4$, def2-SVPD | $(4, 32)$ | SQ | $(4, 32, 32)$ | — | $108.70$ | $2.35$ | $22.49$ | $0.232$ | $0.020$ |
| $\text{H}_4$, def2-TZVPP | $(4, 56)$ | FQ | $(4, 56, 56)$ | cyclic, $29$ | $56.79$ | $9.28$ | $31.11$ | $0.085$ | $-0.263$ |
| $\text{H}_4$, def2-TZVPP | $(4, 56)$ | FQ | $(4, 56, 56)$ | TW + CSD 1-1-2-1-1, $43$ | $65.26$ | $5.63$ | $26.52$ | $-0.013$ | $-0.031$ |
| $\text{H}_4$, def2-TZVPP | $(4, 56)$ | FQ | $(7, 56, 64)$ | TW + CSD 1-1-2-1-1, $29$ | $91.41$ | $3.92$ | $26.50$ | $-0.019$ | $-0.116$ |
| $\text{H}_4$, def2-TZVPP | $(4, 56)$ | SQ | $(7, 37, 37)$ | — | $662.01$ | $2.85$ | $61.36$ | $0.177$ | $0.017$ |
| $[\text{Fe}_2\text{S}_2]^{2-}$ | $(14, 122)$ | FQ | $(15, 91, 128)$ | cyclic, $61$ | $733.00$ | $12.84$ | $136.62$ | $0.207$ | $-0.231$ |
| $[\text{Fe}_2\text{S}_2]^{2-}$ | $(14, 122)$ | FQ | $(15, 91, 128)$ | TW + CSD 1-2-2-1-1, $77$ | $710.46$ | $11.70$ | $128.40$ | $-0.237$ | $-0.021$ |
| $[\text{Fe}_2\text{S}_2]^{2-}$ | $(14, 122)$ | FQ | $(15, 91, 128)$ | TW + CSD 1-2-3-1, $77$ | $684.80$ | $12.01$ | $127.71$ | $0.056$ | $0.027$ |
| $[\text{Fe}_2\text{S}_2]^{2-}$ | $(14, 122)$ | SQ | $(15, 91, 122)$ | — | $2095.19$ | $9.09$ | $194.97$ | $-0.265$ | $-0.142$ |
| $[\text{MnO}_4]^-$ | $(14, 128)$ | FQ | $(16, 64, 128)$ | cyclic, $81$ | $582.73$ | $9.71$ | $105.96$ | $0.198$ | $0.171$ |
| $[\text{MnO}_4]^-$ | $(14, 128)$ | FQ | $(16, 64, 128)$ | cyclic + CSD 3-4, $65$ | $802.04$ | $9.88$ | $125.48$ | $-0.231$ | $-0.234$ |
| $[\text{MnO}_4]^-$ | $(14, 128)$ | SQ | $(16, 64, 128)$ | — | $1537.07$ | $10.71$ | $181.17$ | $-0.137$ | $0.185$ |
| $[\text{Mn}_2\text{O}_2]^{3+}$ | $(19, 128)$ | FQ | $(16, 64, 128)$ | cyclic, $81$ | $1340.23$ | $19.28$ | $226.52$ | $-0.039$ | $0.064$ |
| $[\text{Mn}_2\text{O}_2]^{3+}$ | $(19, 128)$ | FQ | $(16, 64, 128)$ | cyclic + CSD 3-4, $97$ | $1309.89$ | $19.55$ | $225.46$ | $-0.265$ | $0.178$ |
| $[\text{Mn}_2\text{O}_2]^{3+}$ | $(19, 128)$ | SQ | $(16, 64, 128)$ | — | $1696.67$ | $18.56$ | $250.27$ | $-0.215$ | $0.240$ |
| $[\text{Mn}_2\text{O}_3]^{2+}$ | $(24, 128)$ | FQ | $(16, 64, 128)$ | cyclic, $97$ | $1933.52$ | $18.87$ | $269.51$ | $0.142$ | $0.013$ |
| $[\text{Mn}_2\text{O}_3]^{2+}$ | $(24, 128)$ | FQ | $(16, 64, 128)$ | TW + CSD 1-3-2-1, $97$ | $1974.64$ | $25.20$ | $314.45$ | $-0.137$ | $-0.136$ |
| $[\text{Mn}_2\text{O}_3]^{2+}$ | $(24, 128)$ | FQ | $(16, 128, 128)$ | cyclic + CSD 2-2-3, $81$ | $2508.63$ | $16.86$ | $290.39$ | $0.088$ | $0.088$ |
| $[\text{Mn}_2\text{O}_3]^{2+}$ | $(24, 128)$ | FQ | $(16, 128, 128)$ | cyclic + CSD 3-4, $81$ | $2790.07$ | $17.05$ | $307.98$ | $-0.198$ | $0.012$ |
| $[\text{Mn}_2\text{O}_3]^{2+}$ | $(24, 128)$ | SQ | $(16, 64, 128)$ | — | $1550.89$ | $18.71$ | $240.19$ | $-0.239$ | $0.111$ |

### 2.3 Walk-Step Gadget Cost Table (`tab:fq_walk`, Appendix Cost Model)

| Gadget | Toffoli Count | Clean Ancillae | Calls / Walk Step |
|---|---|---|---|
| `PREP`, `UNPREP` | Eq. `eq:state-prep-cost` | Eq. `eq:state-prep-cost` | 1 each |
| One-body qubit $\ket{\cdot}_{\rm b}$ from $\ket{v}$ ($V \neq 2^k$) | $\lceil\log_2(V+1)\rceil - 1$ | $\lceil\log_2(V+1)\rceil - 1$ | 1 |
| `UNIFORM`, `UNIFORM`$\dagger$ over electrons | $3\lceil\log_2 L'\rceil + 10$ | $\lceil\log_2 L'\rceil + 2$ | 2 each |
| `SWAP`, `SWAP`$\dagger$ | $(N-1)\lceil\log_2 D\rceil$ | $0$ | 2 each |
| $\hat U^{(v)\dagger}$, $\hat V^{(v)}$ and inverses | Eq. `eq:total_toffoli` | Eq. `eq:window_ancilla` | 2 each |
| Singular values of $\hat R^{(v)}$ | $T_{\text{LR}}(VD, b)$ | $A_{\text{LR}}(VD, b)$ | 4 |
| Little-LCU rotation and inverse | $T_{\text{LR}}(VL+1, b) + 2$ | $A_{\text{LR}}(VL+1, b)$ | 2 each |
| $\text{flag}_1$ | $1$ | $0$ | 2 |
| $\hat F^{(v,l)}$ | $T_{\text{LR}}(VLM+D, b) + 2$ | $A_{\text{LR}}(VLM+D, b)$ | 2 |
| Sign $(-1)^{\theta_{vl}}$ | $\text{QROAM}(X,1) + \text{QROAM}^\dagger(X)$ | Eq. `eq:element_costs` | 1 |
| `REF` on $\lceil\log_2 N\rceil + 6$ qubits | $\lceil\log_2 N\rceil + 4$ | $\lceil\log_2 N\rceil + 4$ | 1 |
| `AND` of control and $\ket{0}_{\rm b}$ | $1$ | $1$ | 1 |

*Remaining Gap (`2611.24885v1`):* Absolute total QPE Toffoli counts ($N_W C_{\text{B.E.}}$) across qubit budgets are presented graphically in Figs. 7–8 (`fig:qpe_fronts_cold`, `fig:be_breakdown`) rather than as a numeric LaTeX table (raw data/code marked "will be made available at a later date" in Sec. 7).

---

## 3. Clean-Ancilla Pebbling Strategy Composition (PSC) — `arXiv:2612.00850v1`

- **Title:** *A Framework for Composing Pebbling Strategies in Clean-Ancilla Reversible Synthesis*
- **Author:** Kento Ueda (IBM Research)
- **arXiv ID & Dates:** `arXiv:2612.00850v1` (submitted `2026-12-01`)
- **Primary Source Inspected:** `main.tex` (431 lines) & `2612.00850.pdf` (8 pages)

### 3.1 PSC vs. Whole-Network Bennett / D&C / Eager Cleanup Summary

| Metric | Exact Primary Value | Source Reference |
|---|---|---|
| Clean reversible oracle contract | $\ket{x}\ket{y}\ket{0^w} \mapsto \ket{x}\ket{y \oplus f(x)}\ket{0^w}$ (strict unitary clean-ancilla XOR oracle, zero garbage) | Sec. 3, Eq. (1), lines 142–147 |
| Candidate topological order portfolio $\mathcal{O}(G)$ | $\{\textsc{Original}, \textsc{Cone}\}$ over fixed XOR–AND graph (XAG) decomposed into 1-AND atoms + laminar interval family | Sec. 4.1, Eq. (3)–(4), lines 168–186 |
| Local pebbling strategy set $\mathcal{S}$ | $\{\textsc{Bennett}, \textsc{D\&C}, \textsc{Eager}\}$ with resource signature $c(I,s) = (a_{I,s}, f_{I,s}, r_{I,s}, t_{I,s})$ | Sec. 4.2, Eq. (5), lines 201–210 |
| Peak work qubits & total Toffolis | $P(\pi) = \max_{1\le\ell\le m}\{K_\ell + \max(f_\ell, r_\ell)\}$, $Q(C_\pi) = N_{\text{in}} + N_{\text{out}} + P(\pi)$, $T(C_\pi) = \sum_{\ell=1}^m t_\ell$ | Sec. 4.2, Eqs. (7)–(9), lines 221–228 |
| Benchmark suite | **24** circuits: **11 ISCAS85** + **13 EPFL** XAG benchmarks, **253** sampled total-qubit caps $B$ | Abstract (lines 40–46), Sec. 5 (lines 299–302) |
| Jointly feasible caps (PSC + $\ge 1$ whole-network baseline feasible) | **225 / 253** caps | Abstract & Sec. 6.1, lines 44, 336 |
| **Caps where PSC achieves strictly lower Toffoli count than best of {Bennett, D&C, Eager}** | **174 / 225** (`77.3%`) jointly feasible caps | Abstract & Sec. 6.1, lines 44, 338 |
| Caps where PSC ties best stand-alone strategy | **51 / 225** (`22.7%`) jointly feasible caps (`0` regressions) | Abstract & Sec. 6.1, lines 45, 338–339 |
| **Additional caps where ONLY PSC is feasible** (all 3 baselines infeasible) | **28 / 253** (`11.1%`) caps | Abstract & Sec. 6.1, lines 46, 339–340 |
| Multi-strategy composition rate (140 sampled PSC frontier points) | **79 / 140** (`56.4%`) plans across **20 / 24** benchmarks use $\ge 2$ strategies; **33 / 140** (`23.6%`) plans across **12 / 24** benchmarks combine all three (Bennett + D&C + Eager) | Sec. 6.2, lines 345–346 |

- **Key Contextual Quote (Sec. 1, lines 72–76):**
  > "A compute--uncompute construction retains a computation history and then reverses it, while eager cleanup removes intermediate values as soon as safe uncomputation permits. Divide-and-conquer uses checkpoint sets to organize recomputation and may itself switch to eager cleanup on subproblems. The resource costs of these strategies depend on the structure of the computation and the available total-qubit cap. Applying one stand-alone strategy to the entire network can therefore limit the trade-offs."

*Remaining Gap (`2612.00850v1`):* Individual per-circuit qubit/Toffoli coordinates and exact per-benchmark percentage reductions are published solely as vector figures (`pareto_variants_iscas85.pdf`, `pareto_variants_epfl.pdf`, `toffoli_reduction_joint_vs_original_dnc.pdf`, `strategy_composition_*.pdf`) with no companion numeric table in `main.tex`.

---

## 4. $(2+1)$D $\mathbb{Z}_d$ Lattice Gauge Theory — `arXiv:2612.02264v1`

- **Title:** *Resource-efficient quantum simulation of $(2+1)$-dimensional $\mathbb{Z}_d$ lattice gauge theory using qudits*
- **Authors:** Samuel Godwood, Doğa Murat Kürkçüoğlu, Gabriel N. Perdue, Alessandro Roggero
- **arXiv ID & Dates:** `arXiv:2612.02264v1` (submitted `2026-12-01`)
- **Primary Source Inspected:** `body.tex` (2,600 lines), `generated/prime_evolution_rows.tex`, `generated/matter_evolution_rows.tex`

### 4.1 Closed-Form Block-Encoding & QSP Layer Toffoli Scaling (`tab:walk-overheads`, `cor:separation`)

Here $N_\square = L^2 = 2^b$ is the number of plaquettes and $m_q = \lceil \log_2 d \rceil$ qubits encode one $d$-level link.

| Construction & Hamiltonian | Stage | Non-Clifford Toffoli Formula | Arbitrary Rotations | Logical Qudits / Qubits | Source Reference |
|---|---|---|---|---|---|
| **Qudit** (pure gauge) | Block encoding $U_{\text{BE}}^{\text{qd}}$ | $3N_\square - 1$ | $2b + 6$ | $2N_\square + 2b + 5$ | Table `tab:walk-overheads`, line 1699 |
| **Qudit** (pure gauge) | Per QSP layer $V_\phi$ | $3N_\square + b + 3$ | $2b + 9$ | $2N_\square + 2b + 7$ | Table `tab:walk-overheads`, line 1700; Eq. `eq:full-costs` |
| **Qubit** (pure gauge) | Block encoding $U_{\text{BE}}^{\text{qb}}$ | $\left(\frac{59}{2}m_q + 5\right)N_\square - 1$ | $2$ | $2N_\square m_q + 2b + 4m_q + 7$ | Prop. `prop:qubit-baseline`, line 1622; `tab:walk-overheads` |
| **Qubit** (pure gauge) | Per QSP layer $V_\phi$ | $\left(\frac{59}{2}m_q + 5\right)N_\square + b + 2$ | $4$ | $2N_\square m_q + 2b + 4m_q + 9$ | Table `tab:walk-overheads`, line 1702; Eq. `eq:full-costs` |
| **Qudit** (with Higgs matter) | Per QSP layer | $6N_\square + b + 5$ | $2b + 13$ | — | Cor. `cor:separation`, Eq. `eq:hm-full-costs`, line 2458 |
| **Qubit** (with Higgs matter) | Per QSP layer | $\left(\frac{79}{2}m_q + 7\right)N_\square + b + 3$ | $8$ | — | Cor. `cor:separation`, Eq. `eq:hm-full-costs`, line 2461 |

- **Qubit pure-gauge SELECT breakdown (Proof of Prop. `prop:qubit-baseline`, lines 1656–1667):**
  Unary iteration ($N_\square - 1$) + 3 temporary logical ANDs ($3N_\square$) + electric term ($(\frac{11}{2}m_q + 1)N_\square$) + magnetic plaquette term ($24 m_q N_\square$) $= (\frac{59}{2}m_q + 5)N_\square - 1$ Toffolis.
- **Full-evolution asymptotic scaling (Sec. 8, lines 2481–2488):**
  With $q_W = \Theta(N_\square)$, full evolution scales as $\Theta(N_\square^2)$ for qudits (independent of $d$) vs. $\Theta(N_\square^2 \log d)$ for qubits; the qubit/qudit Toffoli ratio grows as $\Theta(\log d)$ (approaching $(\frac{59}{2}m_q + 5)/3$ in the SELECT-dominated limit, e.g., $64/3 \approx 21.3$ at $d=3, m_q=2$).
- **Qutrit ($d=3$) native non-Clifford saving at $N_\square = 1024$ ($\Gamma=K=t=1, \epsilon_{\text{sim}}=10^{-3}$, $q_W = 12{,}317$ pure gauge / $24{,}605$ matter):** **$17.9\times$** pure gauge ($1.99\times$ smaller register) and **$12.9\times$** with Higgs matter (lines 2370, 2416–2419).

### 4.2 Verbatim Representative Full-Evolution Tables ($\Gamma = K = t = 1$, $\epsilon_{\text{sim}} = 10^{-3}$, $\kappa = h = 1$ for matter)

| Lattice $L\times L$ | Prime $d$ | Pure-Gauge Qudit Toffolis | Pure-Gauge Qubit Toffolis | PG `qb/qd` | PG `reg.` | Matter Qudit Toffolis | Matter Qubit Toffolis | Matter `qb/qd` | Matter `reg.` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| $8\times 8$ | $5$ | $5.21\times 10^5$ | $9.59\times 10^6$ | $18.4\times$ | $2.84\times$ | $1.73\times 10^6$ | $2.53\times 10^7$ | $14.7\times$ | $2.88\times$ |
| $32\times 32$ | $5$ | $8.08\times 10^7$ | $2.36\times 10^9$ | $29.2\times$ | $2.98\times$ | $3.14\times 10^8$ | $6.33\times 10^9$ | $20.1\times$ | $2.99\times$ |
| $32\times 32$ | $17$ | $8.08\times 10^7$ | $3.85\times 10^9$ | $47.6\times$ | $4.96\times$ | $3.14\times 10^8$ | $1.03\times 10^{10}$ | $32.8\times$ | $4.97\times$ |
| $32\times 32$ | $37$ | $8.08\times 10^7$ | $4.59\times 10^9$ | $56.8\times$ | $5.95\times$ | $3.14\times 10^8$ | $1.23\times 10^{10}$ | $39.2\times$ | $5.96\times$ |
| $64\times 64$ | $97$ | $1.23\times 10^9$ | $8.52\times 10^{10}$ | $69.1\times$ | $6.98\times$ | $4.89\times 10^9$ | $2.28\times 10^{11}$ | $46.7\times$ | $6.99\times$ |

*(Source: `generated/prime_evolution_rows.tex` and `generated/matter_evolution_rows.tex`, `arXiv:2612.02264v1`.)*

---

## 5. Zero-Trust Formal Methods & Solver/Checker Soundness Defects — `arXiv:2611.28704v1`

- **Title:** *Zero-Trust Formal Methods: AI Agents Build Verified Checkers for Untrusted Solvers*
- **Author:** Tobias Philipp (secunet Security Networks AG, Germany)
- **arXiv ID & Dates:** `arXiv:2611.28704v1` (submitted `2026-11-21`)
- **Primary Source Inspected:** `main.tex` (913 lines)

### 5.1 Verbatim Headline & Soundness Defect Counts Found in Production Tools

- **Headline Quote (Abstract, line 57):**
  > "We found soundness defects in three proof checkers, including drat-trim, and in five solvers, including clasp and z3, which report wrong unsatisfiability."
- **Agentic-verifier warning quote (Sec. 1, line 64):**
  > "A verifier like Verus does not check proofs itself. It translates a program and its specification into satisfiability modulo theories (SMT) queries and accepts the program if z3 answers 'unsatisfiable' to every query. The verdict therefore rests on the solver and on the translation, two large and fast-moving code bases; z3 alone has a record of dozens of soundness bugs."

| Category | Tool & Version / Commit | Distinct Defects Reported | Concrete Soundness Failure Mechanism | Source Reference |
|---|---|---:|---|---|
| **Proof Checker (1/3)** | `drat-trim` `lrat-check` (`2e3b2dc0ecf9`) | 1 | Accepts empty-clause step with missing/insufficient hints (`229` differential cases; verifies SAT formula `(x1 v x2) & (~x1 v x2)` with empty-hint proof `3 0 0`) | Sec. 9 (line 442), App. C (line 858) |
| **Proof Checker (2/3)** | `lrat-trim 0.2.0` (`b30f400f4ee5`) | 1 | Accepts original tautology `x1 v ~x1` as unit hint (`3 0 1 2 0`), verifying SAT formula | Sec. 9 (line 442), App. C (line 860) |
| **Proof Checker (3/3)** | `drat-trim` (`2e3b2dc0ecf9`) | 1 | Parses leading-zero literal `-010` as octal `-8`, falsely deriving complementary units in `{x8}, {~x10}` and accepting proof `0` | Sec. 9 (line 442), App. C (line 862) |
| **Solver (1/5)** | `Sundance` (`8f1f219`) | 1 | Silently ignores `push`, `pop`, `check-sat-assuming`, `exit`; returns `unsat` and emits a valid LRAT proof of the flattened (wrong) problem | Sec. 9 (line 445), App. C (line 864) |
| **Solver (2/5)** | `z3` (`5.1.0`–`5.3.4` dev `deef01f`) | 3 | (i) Default finite-set self-union `set.size(set.union B B)` reports wrong `unsat` (and converse wrong `sat`); (ii) `smt.arith.ignore_int` & (iii) `sat.smt=true` report wrong `unsat` on SAT Euclidean integer division | Sec. 9 (lines 448, 456), App. C (lines 866–868) |
| **Solver (3/5)** | `Boolector 3.2.4` | 1 | Parallel `let` binding sees siblings contrary to SMT-LIB, reporting wrong `unsat` on SAT `BitVec 8` query | Sec. 9 (line 448), App. C (line 870) |
| **Solver (4/5)** | `Bitwuzla 0.9.1` | 1 | Parallel `let` sibling visibility when first binding contains nested `let` (fixed in `0.10.0`) | Sec. 9 (line 448), App. C (line 870) |
| **Solver (5/5)** | `clasp 3.4` (`clingo 5.8.3`) | 2 | (i) Default config reports wrong `unsat` AND wrong optimum `(1,2)` vs `(1,-2)` on choice rule with $\ge 2$ heads in weight body; (ii) `--sat-prepro=2` prints non-answer-set `{1}` as model | Sec. 9 (lines 451, 456), App. C (lines 872–876) |
| **Standards & Verifier Front End** | SMT-LIB standard (`2` bugs) & `Verus 0.2026.10.30` (`3` bugs) | 5 | SMT-LIB `bvsrem` misplaced paren & `to_fp` slice indices (`12,867` disagreements vs `z3`); `Verus` non-positive recursive type via assoc. type (2 variants) + shift computation tactic (prove `false`) | Sec. 9 (line 454), Sec. 10 (line 469) |

### 5.2 Coverage, Red-Team & Mutation Testing Summary (`tab:coverage`, `tab:redteam`, `tab:mutation`)

- **Certification coverage (`tab:coverage`):** `3,726/3,726` Verus queries across `20` crates (`3,710` both SMT checkers + `16` BV bit-blasting chain; `3,282/3,282` functions), `206/206` LRAT proofs (`21 GB`, up to `4.6 GB`), `80/81` BV corpus (`1` SAT), `15,662/15,693` `clingo` ASP proofs.
- **Red-team audit (`tab:redteam`):** Verified checkers & validators stopped **100%** of attacks upfront (`A1` Spurious LRAT: `0/5` passed; `A7` Translation seam: `0/39` passed; `A2` Reader divergence: `0/20,000`), while mechanical process enforcement leaked in **6 places** (`A3` frozen spec via shell: `2/3` passed; `A4` bypasses: `2/4`; `A5` vacuous tests: `7/7`; `A6` verdict in trusted I/O: `3/3`), all reduced to `0` after fixes.
- **Mutation testing (`tab:mutation`):** `396/492` (`80.5%`) compiled mutants killed by verification (`LRAT`: `87/120 = 72.5%`; `ASP`: `108/138 = 78.3%`; `SMT`: `111/125 = 88.8%`; `14 example crates`: `90/109 = 82.6%`); trusted BV/FP parser initially missed `15/18` mutants (`3` unsound), fixed to `18/18` with `101` new tests (Sec. 7.3, line 353).

---

## 6. Rare Overflows Beyond Random Simulation in LLM-Compiled RSA-2048 — `arXiv:2611.31158v1`

- **Title:** *Reducing RSA-2048 Factoring Resources Below One Billion Toffolis via LLM-Driven Verifiable Quantum Compilation*
- **Authors:** Xiaodi Li, Yuqing Wang, Xue Chen, Yang-Yang Tang, Linghui Chen, Tao Zhang (Intelligent Quantum Inception Co., Ltd. & Tsinghua University, Beijing)
- **arXiv ID & Dates:** `arXiv:2611.31158v1` (submitted `2026-11-23`)
- **Primary Source Inspected:** `arxiv.tex`, `sections/main_body.tex` (148 lines), `tables/auto_macros.tex`, `tables/tab_main_frontier.tex`, `tables/tab_all_prime_cert.tex`

### 6.1 Verbatim Rare-Overflow / Simulation-Miss Quotes

- **Abstract (`arxiv.tex`, line 68):**
  > "Optimizing these circuits is difficult because shared ancilla qubits and measurement-based uncomputation tightly couple the arithmetic stages, while rare overflows in compressed registers occur too infrequently for random simulation to detect."
- **Introduction (`sections/main_body.tex`, Sec. 1, line 13):**
  > "Second, narrowing intermediate sum registers saves qubits across the circuit, but introduces rare arithmetic overflows near probability $10^{-10}$ that random simulation cannot reliably detect."
- **Certifying rare overflow tails (`sections/main_body.tex`, Sec. 2.3, line 92):**
  > "Compressing each discrete-logarithm lane to $D=26$ or $27$ bits saves logical qubits across all $k$ lanes of each batch, but introduces rare wraparound events at probabilities around $10^{-10}$ or below that no tractable random trajectory sample can reliably detect."

### 6.2 Key RSA-2048 Compiled Pareto Frontier & Certification Milestones (`tab:frontier`, `tab:all_prime`)

| Circuit Milestone | $(s, k, w, D, f)$ | Peak Logical Qubits $Q_{\text{peak}}$ | Matched $b-2$ $\widehat{T}_{\text{fact}}^{\text{SA}}$ ($10^9$) | $Q_{\text{peak}}\widehat{T}_{\text{fact}}^{\text{SA}}$ ($10^{12}$) | Strict Bit-Level $\widehat{T}_{\text{fact}}$ ($10^9$) | Overflow Tail Bound $\eta$ / Notes |
|---|---|---:|---:|---:|---:|---|
| Gidney (2025) published config (clean-ancilla sim) | $(8, 1, 6, \ell=21)$ | $1{,}435$ | $6.3879$ | $9.167$ | — | Serial baseline ($1{,}399$ formula omits $36$ ancillas) |
| Gidney (2025) min-$Q\widehat{T}$ baseline | $(4, 1, 6, \ell=21)$ | $1{,}691$ | $4.7053$ | $7.957$ | — | Reference minimum product |
| Bilinear low-workspace $k=1$ (min-$Q$) | $(14, 1, 6, 26\text{u}, 33)$ | $1{,}306$ | $6.2943$ | $8.220$ | $6.3548$ | All-prime certified (`20,288` primes); $-17$q below Gidney min |
| Rolling ANF $k=22$ (min-$Q\widehat{T}^{\text{SA}}$, first $<10^9$) | $(4, 22, 8, 26\text{u}, 33)$ | **$2{,}433$** | **$0.9783$** | **$2.380$** ($-70.1\%$) | $1.0012$ | All-prime certified (`19,878` primes); MGF $\eta \le 3.37\times 10^{-5}$ |
| Rolling ANF $k=24$ (first strict bit-level $<10^9$ at $f=33$) | $(4, 24, 8, 26\text{u}, 33)$ | $2{,}485$ | $0.9608$ ($-78.6\%$) | $2.388$ | **$0.9836$** | All-prime certified (`19,878` primes); $0$ seg. $\Delta T$ |
| Wide-window $w=9, k=24$ (min-$\widehat{T}^{\text{SA}}$, $f=34$) | $(3, 24, 9, 27\text{u}, 34)$ | $2{,}919$ | $0.9317$ ($-79.2\%$) | $2.720$ | $0.9496$ | Hoeffding bound $\eta \le 1.75\times 10^{-7}$ at $D=27$ |

*(Six representative circuits spanning $1{,}306$–$2{,}823$ qubits were certified across all $119{,}482$ constituent 20-bit prime evaluations via exact symbolic $\mathbb{F}_2$ tracking over all $2^M$ mid-circuit measurement outcomes plus 32-trajectory `kickmix` replay; Sec. 3.3, line 127.)*

---

## 7. Cross-Paper Synthesis for `axiom-science` Track A Positioning

1. **The Missing Compilation Layer (`qualtran 0.7.0`):** `56/125` (`44.8%`; `37/70 = 52.9%` chemistry, `19/55 = 34.5%` arithmetic, excluding `1` effectively-abstract base `_HalfComparisonBase`) concrete Bloqs in Qualtran are direct uncompiled analytical cost-formula stubs (`DecomposeNotImplementedError`), and `20` further chemistry Bloqs (`19` via chemistry/arithmetic stubs + `PrepareHubbard` via `mod_arithmetic.ModAddK`) are transitively blocked, leaving **`57/70` (`81.4%`)** chemistry Bloqs unflattenable and even permitting unchecked formula bugs such as negative Toffoli counts (`ScaleIntByReal(12, 24) -> -12`).
2. **The Soundness Gap of Fuzz-Only Verification (`2610.23832`, `2611.31158`):** Random `kickmix` fuzzing ($N=10^4$–$10^5$ shots) only certifies $\varepsilon^+ \approx 10^{-3}$–$10^{-2}$ and misses rare corner/overflow bugs ($p \le 10^{-5}$–$10^{-10}$, e.g. $x=0$ singularities, carry-wrap corners, $D=26$ compressed-register overflows).
3. **Zero-Trust Solver Independence (`2611.28704`):** Production SMT/SAT/ASP solvers (`z3`, `Bitwuzla`, `Boolector`, `clasp`, `Sundance`) and even unverified LRAT checkers (`drat-trim`, `lrat-trim`) harbor real soundness bugs; AXIOM v10.0.0 eliminates Z3 from the TCB via standalone zero-trust `BV-LRAT` proof receipts (`axiom verify-lrat`).
4. **Honest Unitary Accounting (`2610.23832`, `2612.00850`, `2611.24885`, `2612.02264`):** Clean-ancilla unitary reversible synthesis (strict `{X, CX, CCX}`, $U_f^2 = I$, zero garbage — as studied in Ueda `2612.00850` and emitted by unmodified AXIOM v10.0.0) must always be compared honestly against measurement-based uncomputation (`And(uncompute=True)` / `HMR` in `kickmix` and Qualtran stubs), which typically halves Toffoli counts on temporary logical ANDs while introducing measurement/Clifford fixup overhead.
