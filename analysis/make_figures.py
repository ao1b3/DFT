#!/usr/bin/env python3
"""Parse the committed QE outputs and write figures/*.png and figures/summary.md.

Inputs:  example_data/AlN_221*/  (supercell runs, QE 6.0)
         analysis/qe_runs/       (reference and spin-polarized runs, QE 7.6)
Usage:   python3 analysis/make_figures.py
"""
import re
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RY = 13.605693122994      # eV per Ry (CODATA 2018)
BOHR = 0.529177210903     # angstrom per bohr
KJMOL = 96.48533212       # kJ/mol per eV

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "example_data"
RUNS = ROOT / "analysis" / "qe_runs"
FIG = ROOT / "figures"

# label -> (committed run directory, dopant)
SYSTEMS = {"AlN": ("AlN_221", None), "Mg_Al": ("AlN_221_Mg", "Mg"), "Zn_Al": ("AlN_221_Zn", "Zn")}
SEMICORE_BANDS = {None: 0, "Mg": 4, "Zn": 0}   # Mg 2s+2p lie below N 2s
N_ATOMS_N = 8                                  # N 2s bands in the 2x2x1 cell

# experimental baselines (see README for citations)
EXP = {"a": 3.112, "c": 4.982, "gap": 6.25, "dHf_AlN": -318.0 / KJMOL,
       "EA_Mg": 0.51, "EA_Zn": 0.74}


def parse_pw(path):
    """Final values of one pw.x output."""
    t = Path(path).read_text()
    r = {}
    r["etot_ry"] = float(re.findall(r"^!\s+total energy\s+=\s+(-?[\d.]+) Ry", t, re.M)[-1])
    r["nelec"] = float(re.findall(r"number of electrons\s+=\s+([\d.]+)", t)[-1])
    r["nat"] = int(re.findall(r"number of atoms/cell\s+=\s+(\d+)", t)[-1])
    r["alat"] = float(re.findall(r"lattice parameter \(alat\)\s+=\s+([\d.]+)", t)[-1])
    r["cell"] = np.array(re.findall(r"a\(\d\) = \(\s*(\S+)\s+(\S+)\s+(\S+)\s*\)", t)[-3:], float) * r["alat"] * BOHR
    r["vol"] = float(re.findall(r"unit-cell volume\s+=\s+([\d.]+)", t)[-1]) * BOHR**3
    ef = re.findall(r"the Fermi energy is\s+(-?[\d.]+) ev", t)
    r["efermi"] = float(ef[-1]) if ef else None
    mag = re.findall(r"total magnetization\s+=\s+(-?[\d.]+)", t)
    r["mag"] = float(mag[-1]) if mag else 0.0
    r["nspin"] = 2 if "SPIN UP" in t or mag else 1
    r["converged"] = "convergence has been achieved" in t
    r["ecut"] = [float(x) for x in re.findall(r"(?:kinetic-energy|charge density) cutoff\s+=\s+([\d.]+)", t)[:2]]
    r["conv_thr"] = float(re.findall(r"convergence threshold\s+=\s+(\S+)", t)[0])
    nks = int(re.findall(r"number of k points=\s*(\d+)", t)[-1])
    r["nks"] = nks
    wk = [float(w) for w in re.findall(r"wk =\s+([\d.]+)", t)]
    # eigenvalues of the last printed set, per spin channel
    tail = t[t.rfind("End of self-consistent calculation"):]
    tail = tail[:tail.find("the Fermi energy is")] if "the Fermi energy is" in tail else tail
    parts = re.split(r"-+ SPIN (?:UP|DOWN) -+", tail)[1:] if r["nspin"] == 2 else [tail]
    eig = []
    for p in parts:
        blocks = re.split(r"k =.*bands \(ev\):", p)[1:]
        eig.append([[float(x) for x in re.findall(r"-?\d+\.\d+", b.split("occupation numbers")[0])] for b in blocks])
    if eig and eig[0]:
        nk = len(eig[0])
        r["eig"] = np.array(eig)                       # (nspin, nk, nbnd)
        # weights per channel sum to 2 (nspin=1, spin-degenerate) or 1 (nspin=2)
        w = np.array(wk[:nk])
        r["wk"] = w / w.sum() * (2.0 / r["nspin"])
    return r


