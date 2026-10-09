# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection

class RecetasRepository:
    def crear_receta(self, nombre, descripcion, categoria, porciones, costo_produccion, precio_venta_sugerido):
        conn = get_connection()
        cursor = conn.cursor()
        fecha_creacion = datetime.now().isoformat()
        try:
            cursor.execute("""
                INSERT INTO recetas (nombre, descripcion, categoria, porciones, costo_produccion, precio_venta_sugerido, fecha_creacion)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (nombre, descripcion, categoria, porciones, costo_produccion, precio_venta_sugerido, fecha_creacion))
            receta_id = cursor.lastrowid
            conn.commit()
            return receta_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_todas_recetas(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM recetas ORDER BY nombre ASC")
        recetas = cursor.fetchall()
        conn.close()
        return recetas

    def obtener_receta_por_id(self, receta_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM recetas WHERE id = ?", (receta_id,))
        receta = cursor.fetchone()
        conn.close()
        return receta
    
    def obtener_receta_por_nombre(self, nombre):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM recetas WHERE nombre = ?", (nombre,))
        receta = cursor.fetchone()
        conn.close()
        return receta

    def actualizar_receta(self, receta_id, nombre, descripcion, categoria, porciones, costo_produccion, precio_venta_sugerido):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE recetas
                SET nombre = ?, descripcion = ?, categoria = ?, porciones = ?, costo_produccion = ?, precio_venta_sugerido = ?
                WHERE id = ?
            """, (nombre, descripcion, categoria, porciones, costo_produccion, precio_venta_sugerido, receta_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_receta(self, receta_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM recetas WHERE id = ?", (receta_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def agregar_ingrediente(self, receta_id, presentacion_id, cantidad, unidad_medida):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO recetas_ingredientes (receta_id, presentacion_id, cantidad, unidad_medida)
                VALUES (?, ?, ?, ?)
            """, (receta_id, presentacion_id, cantidad, unidad_medida))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_ingredientes_receta(self, receta_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                ri.id,
                ri.presentacion_id,
                pres.nombre_presentacion AS presentacion_nombre,
                ri.cantidad,
                ri.unidad_medida,
                p.nombre AS producto_nombre_parent,
                p.rendimiento,
                pres.cantidad_equivalente,
                pres.unidad_medida AS presentacion_unidad
            FROM recetas_ingredientes ri
            JOIN presentaciones pres ON ri.presentacion_id = pres.id
            JOIN productos p ON pres.producto_id = p.id
            WHERE ri.receta_id = ?
            ORDER BY pres.nombre_presentacion ASC
        """, (receta_id,))
        ingredientes = cursor.fetchall()
        conn.close()
        return ingredientes

    def eliminar_ingrediente(self, ingrediente_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM recetas_ingredientes WHERE id = ?", (ingrediente_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def actualizar_ingrediente(self, ingrediente_id, cantidad, unidad_medida):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE recetas_ingredientes
                SET cantidad = ?, unidad_medida = ?
                WHERE id = ?
            """, (cantidad, unidad_medida, ingrediente_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def agregar_paso(self, receta_id, numero_paso, descripcion):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO recetas_pasos (receta_id, numero_paso, descripcion)
                VALUES (?, ?, ?)
            """, (receta_id, numero_paso, descripcion))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_pasos_receta(self, receta_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, numero_paso, descripcion FROM recetas_pasos WHERE receta_id = ? ORDER BY numero_paso ASC", (receta_id,))
        pasos = cursor.fetchall()
        conn.close()
        return pasos

    def eliminar_paso(self, paso_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM recetas_pasos WHERE id = ?", (paso_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def actualizar_paso(self, paso_id, descripcion):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE recetas_pasos SET descripcion = ? WHERE id = ?", (descripcion, paso_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
