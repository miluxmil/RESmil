# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import sqlite3
from datetime import datetime
from core.db import get_connection


class PresentacionProveedorRepository:

    # ==========================
    # ASIGNAR PROVEEDOR A PRESENTACION
    # ==========================
    def asignar(self, presentacion_id, proveedor_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO presentacion_proveedor (presentacion_id, proveedor_id, activo)
            VALUES (?, ?, 1)
        """, (presentacion_id, proveedor_id))

        conn.commit()
        conn.close()

    # ==========================
    # DESACTIVAR RELACIÓN
    # ==========================
    def desactivar(self, presentacion_id, proveedor_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE presentacion_proveedor
            SET activo = 0
            WHERE presentacion_id = ? AND proveedor_id = ?
        """, (presentacion_id, proveedor_id))

        conn.commit()
        conn.close()

    # ==========================
    # OBTENER PROVEEDORES POR PRESENTACION
    # ==========================
    def obtener_proveedores(self, presentacion_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT p.*
            FROM proveedores p
            JOIN presentacion_proveedor pp ON p.id = pp.proveedor_id
            WHERE pp.presentacion_id = ? AND pp.activo = 1
        """, (presentacion_id,))

        resultado = cursor.fetchall()
        conn.close()
        return resultado

    # ==========================
    # OBTENER PRESENTACIONES POR PROVEEDOR
    # ==========================
    def obtener_presentaciones_por_proveedor(self, proveedor_id):
        conn = get_connection()
        # Set row_factory to sqlite3.Row for dictionary-like access by column name
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("""
            SELECT 
                pr.id, pr.producto_id, pr.nombre_presentacion, pr.unidad_medida, pr.cantidad_equivalente,
                pr.stock_actual, pr.stock_minimo, pr.codigo, p.nombre AS producto_nombre
            FROM presentaciones pr
            JOIN presentacion_proveedor pp ON pr.id = pp.presentacion_id
            JOIN productos p ON pr.producto_id = p.id
            WHERE pp.proveedor_id = ? AND pp.activo = 1
        """, (proveedor_id,))

        resultado = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return resultado