def parse_magnetic_moments(path):
    """Site moments (Bohr magneton) of the last iteration; printed with verbosity='high'."""
    t = Path(path).read_text()
    blocks = t.split("Magnetic moment per site")
    if len(blocks) < 2:
        return None
    last = blocks[-1].split("\n\n")[0]
    return np.array([float(m) for m in re.findall(r"magn=\s*(-?[\d.]+)", last)])


def read_bands_gnu(path):
    blocks = Path(path).read_text().strip().split("\n\n")
    arr = np.array([np.loadtxt(b.splitlines()) for b in blocks])
    return arr[0, :, 0], arr[:, :, 1]                 # k (2pi/alat), E[band, k] (eV)


def kpath_labels(run_bands_out, scf):
    """Label each high-symmetry point of bands.x output from its position in the hexagonal BZ.

    bands.x prints cartesian k in units of 2pi/alat. For a1 = alat (1, 0, 0) the zone has
    M at |k_par| = 1/sqrt(3), K at 2/3, and A/L/H at k_z = alat / (2c).
    """
    t = Path(run_bands_out).read_text()
    pts = re.findall(r"high-symmetry point:\s*(-?\d+\.\d+)\s*(-?\d+\.\d+)\s*(-?\d+\.\d+)\s+x coordinate\s+(\S+)", t)
    c_over_alat = np.linalg.norm(scf["cell"][2]) / np.linalg.norm(scf["cell"][0])
    labels, xs = [], []
    for kx, ky, kz, x in pts:
        kpar = np.hypot(float(kx), float(ky))
        kzr = abs(float(kz)) * c_over_alat
        ref = np.array([0.0, 1 / np.sqrt(3), 2 / 3])
        i = int(np.argmin(abs(ref - kpar)))
        if abs(ref[i] - kpar) > 2e-3 or min(kzr, abs(kzr - 0.5)) > 2e-3:
            raise ValueError(f"k = ({kx}, {ky}, {kz}) is not a hexagonal special point")
        name = ["Γ", "M", "K"][i] if kzr < 0.25 else ["A", "L", "H"][i]
        labels.append(name)
        xs.append(float(x))
    return labels, xs


def band_edges(r):
    """Top of the highest (partly) occupied band and the bottom of the next band, over k and spin."""
    eig, wk = r["eig"], r["wk"]
    nv = int(np.ceil(r["nelec"] / 2))                  # band index (1-based) of the highest occupied band
    top = eig[:, :, nv - 1].max()
    cbm = eig[:, :, nv].min()
    return top, cbm


def n2s_mean(r, dopant):
    """k-weighted mean of the 8 N 2s bands: a deep reference to align different supercells."""
    s = SEMICORE_BANDS[dopant]
    e = r["eig"][:, :, s:s + N_ATOMS_N].mean(axis=2)  # (nspin, nk)
    return float((e * r["wk"]).sum() / (r["wk"].sum() * e.shape[0]))


def references():
    """Chemical potentials (eV/atom): fcc Al, hcp Mg, hcp Zn, N2 (analysis/qe_runs, final scf of each relax)."""
    runs = {"Al": "Al_fcc", "Mg": "Mg_hcp", "Zn": "Zn_hcp", "N": "N2_box"}
    out = {}
    for el, name in runs.items():
        r = parse_pw(RUNS / f"{name}.out")
        out[el] = r["etot_ry"] * RY / r["nat"]
    return out


def gaussian_dos(r, grid, sigma=0.1, shift=0.0):
    """Total DOS (states/eV/cell, both spins) from eigenvalues on a uniform k-mesh."""
    dos = np.zeros_like(grid)
    for s in range(r["eig"].shape[0]):
        for w, ek in zip(r["wk"], r["eig"][s]):
            dos += w * np.exp(-((grid[:, None] - (ek - shift)) ** 2) / (2 * sigma**2)).sum(axis=1)
    return dos / (sigma * np.sqrt(2 * np.pi))


