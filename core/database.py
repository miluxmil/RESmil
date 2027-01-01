# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later
# See the LICENSE file for details.

"""Compatibility wrapper for the canonical database implementation.

New code should import from :mod:`core.db`. The legacy names in this module
remain available so older integrations continue using the same database file.
"""

from core.db import DB_PATH as _DB_PATH
from core.db import get_connection, init_db

DB_PATH = str(_DB_PATH)


def inicializar_db():
    """Initialize the complete RESmil schema and apply pending migrations."""
    return init_db()
