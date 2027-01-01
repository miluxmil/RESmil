# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection


class ProductosRepository:

    # ==========================
    # CREAR PRODUCTO
    # ==========================
    def crear(self, nombre, descripcion=None, rendimiento=1.0):
        conn = get_connection()
        try:
            # Serialize number allocation and product creation across processes.
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                UPDATE secuencia_productos
                SET ultimo_numero = ultimo_numero + 1
                WHERE id = 1
                """
            )
            secuencia = conn.execute(
                "SELECT ultimo_numero FROM secuencia_productos WHERE id = 1"
            ).fetchone()
            if secuencia is None:
                raise RuntimeError(
                    "La secuencia de productos no está inicializada. "
                    "Ejecute init_db() antes de registrar productos."
                )
            numero_producto = secuencia[0]
            fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor = conn.execute(
                """
                INSERT INTO productos
                (nombre, descripcion, rendimiento, fecha_registro, numero_producto)
                VALUES (?, ?, ?, ?, ?)
                """,
                (nombre, descripcion, rendimiento, fecha, numero_producto),
            )
            producto_id = cursor.lastrowid
            conn.commit()
            return producto_id
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        finally:
            conn.close()

    # ==========================
    # OBTENER TODOS
    # ==========================
    def obtener_todos(self):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, numero_producto, nombre, descripcion, rendimiento, fecha_registro
            FROM productos
            ORDER BY numero_producto ASC
        """)

        productos = cursor.fetchall()
        conn.close()
        return productos

    # ==========================
    # OBTENER POR ID
    # ==========================
    def obtener_por_id(self, producto_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, numero_producto, nombre, descripcion, rendimiento, fecha_registro
            FROM productos
            WHERE id = ?
        """, (producto_id,))

        producto = cursor.fetchone()
        conn.close()
        return producto

    # ==========================
    # OBTENER POR NÚMERO VISIBLE
    # ==========================
    def obtener_por_numero(self, numero_producto):
        conn = get_connection()
        try:
            return conn.execute(
                """
                SELECT id, numero_producto, nombre, descripcion,
                       rendimiento, fecha_registro
                FROM productos
                WHERE numero_producto = ?
                """,
                (numero_producto,),
            ).fetchone()
        finally:
            conn.close()

    # ==========================
    # OBTENER POR NOMBRE
    # ==========================
    def obtener_por_nombre(self, nombre):
        """Obtiene un producto por su nombre."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, numero_producto, nombre, descripcion, rendimiento, fecha_registro
            FROM productos
            WHERE nombre = ?
        """, (nombre,))

        producto = cursor.fetchone()
        conn.close()
        return producto

    # ==========================
    # ACTUALIZAR
    # ==========================
    def actualizar(self, producto_id, nombre, descripcion=None, rendimiento=1.0):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE productos
            SET nombre = ?,
                descripcion = ?,
                rendimiento = ?
            WHERE id = ?
        """, (nombre, descripcion, rendimiento, producto_id))

        conn.commit()
        conn.close()

    # ==========================
    # ELIMINAR
    # ==========================
    def eliminar(self, producto_id):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM productos
            WHERE id = ?
        """, (producto_id,))

        conn.commit()
        conn.close()

    # ==========================
    # OBTENER PRODUCTOS CON PRECIO ACTUAL
    # ==========================
    def obtener_productos_con_precio_actual(self):
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                p.id,
                p.numero_producto,
                p.nombre,
                p.descripcion,
                p.rendimiento
            FROM productos p
            ORDER BY p.nombre ASC
        """)

        productos = cursor.fetchall()
        conn.close()

        return productos

    # ==========================
    # OBTENER PRODUCTOS POR PROVEEDOR
    # ==========================
    def obtener_productos_por_proveedor(self, proveedor_id):
        """Obtiene todos los productos que tienen alguna presentación asociada con un proveedor específico (a través de la tabla de relación presentacion_proveedor)."""
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT
                p.id,
                p.numero_producto,
                p.nombre,
                p.descripcion,
                p.rendimiento,
                p.fecha_registro
            FROM productos p
            JOIN presentaciones pres ON p.id = pres.producto_id
            JOIN presentacion_proveedor pp ON pres.id = pp.presentacion_id
            WHERE pp.proveedor_id = ? AND pp.activo = 1
            ORDER BY p.numero_producto ASC
        """, (proveedor_id,))

        productos = cursor.fetchall()
        conn.close()
        return productos