def save(fig, name):
    """Write a compact palette PNG."""
    from PIL import Image
    path = FIG / name
    fig.savefig(path, dpi=100)
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(colors=64).save(path, optimize=True)


def plot_bands(scf):
    """Committed band structures (non-spin-polarized). Zero = top of the highest occupied band."""
    fig, axes = plt.subplots(1, 3, figsize=(10, 4.2), sharey=True)
    for ax, (lab, (d, X)) in zip(axes, SYSTEMS.items()):
        k, E = read_bands_gnu(DATA / d / "bands" / "bands.gnu")
        nv = int(np.ceil(scf[lab]["nelec"] / 2))
        top = E[nv - 1].max()
        for i, band in enumerate(E):
            ax.plot(k, band - top, lw=0.8, color="#1f4e79" if i < nv else "#b03a2e")
        labels, xs = kpath_labels(DATA / d / "run_bands.out", scf[lab])
        for x in xs:
            ax.axvline(x, color="0.8", lw=0.6)
        ax.set_xticks(xs, labels)
        ax.axhline(0, color="0.5", lw=0.6)
        if X:
            ef = scf[lab]["efermi"] - top
            ax.axhline(ef, color="k", ls="--", lw=0.8, label=f"$E_F$ = {ef:+.2f} eV")
            ax.legend(loc="center right", fontsize=8, frameon=False)
        gap = E[nv].min() - top
        ax.set_title(f"{lab.replace('_Al', '$_{Al}$')}  (gap {gap:.2f} eV)", fontsize=10)
        ax.set_xlim(k[0], k[-1])
    axes[0].set_ylim(-3, 6)
    axes[0].set_ylabel("E − (top of occupied band) (eV)")
    fig.suptitle("PBEsol bands from example_data (non-spin-polarized); red: empty bands", fontsize=10)
    fig.tight_layout()
    save(fig, "bands.png")


def plot_dos(cells, sigma=0.1):
    """Total DOS on the uniform 4x4x6 mesh of every cell, aligned on the mean N 2s level."""
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    grid = np.linspace(-9, 5.5, 1451)
    vbm0 = band_edges(cells["AlN"])[0] - n2s_mean(cells["AlN"], None)   # pristine VBM above its N 2s mean
    colors = {"AlN": "0.25", "Mg_Al": "#1f77b4", "Zn_Al": "#d62728"}
    for lab, (d, X) in SYSTEMS.items():
        r = cells[lab]
        shift = n2s_mean(r, X) + vbm0                                       # puts the pristine VBM at 0 eV
        ax.plot(grid, gaussian_dos(r, grid, sigma, shift), color=colors[lab], lw=1.1,
                label=lab.replace("_Al", "$_{Al}$"))
        if X:
            ax.axvline(r["efermi"] - shift, color=colors[lab], ls="--", lw=0.8)
    ax.axvline(0, color="0.25", ls=":", lw=0.8)
    ax.set_ylabel("DOS (states/eV/cell)")
    ax.set_ylim(bottom=0)
    ax.set_xlim(grid[0], grid[-1])
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.set_title("Total DOS, uniform 4x4x6 mesh, 0.1 eV Gaussian; dashed: $E_F$ of doped cells", fontsize=10)
    ax.set_xlabel("E − VBM(AlN) (eV); cells aligned on the mean N 2s level")
    fig.tight_layout()
    save(fig, "dos.png")


def formation_energy(e_doped_ry, e_host_ry, mu, X):
    """Neutral substitution, Al-rich and dopant-rich: E_f = E[X cell] - E[AlN cell] - mu_X + mu_Al (eV)."""
    return (e_doped_ry - e_host_ry) * RY - mu[X] + mu["Al"]


