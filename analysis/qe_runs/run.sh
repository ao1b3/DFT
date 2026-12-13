#!/bin/bash
# Re-run the QE checks of this branch (QE 7.6 from conda-forge, 2 MPI ranks).
# Doped inputs reuse the geometry printed in example_data/AlN_221_{Mg,Zn}/scf.out.
cd "$(dirname "$0")"
NP=${NP:-2}
# Mg_ns2_k446 (spin) does not reach conv_thr. Its committed output was stopped after 35 SCF iterations.
for n in AlN_prim_check Al_fcc Mg_hcp Zn_hcp N2_box Mg_ns1_k446 Zn_ns1_k446 Mg_ns2_k446; do
  mpirun -np $NP pw.x -in $n.in > $n.out
done
rm -r tmp
