# Parsed results (written by analysis/make_figures.py)

| System | a (Å) | c (Å) | ΔV/V (%) | KS gap (eV) | E_F − VB top (eV) | ΔVB top (eV) | ΔCBM (eV) | E_f Al-rich (eV) | E_f N-rich (eV) | E_f Al-rich, example_data (eV) |
|---|---|---|---|---|---|---|---|---|---|---|
| AlN | 3.1176 | 4.9902 | +0.00 | 4.07 | – | – | – | – | – | – |
| Mg_Al | 3.1508 | 5.0229 | +2.82 | 3.93 | -0.05 | -0.11 | -0.23 | 3.22 | 0.02 | 3.21 |
| Zn_Al | 3.1392 | 5.0169 | +1.93 | 3.63 | -0.14 | +0.26 | -0.18 | 4.39 | 1.19 | 4.40 |

| Quantity | PBEsol (this repo) | Experiment |
|---|---|---|
| a (Å) | 3.1176 | 3.112 |
| c (Å) | 4.9902 | 4.982 |
| Band gap (eV) | 4.07 | 6.25 |
| ΔH_f(AlN) (eV/f.u.) | -3.20 | -3.30 |
| Acceptor level Mg / Zn (eV) | not calculated | 0.51 / 0.74 |

- Mg_Al spin-polarized (4x4x6): not converged, stopped after 35 SCF iterations at accuracy 2.8e-04 Ry; last E(spin) − E(no spin) = -3.3 meV/cell; total moment 0.57 μB/cell.
- Zn_Al spin-polarized run: not done.
- E_f(Zn_Al) − E_f(Mg_Al) = 1.18 eV (4x4x6 runs), 1.19 eV (example_data).
- Zn 3d DOS peak: 5.50 eV below the AlN VBM (N 2s alignment).
- Chemical potentials (eV/atom): Al -68.5090, Mg -1721.2128, Zn -2013.8595, N -277.2664
