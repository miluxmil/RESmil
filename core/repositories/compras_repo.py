# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection

class ComprasRepository:

    def crear_compra(self, proveedor_id, fecha_compra, total_compra, estado="PENDIENTE"):
        """Crea una nueva compra y devuelve su ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO compras (proveedor_id, fecha_compra, total_compra, estado)
            VALUES (?, ?, ?, ?)
        """, (proveedor_id, fecha_compra, total_compra, estado))
        compra_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return compra_id

    def agregar_item_compra(self, compra_id, presentacion_id, cantidad, precio_unitario):
        """Agrega un item a una compra existente."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO compras_items (compra_id, presentacion_id, cantidad, precio_unitario)
            VALUES (?, ?, ?, ?)
        """, (compra_id, presentacion_id, cantidad, precio_unitario))
        conn.commit()
        conn.close()

    def obtener_compra_por_id(self, compra_id):
        """Obtiene una compra por su ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                c.id, 
                c.proveedor_id, 
                p.nombre AS proveedor_nombre,
                c.fecha_compra, 
                c.total_compra, 
                c.estado
            FROM compras c
            LEFT JOIN proveedores p ON c.proveedor_id = p.id
            WHERE c.id = ?
        """, (compra_id,))
        compra = cursor.fetchone()
        conn.close()
        return compra

    def obtener_items_compra(self, compra_id):
        """Obtiene los items de una compra específica con el nombre de la presentación."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                ci.id, 
                ci.presentacion_id,
                pres.nombre_presentacion AS presentacion_nombre,
                pres.unidad_medida,
                ci.cantidad, 
                ci.precio_unitario
            FROM compras_items ci
            JOIN presentaciones pres ON ci.presentacion_id = pres.id
            WHERE ci.compra_id = ?
        """, (compra_id,))
        items = cursor.fetchall()
        conn.close()
        return items

    def obtener_todas_las_compras(self):
        """Obtiene todas las compras."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                c.id, 
                c.proveedor_id, 
                p.nombre AS proveedor_nombre,
                c.fecha_compra, 
                c.total_compra, 
                c.estado
            FROM compras c
            LEFT JOIN proveedores p ON c.proveedor_id = p.id
            ORDER BY c.fecha_compra DESC
        """)
        compras = cursor.fetchall()
        conn.close()
        return compras

    def actualizar_estado_compra(self, compra_id, nuevo_estado):
        """Actualiza el estado de una compra."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE compras
            SET estado = ?
            WHERE id = ?
        """, (nuevo_estado, compra_id))
        conn.commit()
        conn.close()
    
    def eliminar_compra(self, compra_id):
        """Elimina una compra y todos sus items."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM compras WHERE id = ?", (compra_id,))
        conn.commit()
        conn.close()