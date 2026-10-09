# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from core.db import get_connection


class ConfigRepository:

    def obtener(self, clave):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT valor FROM configuraciones WHERE clave = ?",
            (clave,)
        )
        row = cursor.fetchone()
        conn.close()

        return row["valor"] if row else None

    def guardar(self, clave, valor):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO configuraciones (clave, valor)
        VALUES (?, ?)
        ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
        """, (clave, valor))

        conn.commit()
        conn.close()
