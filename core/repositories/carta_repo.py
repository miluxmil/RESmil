# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from core.db import get_connection

class CartaRepository:
    def __init__(self):
        pass

    # --- Categorias (Categories) ---
    def crear_categoria(self, nombre):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO categorias (nombre) VALUES (?)", (nombre,))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_todas_categorias(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre FROM categorias ORDER BY nombre ASC")
        categorias = cursor.fetchall()
        conn.close()
        return categorias

    def obtener_categoria_por_id(self, categoria_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre FROM categorias WHERE id = ?", (categoria_id,))
        categoria = cursor.fetchone()
        conn.close()
        return categoria
    
    def obtener_categoria_por_nombre(self, nombre):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre FROM categorias WHERE nombre = ?", (nombre,))
        categoria = cursor.fetchone()
        conn.close()
        return categoria

    def actualizar_categoria(self, categoria_id, nuevo_nombre):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE categorias SET nombre = ? WHERE id = ?", (nuevo_nombre, categoria_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_categoria(self, categoria_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM categorias WHERE id = ?", (categoria_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    # --- Elementos de Carta (Menu Items) ---
    def agregar_elemento_carta(self, nombre, descripcion, precio, categoria_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO elementos_carta (nombre, descripcion, precio, categoria_id) VALUES (?, ?, ?, ?)",
                (nombre, descripcion, precio, categoria_id)
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_todos_elementos_carta(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ec.id, ec.nombre, ec.descripcion, ec.precio, c.nombre as categoria_nombre
            FROM elementos_carta ec
            JOIN categorias c ON ec.categoria_id = c.id
            ORDER BY c.nombre, ec.nombre ASC
        """)
        elementos = cursor.fetchall()
        conn.close()
        return elementos

    def obtener_elemento_carta_por_id(self, elemento_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ec.id, ec.nombre, ec.descripcion, ec.precio, ec.categoria_id, c.nombre as categoria_nombre
            FROM elementos_carta ec
            JOIN categorias c ON ec.categoria_id = c.id
            WHERE ec.id = ?
        """, (elemento_id,))
        elemento = cursor.fetchone()
        conn.close()
        return elemento
    
    def obtener_elemento_carta_por_nombre(self, nombre):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ec.id, ec.nombre, ec.descripcion, ec.precio, ec.categoria_id, c.nombre as categoria_nombre
            FROM elementos_carta ec
            JOIN categorias c ON ec.categoria_id = c.id
            WHERE ec.nombre = ?
        """, (nombre,))
        elemento = cursor.fetchone()
        conn.close()
        return elemento

    def actualizar_elemento_carta(self, elemento_id, nombre, descripcion, precio, categoria_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE elementos_carta SET nombre = ?, descripcion = ?, precio = ?, categoria_id = ? WHERE id = ?",
                (nombre, descripcion, precio, categoria_id, elemento_id)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_elemento_carta(self, elemento_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM elementos_carta WHERE id = ?", (elemento_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
