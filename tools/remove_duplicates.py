# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import os
import re

file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'modules', 'compras.py')
with open(file_path, 'r') as f:
    content = f.read()

method_name = "_seleccionar_presentacion_por_proveedor"
# This pattern matches the method definition line and non-greedily consumes
# everything until the start of another method, class, or the end of the file.
# Using re.DOTALL to make '.' match newlines.
# Using re.MULTILINE to make '^' and '$' match the start/end of each line.
method_pattern = r"^\s*def\s+" + re.escape(method_name) + r"\(.*?:\).*?(?=\n^\s*def\s+|\n^\s*class\s+|\n^\s*@|\Z)"

cleaned_content = re.sub(method_pattern, '', content, flags=re.DOTALL | re.MULTILINE)

# Clean up any excessive empty lines that might result from removal
cleaned_content = re.sub(r'\n{3,}', '\n\n', cleaned_content)


with open(file_path, 'w') as f:
    f.write(cleaned_content)

print(f'All instances of {method_name} method removed.')