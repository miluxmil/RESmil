# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection


class ProveedoresRepository:

    def crear(self, nombre, telefono, direccion=None, email=None):
        conn = get_connection()
        cursor = conn.cursor()

        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO proveedores (nombre, telefono, direccion, email, fecha_registro)
            VALUES (?, ?, ?, ?, ?)
        """, (nombre, telefono, direccion, email, fecha))

        proveedor_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return proveedor_id

    def obtener_todos(self):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM proveedores ORDER BY id ASC")
        proveedores = cursor.fetchall()

        conn.close()
        return proveedores

    def obtener_por_id(self, proveedor_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM proveedores WHERE id = ?", (proveedor_id,))
        proveedor = cursor.fetchone()

        conn.close()
        return proveedor

    def obtener_por_nombre(self, nombre):
        """Obtiene un proveedor por su nombre exacto."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM proveedores WHERE nombre = ?", (nombre,))
        proveedor = cursor.fetchone()

        conn.close()
        return proveedor

    def actualizar(self, proveedor_id, nombre, telefono, direccion, email):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE proveedores
            SET nombre = ?, telefono = ?, direccion = ?, email = ?
            WHERE id = ?
        """, (nombre, telefono, direccion, email, proveedor_id))

        conn.commit()
        conn.close()

    def eliminar(self, proveedor_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM proveedores WHERE id = ?", (proveedor_id,))

        conn.commit()
        conn.close()
