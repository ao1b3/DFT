# Mg and Zn on the Al site of AlN (PBEsol, Quantum ESPRESSO)

This repository runs Quantum ESPRESSO (QE) on wurtzite AlN supercells.
One Mg atom or one Zn atom replaces one Al atom.

## Thesis

In a PBEsol 2x2x1 AlN supercell, neutral Zn_Al has a formation energy 1.18 eV higher than neutral Mg_Al.
This difference applies at the same Al chemical potential, with bulk Mg and bulk Zn as references.
Thus, under dopant-rich conditions, PBEsol predicts more neutral Mg_Al than Zn_Al in equilibrium.
A larger supercell, a hybrid functional, or a fully relaxed Zn cell can falsify the claim.
The claim fails if such a calculation gives a difference near 0 eV or below 0 eV.

## Method

- Code: QE `pw.x`, `bands.x`, `projwfc.x`. Functional: PBEsol.
- Pseudopotentials: pslibrary 1.0.0 ultrasoft files in `module/pseudo`.
- Cutoffs: 80 Ry (wavefunctions) and 550 Ry (charge density).
- Cell: 2x2x1 supercell with 16 atoms. The dopant fills 1 of 8 Al sites (12.5 %).
- `example_data/` holds the original runs (QE 6.0, `module/master.sh`). These runs are not spin-polarized.
- `analysis/qe_runs/` holds the runs of this branch (QE 7.6, conda-forge).
- These runs calculate fcc Al, hcp Mg, hcp Zn and N2 for the chemical potentials.
- These runs also repeat the doped cells on the 4x4x6 k-mesh of pristine AlN, without spin. One Mg_Al run adds spin.
- The doped runs use the geometry from `example_data/AlN_221_{Mg,Zn}/scf.out`.
- `analysis/make_figures.py` reads all QE outputs and writes `figures/`.

Formation energy of the neutral substitution X_Al (X = Mg, Zn):

    E_f = E[X cell] − E[AlN cell] − μ_X + μ_Al
    μ_X  = E(X, hcp)                       (dopant-rich limit)
    μ_Al = E(Al, fcc)                      (Al-rich)
    μ_Al = E(Al, fcc) + ΔH_f(AlN)          (N-rich)

## Baselines

| Quantity | PBEsol (this repo) | Experiment | Source |
|---|---|---|---|
| a (Å) | 3.1176 | 3.112 | [1] |
| c (Å) | 4.9902 | 4.982 | [1] |
| Band gap at Γ (eV) | 4.07 | 6.25 (0 K) | [1] |
| ΔH_f(AlN) (eV per AlN) | −3.20 | −3.30 | [2] |
| Mg acceptor level (eV) | not calculated | 0.51 | [3] |
| Zn acceptor level (eV) | not calculated | 0.74 | [4] |

The pristine supercell from the same workflow is the main baseline.
A 4-atom AlN cell, calculated here with QE 7.6, gives 4 × E = −205.19550588 Ry.
The committed 16-atom QE 6.0 run gives −205.19550427 Ry.
The difference is 22 μeV per cell. Thus, the two QE versions agree.

## Results

| System | a (Å) | c (Å) | ΔV/V (%) | KS gap (eV) | E_F − VB top (eV) | ΔVB top (eV) | ΔCBM (eV) | E_f Al-rich (eV) | E_f N-rich (eV) | E_f Al-rich, example_data (eV) |
|---|---|---|---|---|---|---|---|---|---|---|
| AlN | 3.1176 | 4.9902 | +0.00 | 4.07 | – | – | – | – | – | – |
| Mg_Al | 3.1508 | 5.0229 | +2.82 | 3.93 | -0.05 | -0.11 | -0.23 | 3.22 | 0.02 | 3.21 |
| Zn_Al | 3.1392 | 5.0169 | +1.93 | 3.63 | -0.14 | +0.26 | -0.18 | 4.39 | 1.19 | 4.40 |

- a, c: primitive-cell values from each supercell (a_supercell / 2).
- ΔV/V: supercell volume change against pristine AlN.
- KS gap: lowest empty band minus top of the highest occupied band, from the committed band paths.
- E_F − VB top: in both doped cells, E_F is in the valence band. Thus, the cells have holes.
- ΔVB top, ΔCBM: band-edge shifts against pristine AlN. The mean N 2s level aligns the cells.
- E_f: 4x4x6 runs from this branch. The last column uses the committed `example_data` energies.
- E_f(Zn_Al) − E_f(Mg_Al) = 1.18 eV (4x4x6 runs) and 1.19 eV (`example_data`). Both use unrounded E_f values.
- The 4x4x6 total energies differ from `example_data` by 6.7 meV (Mg) and 5.4 meV (Zn).
- `example_data` used other k-meshes, 560 Ry for Zn, and conv_thr = 1e-3 Ry for Mg.

Spin polarization (`analysis/qe_runs/Mg_ns2_k446`, Mg_Al only):

