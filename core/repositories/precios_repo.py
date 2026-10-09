# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection


class PreciosRepository:

    # ==========================
    # REGISTRAR NUEVO PRECIO
    # ==========================
    def registrar_precio(self, presentacion_id, proveedor_id, precio):
        conn = get_connection()
        cursor = conn.cursor()

        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO historial_precios
            (presentacion_id, proveedor_id, precio, fecha_registro)
            VALUES (?, ?, ?, ?)
        """, (presentacion_id, proveedor_id, precio, fecha))

        conn.commit()
        conn.close()

    # ==========================
    # OBTENER PRECIO ACTUAL
    # (Presentacion + Proveedor)
    # ==========================
    def obtener_precio_actual(self, presentacion_id, proveedor_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT precio
            FROM historial_precios
            WHERE presentacion_id = ?
            AND proveedor_id = ?
            ORDER BY fecha_registro DESC
            LIMIT 1
        """, (presentacion_id, proveedor_id))

        resultado = cursor.fetchone()
        conn.close()

        return resultado["precio"] if resultado else None

    # ==========================
    # OBTENER ÚLTIMO PRECIO
    # DE LA PRESENTACION (GLOBAL)
    # ==========================
    def obtener_ultimo_precio_presentacion(self, presentacion_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT precio
            FROM historial_precios
            WHERE presentacion_id = ?
            ORDER BY fecha_registro DESC
            LIMIT 1
        """, (presentacion_id,))

        resultado = cursor.fetchone()
        conn.close()

        return resultado["precio"] if resultado else None