def plot_formation(rows, dhf):
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    dmu = np.array([dhf, 0.0])                                             # mu_Al - E(Al, fcc)
    for r, c in zip(rows[1:], ("#1f77b4", "#d62728")):
        ax.plot(dmu, r["ef_al"] + dmu, color=c, lw=1.5, label=r["system"].replace("_Al", "$_{Al}^0$"))
        ax.annotate(f"{r['ef_al']:.2f}", (0, r["ef_al"]), xytext=(-28, 4), textcoords="offset points", fontsize=8)
    ax.set_xlabel(r"$\mu_{Al} - E$(Al, fcc) (eV):  N-rich (left) to Al-rich (right)")
    ax.set_ylabel("formation energy (eV)")
    ax.set_title("Neutral substitution, $\\mu_X$ = bulk metal\n(4x4x6 mesh, same for all cells)", fontsize=10)
    ax.axhline(0, color="0.6", lw=0.6)
    ax.legend(frameon=False)
    fig.tight_layout()
    save(fig, "formation_energy.png")


def fmt(v, f="{:.2f}"):
    return "–" if v is None else f.format(v)


def write_summary(rows, dhf, mu):
    host = rows[0]
    lines = ["# Parsed results (written by analysis/make_figures.py)", "",
             "| System | a (Å) | c (Å) | ΔV/V (%) | KS gap (eV) | E_F − VB top (eV) | ΔVB top (eV) | ΔCBM (eV) "
             "| E_f Al-rich (eV) | E_f N-rich (eV) | E_f Al-rich, example_data (eV) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['system']} | {r['a']:.4f} | {r['c']:.4f} | {r['dV']:+.2f} | {r['gap']:.2f} | "
                     f"{fmt(r['ef_top'])} | {fmt(r.get('dtop'), '{:+.2f}')} | {fmt(r.get('dcbm'), '{:+.2f}')} | "
                     f"{fmt(r.get('ef_al'))} | {fmt(r.get('ef_n'))} | {fmt(r.get('ef_al_committed'))} |")
    lines += ["", "| Quantity | PBEsol (this repo) | Experiment |", "|---|---|---|",
              f"| a (Å) | {host['a']:.4f} | {EXP['a']} |",
              f"| c (Å) | {host['c']:.4f} | {EXP['c']} |",
              f"| Band gap (eV) | {host['gap']:.2f} | {EXP['gap']} |",
              f"| ΔH_f(AlN) (eV/f.u.) | {dhf:.2f} | {EXP['dHf_AlN']:.2f} |",
              f"| Acceptor level Mg / Zn (eV) | not calculated | {EXP['EA_Mg']} / {EXP['EA_Zn']} |", ""]
    for r in rows[1:]:
        if r.get("spin_E") is None:
            lines.append(f"- {r['system']} spin-polarized run: not available or not converged.")
            continue
        m = r["moments"]
        mm = "" if m is None else f", N site moments {m[m.size // 2:].min():+.3f} to {m[m.size // 2:].max():+.3f} μB"
        lines.append(f"- {r['system']} spin-polarized (4x4x6): total moment {r['mag']:.2f} μB/cell{mm}; "
                     f"E(spin) − E(no spin) = {r['de_spin']:+.1f} meV/cell; "
                     f"SCF converged: {r['spin_conv']}.")
    lines.append(f"- E_f(Zn_Al) − E_f(Mg_Al) = {rows[2]['ef_al'] - rows[1]['ef_al']:.2f} eV (4x4x6 runs), "
                 f"{rows[2]['ef_al_committed'] - rows[1]['ef_al_committed']:.2f} eV (example_data).")
    lines.append(f"- Zn 3d DOS peak: {rows[2]['zn3d']:.2f} eV below the AlN VBM (N 2s alignment).")
    lines.append("- Chemical potentials (eV/atom): " + ", ".join(f"{k} {v:.4f}" for k, v in mu.items()))
    text = "\n".join(lines) + "\n"
    (FIG / "summary.md").write_text(text)
    print(text)

    fig, ax = plt.subplots(figsize=(10, 1.7))
    ax.axis("off")
    cols = ["System", "a (Å)", "c (Å)", "ΔV/V (%)", "KS gap (eV)", "E_F − VB top", "ΔVB top", "ΔCBM",
            "E_f Al-rich", "E_f N-rich"]
    cells = [[r["system"], f"{r['a']:.3f}", f"{r['c']:.3f}", f"{r['dV']:+.2f}", f"{r['gap']:.2f}",
              fmt(r["ef_top"]), fmt(r.get("dtop"), "{:+.2f}"), fmt(r.get("dcbm"), "{:+.2f}"),
              fmt(r.get("ef_al")), fmt(r.get("ef_n"))] for r in rows]
    cells.append(["Experiment", f"{EXP['a']}", f"{EXP['c']}", "", f"{EXP['gap']}", "", "", "", "", ""])
    t = ax.table(cellText=cells, colLabels=cols, loc="center", cellLoc="center")
    t.auto_set_font_size(False)
    t.set_fontsize(8.5)
    t.scale(1, 1.3)
    ax.set_title("AlN 2x2x1, PBEsol (energies in eV)", fontsize=10)
    fig.tight_layout()
    save(fig, "summary_table.png")


