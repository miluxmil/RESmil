# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import os
import re

file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'modules', 'compras.py')
with open(file_path, 'r') as f:
    content = f.read()

# Define the pattern to find the old line within _registrar_nueva_compra
old_line_pattern = r"(\s+)selected_presentations\s*=\s*self\._seleccionar_presentacion\(\)"
# Define the replacement line
replacement_line = r"\1selected_presentations = self._seleccionar_presentacion_por_proveedor(proveedor_existente['id'])"

# Find the _registrar_nueva_compra method block
registrar_nueva_compra_pattern = r"(def _registrar_nueva_compra\(self\):.*?)(def _registrar_compra_por_codigo_lista\(self\):|\Z)"

match = re.search(registrar_nueva_compra_pattern, content, re.DOTALL)

if match:
    registrar_nueva_compra_block = match.group(1)
    
    # Perform the replacement within this block
    modified_block, count = re.subn(old_line_pattern, replacement_line, registrar_nueva_compra_block, count=1)
    
    if count > 0:
        # Reconstruct the full content with the modified block
        cleaned_content = content[:match.start(1)] + modified_block + content[match.end(1):]
        with open(file_path, 'w') as f:
            f.write(cleaned_content)
        print("'_seleccionar_presentacion()' replaced with '_seleccionar_presentacion_por_proveedor()' in _registrar_nueva_compra.")
    else:
        print("Target line not found within _registrar_nueva_compra method, or already modified.")
else:
    print("_registrar_nueva_compra method not found.")