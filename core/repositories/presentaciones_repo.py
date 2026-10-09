# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import sqlite3
from datetime import datetime
from core.db import get_connection

class PresentacionesRepository:

    def crear(self, producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente=1.0, stock_actual=0.0, stock_minimo=0.0, codigo=None):
        conn = get_connection()
        cursor = conn.cursor()
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO presentaciones
            (producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente, stock_actual, stock_minimo, codigo, fecha_registro)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente, stock_actual, stock_minimo, codigo, fecha))

        conn.commit()
        conn.close()
        return cursor.lastrowid

    def obtener_por_id(self, presentacion_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row # Set row_factory for dictionary-like access
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente, stock_actual, stock_minimo, codigo, fecha_registro
            FROM presentaciones
            WHERE id = ?
        """, (presentacion_id,))
        presentacion = cursor.fetchone()
        conn.close()
        return dict(presentacion) if presentacion else None # Convert to dict if found

    def obtener_por_producto_id(self, producto_id):
        conn = get_connection()
        conn.row_factory = sqlite3.Row # Set row_factory for dictionary-like access
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente, stock_actual, stock_minimo, codigo, fecha_registro
            FROM presentaciones
            WHERE producto_id = ?
            ORDER BY nombre_presentacion ASC
        """, (producto_id,))
        presentaciones = [dict(row) for row in cursor.fetchall()] # Convert all fetched rows to dicts
        conn.close()
        return presentaciones
    
    def obtener_por_codigo(self, codigo):
        conn = get_connection()
        conn.row_factory = sqlite3.Row # Set row_factory for dictionary-like access
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, producto_id, nombre_presentacion, unidad_medida, cantidad_equivalente, stock_actual, stock_minimo, codigo, fecha_registro
            FROM presentaciones
            WHERE codigo = ?
        """, (codigo,))
        presentacion = cursor.fetchone()
        conn.close()
        return dict(presentacion) if presentacion else None # Convert to dict if found


    def actualizar_definicion(self, presentacion_id, nombre_presentacion, unidad_medida, cantidad_equivalente, codigo):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE presentaciones
            SET nombre_presentacion = ?,
                unidad_medida = ?,
                cantidad_equivalente = ?,
                codigo = ?
            WHERE id = ?
        """, (nombre_presentacion, unidad_medida, cantidad_equivalente, codigo, presentacion_id))
        conn.commit()
        conn.close()

    def eliminar(self, presentacion_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM presentaciones WHERE id = ?", (presentacion_id,))
        conn.commit()
        conn.close()

    def actualizar_stock_y_minimo(self, presentacion_id, stock_actual, stock_minimo):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE presentaciones
            SET stock_actual = ?,
                stock_minimo = ?
            WHERE id = ?
        """, (stock_actual, stock_minimo, presentacion_id))
        conn.commit()
        conn.close()

    def actualizar_stock(self, presentacion_id, cantidad_a_sumar):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE presentaciones
            SET stock_actual = stock_actual + ?
            WHERE id = ?
        """, (cantidad_a_sumar, presentacion_id))
        conn.commit()
        conn.close()

    def obtener_con_info_producto_filtrado(self, termino_busqueda=None, solo_sin_proveedor=False, limite=100):
        """
        Obtiene presentaciones con info de producto en una sola consulta SQL eficiente.
        Permite filtrar por nombre y limitar resultados para evitar colapso.
        """
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = """
            SELECT 
                pres.id, 
                pres.producto_id, 
                pres.nombre_presentacion, 
                pres.unidad_medida, 
                pres.cantidad_equivalente, 
                pres.stock_actual, 
                pres.stock_minimo, 
                pres.codigo,
                prod.nombre AS producto_nombre,
                GROUP_CONCAT(prov.nombre, ', ') AS proveedores_nombres
            FROM presentaciones pres
            JOIN productos prod ON pres.producto_id = prod.id
            LEFT JOIN presentacion_proveedor pp_sub ON pres.id = pp_sub.presentacion_id AND pp_sub.activo = 1
            LEFT JOIN proveedores prov ON pp_sub.proveedor_id = prov.id
            WHERE 1=1
        """
        params = []
        
        if solo_sin_proveedor:
            query += " AND NOT EXISTS (SELECT 1 FROM presentacion_proveedor pp WHERE pp.presentacion_id = pres.id AND pp.activo = 1)"
            
        if termino_busqueda:
            query += " AND (prod.nombre LIKE ? OR pres.nombre_presentacion LIKE ? OR pres.codigo LIKE ?)"
            like_term = f"%{termino_busqueda}%"
            params.extend([like_term, like_term, like_term])
            
        query += " GROUP BY pres.id ORDER BY pres.id DESC LIMIT ?"
        params.append(limite)
        
        cursor.execute(query, params)
        resultados = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return resultados

    def obtener_presentaciones_por_proveedor(self, proveedor_id):
        """
        Obtiene todas las presentaciones que un proveedor específico ofrece,
        a través de la tabla de relación 'presentacion_proveedor', incluyendo
        información del producto asociado.
        """
        conn = get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                p.id,
                p.producto_id,
                p.nombre_presentacion,
                p.unidad_medida,
                p.cantidad_equivalente,
                p.stock_actual,
                p.stock_minimo,
                p.codigo,
                p.fecha_registro,
                prod.nombre AS nombre_producto,
                prod.descripcion AS descripcion_producto
            FROM presentaciones p
            JOIN presentacion_proveedor pp ON p.id = pp.presentacion_id
            JOIN productos prod ON p.producto_id = prod.id
            WHERE pp.proveedor_id = ? AND pp.activo = 1
            ORDER BY prod.nombre, p.nombre_presentacion ASC
        """, (proveedor_id,))
        presentaciones = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return presentaciones