- The SCF did not reach conv_thr = 1e-5 Ry. This branch stopped it after 35 iterations, at an accuracy of 2.8e-4 Ry.
- In the last 8 iterations, the total energy changed by less than 1e-5 Ry.
- The last energy is 3.3 meV below the non-spin energy. The total moment is 0.57 μB per cell.
- This change is small against the 1.18 eV difference. Zn_Al has no spin-polarized run.

## Figures

- `figures/bands.png`: band structures along Γ–A–H–K–Γ–M–L. The script labels each point from its k-vector.
- `figures/dos.png`: total DOS of the three cells on one 4x4x6 k-mesh. The Zn 3d peak is 5.50 eV below the AlN VBM.
- `figures/formation_energy.png`: E_f against μ_Al for Mg_Al and Zn_Al.
- `figures/summary_table.png` and `figures/summary.md`: the results table.

![bands](figures/bands.png)
![dos](figures/dos.png)
![formation energy](figures/formation_energy.png)

## Input and output example

Input (`analysis/qe_runs/Zn_ns1_k446.in`, excerpt):

    &SYSTEM
      ibrav = 0, celldm(1) = 11.86435, nat = 16, ntyp = 3,
      ecutwfc = 80, ecutrho = 550,
      occupations = 'smearing', smearing = 'gauss', degauss = 0.02,
      nbnd = 48,
    /
    ATOMIC_SPECIES
    Al 26.9815 Al.pbesol-n-rrkjus_psl.1.0.0.UPF
    N  14.0067 N.pbesol-n-rrkjus_psl.1.0.0.UPF
    Zn 65.38 Zn.pbesol-dnl-rrkjus_psl.1.0.0.UPF
    ...
    K_POINTS (automatic)
    4 4 6 0 0 0

Output lines (`analysis/qe_runs/Zn_ns1_k446.out`):

         number of electrons       =        73.00
         the Fermi energy is     7.1029 ev
    !    total energy              =    -347.85319141 Ry
         convergence has been achieved in  25 iterations

Parsed result, with E[AlN cell] = −205.19550427 Ry, μ_Zn = −296.03189166 Ry / 2 and μ_Al = −5.03531945 Ry:

    E_f(Zn_Al, Al-rich) = (−347.85319141 + 205.19550427) × 13.605693 eV
                          + 2013.8595 eV − 68.5090 eV = 4.39 eV

## Limits

- PBEsol gives a band gap that is 35 % too small (4.07 eV against 6.25 eV).
- The cells are neutral. This repo does not calculate charged cells, so it gives no acceptor levels.
- No charged-defect corrections apply, because no charged cells exist.
- The 16-atom cell holds 12.5 % dopant. Dopant images are 6.3 Å apart in the plane and 5.0 Å apart along c.
- In PBEsol, the hole spreads over the valence band. Thus, the doped cells are metallic.
- Experiments show deep acceptor levels [3, 4]. Thus, the real hole stays near the dopant.
- The Zn geometry is not fully relaxed. The largest force is 0.019 Ry/bohr (Mg: 0.003 Ry/bohr).
- `example_data/AlN_221_Zn/vc-relax.out` stops after two SCF cycles. Its cells do not match `AlN_221_Zn/scf.out`.
- `example_data/AlN_221_Mg/vc-relax.out` stops before convergence. Its last cell is the cell in `AlN_221_Mg/scf.out`.
- μ_X = bulk metal. At N-rich conditions, Mg3N2 and Zn3N2 can set a lower μ_X. This repo does not calculate them.
- `example_data/*/dos/dos.csv` and the PDOS plots use the 121-point band path, not a uniform k-mesh.
- The spin-polarized Mg_Al run is not converged. Zn_Al has no spin-polarized run.
- This branch has no new PDOS. `projwfc.x` stopped with an error for both doped cells.
- `example_data/AlN_221/hyperparameters` shows a and c from the first BFGS step, not the final cell.

## Reproduce

    pip install numpy matplotlib pillow
    python3 analysis/make_figures.py

This command reads the committed outputs and writes `figures/`.
To repeat the QE runs, run `analysis/qe_runs/run.sh`. It needs QE 7.6. It takes about 30 min on 2 cores, plus about 1 h for the spin run.

## References

1. I. Vurgaftman, J. R. Meyer, L. R. Ram-Mohan, J. Appl. Phys. 89, 5815 (2001).
2. M. W. Chase, NIST-JANAF Thermochemical Tables, 4th ed., J. Phys. Chem. Ref. Data Monograph 9 (1998). ΔH_f = −318.0 kJ/mol.
3. K. B. Nam, M. L. Nakarmi, J. Li, J. Y. Lin, H. X. Jiang, Appl. Phys. Lett. 83, 878 (2003).
4. N. Nepal, M. L. Nakarmi, H. U. Jang, J. Y. Lin, H. X. Jiang, Appl. Phys. Lett. 89, 192111 (2006).