def main():
    FIG.mkdir(exist_ok=True)
    scf = {lab: parse_pw(DATA / d / "scf.out") for lab, (d, X) in SYSTEMS.items()}
    # cells on the pristine 4x4x6 mesh: committed pristine scf, re-run doped cells (no spin)
    cells = {lab: scf[lab] if X is None else parse_pw(RUNS / f"{X}_ns1_k446.out") for lab, (d, X) in SYSTEMS.items()}
    mu = references()
    host = scf["AlN"]
    n_fu = host["nat"] // 2
    dhf = host["etot_ry"] * RY / n_fu - mu["Al"] - mu["N"]

    ref0 = n2s_mean(host, None)
    top0, cbm0 = band_edges(host)
    rows = []
    for lab, (d, X) in SYSTEMS.items():
        r = scf[lab]
        k, E = read_bands_gnu(DATA / d / "bands" / "bands.gnu")
        nv = int(np.ceil(r["nelec"] / 2))
        top_path = E[nv - 1].max()
        row = {"system": lab, "a": np.linalg.norm(r["cell"][0]) / 2, "c": np.linalg.norm(r["cell"][2]),
               "dV": 100 * (r["vol"] / host["vol"] - 1), "gap": E[nv].min() - top_path,
               "ef_top": (r["efermi"] - top_path) if X else None}
        if X:
            c = cells[lab]
            top, cbm = band_edges(c)
            row["dtop"] = (top - n2s_mean(c, X)) - (top0 - ref0)
            row["dcbm"] = (cbm - n2s_mean(c, X)) - (cbm0 - ref0)
            row["ef_al"] = formation_energy(c["etot_ry"], host["etot_ry"], mu, X)
            row["ef_n"] = row["ef_al"] + dhf
            row["ef_al_committed"] = formation_energy(r["etot_ry"], host["etot_ry"], mu, X)
            if X == "Zn":
                grid = np.linspace(-8, -4, 801)
                shift = n2s_mean(c, X) + (top0 - ref0)
                row["zn3d"] = -grid[np.argmax(gaussian_dos(c, grid, 0.1, shift))]
            spin_out = RUNS / f"{X}_ns2_k446.out"
            if spin_out.exists() and "!    total energy" in spin_out.read_text():
                s = parse_pw(spin_out)
                row.update(spin_E=s["etot_ry"], mag=s["mag"], spin_conv=s["converged"],
                           de_spin=(s["etot_ry"] - c["etot_ry"]) * RY * 1000,
                           moments=parse_magnetic_moments(spin_out))
        rows.append(row)

    plot_bands(scf)
    plot_dos(cells)
    plot_formation(rows, dhf)
    write_summary(rows, dhf, mu)


if __name__ == "__main__":
    main()
