import numpy as np
import pymatgen
from pymatgen.core import Structure, Element
from pymatgen.analysis.structure_matcher import StructureMatcher

import os
current_directory = os.getcwd()
print(f"directory: {current_directory}")

# Load supercell
structure = Structure.from_file('AlN221.cif')

# indices of Al sites in the full structure (replace() needs these, not list positions)
al_indices = [i for i, site in enumerate(structure) if site.species_string == "Al"]

# place one Mg and one Zn on Al sites; keep only symmetry-inequivalent configurations
matcher = StructureMatcher()
unique_configs = []
for i in al_indices:
    for j in al_indices:
        if i != j:
            new_structure = structure.copy()
            new_structure.replace(i, Element("Mg"))
            new_structure.replace(j, Element("Zn"))
            if not any(matcher.fit(new_structure, config) for config in unique_configs):
                unique_configs.append(new_structure)

# save configurations
for idx, config in enumerate(unique_configs):
    config.to(filename=f'config_{idx}.cif')

print(f"Number of unique configurations: {len(unique_configs)}")
