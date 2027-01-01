# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection

class ListasPedidosRepository:

    def crear_lista(self, codigo_lista, fecha_creacion, usuario_genero, estado="GENERADA"):
        """Crea una nueva lista de pedidos y devuelve su ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO listas_pedidos (codigo_lista, fecha_creacion, estado, usuario_genero)
            VALUES (?, ?, ?, ?)
        """, (codigo_lista, fecha_creacion, estado, usuario_genero))
        lista_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return lista_id

    def crear_lista_con_items(self, codigo_lista, fecha_creacion, usuario_genero, items, estado="GENERADA"):
        """Crea una lista y todos sus items en una única transacción SQLite.

        Cada item debe ser un diccionario con presentacion_id, cantidad_sugerida
        y, opcionalmente, proveedor_id. Si cualquier inserción falla, se revierte
        tanto la lista como todos los items insertados.
        """
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO listas_pedidos (codigo_lista, fecha_creacion, estado, usuario_genero)
                VALUES (?, ?, ?, ?)
            """, (codigo_lista, fecha_creacion, estado, usuario_genero))
            lista_id = cursor.lastrowid

            for item in items:
                cursor.execute("""
                    INSERT INTO listas_pedidos_items
                    (lista_id, presentacion_id, cantidad_sugerida, surtido, proveedor_id)
                    VALUES (?, ?, ?, 0, ?)
                """, (
                    lista_id,
                    item["presentacion_id"],
                    item["cantidad_sugerida"],
                    item.get("proveedor_id")
                ))

            conn.commit()
            return lista_id
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def agregar_item_lista(self, lista_id, presentacion_id, cantidad_sugerida, proveedor_id=None):
        """Agrega un item a una lista de pedidos existente."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO listas_pedidos_items (lista_id, presentacion_id, cantidad_sugerida, surtido, proveedor_id)
            VALUES (?, ?, ?, 0, ?)
        """, (lista_id, presentacion_id, cantidad_sugerida, proveedor_id))
        conn.commit()
        conn.close()

    def obtener_lista_por_codigo(self, codigo_lista):
        """Obtiene una lista de pedidos por su código."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, codigo_lista, fecha_creacion, estado, usuario_genero, usuario_proceso
            FROM listas_pedidos
            WHERE codigo_lista = ?
        """, (codigo_lista,))
        lista = cursor.fetchone()
        conn.close()
        return lista

    def obtener_items_lista(self, lista_id):
        """Obtiene los items de una lista de pedidos específica con el nombre de la presentación y el proveedor."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                lpi.id, 
                lpi.presentacion_id,
                pres.nombre_presentacion AS presentacion_nombre,
                pres.unidad_medida,
                lpi.cantidad_sugerida,
                lpi.surtido,
                prod.nombre AS producto_nombre,
                prov.nombre AS proveedor_nombre,
                lpi.proveedor_id
            FROM listas_pedidos_items lpi
            JOIN presentaciones pres ON lpi.presentacion_id = pres.id
            JOIN productos prod ON pres.producto_id = prod.id
            LEFT JOIN proveedores prov ON lpi.proveedor_id = prov.id
            WHERE lpi.lista_id = ?
        """, (lista_id,))
        items = cursor.fetchall()
        conn.close()
        return items

    def obtener_todas_las_listas(self):
        """Obtiene todas las listas de pedidos ordenadas por fecha."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, codigo_lista, fecha_creacion, estado, usuario_genero, usuario_proceso
            FROM listas_pedidos
            ORDER BY fecha_creacion DESC
        """)
        listas = cursor.fetchall()
        conn.close()
        return listas

    def eliminar_lista(self, lista_id):
        """Elimina una lista de pedidos y sus items asociados."""
        conn = get_connection()
        cursor = conn.cursor()
        try:
            # Los items se eliminan automáticamente si hay ON DELETE CASCADE, 
            # de lo contrario hay que hacerlo manualmente.
            cursor.execute("DELETE FROM listas_pedidos_items WHERE lista_id = ?", (lista_id,))
            cursor.execute("DELETE FROM listas_pedidos WHERE id = ?", (lista_id,))
            conn.commit()
            return True
        except Exception:
            conn.rollback()
            return False
        finally:
            conn.close()

    def obtener_lista_con_items(self, codigo_lista):
        """
        Obtiene una lista de pedidos por su código, incluyendo todos sus items.
        Retorna un diccionario con los datos de la lista y una lista de sus items.
        """
        conn = get_connection()
        cursor = conn.cursor()

        # Obtener los detalles de la lista
        cursor.execute("""
            SELECT id, codigo_lista, fecha_creacion, estado, usuario_genero, usuario_proceso
            FROM listas_pedidos
            WHERE codigo_lista = ?
        """, (codigo_lista,))
        lista = cursor.fetchone()

        if lista:
            # Obtener los items de la lista
            cursor.execute("""
                SELECT 
                    lpi.presentacion_id,
                    pres.nombre_presentacion AS presentacion_nombre,
                    pres.unidad_medida AS presentacion_unidad_medida,
                    lpi.cantidad_sugerida,
                    lpi.surtido,
                    prov.nombre AS proveedor_nombre,
                    lpi.proveedor_id
                FROM listas_pedidos_items lpi
                JOIN presentaciones pres ON lpi.presentacion_id = pres.id
                LEFT JOIN proveedores prov ON lpi.proveedor_id = prov.id
                WHERE lpi.lista_id = ?
            """, (lista["id"],))
            items = cursor.fetchall()
            lista_dict = dict(lista)
            lista_dict["items"] = [dict(item) for item in items]
            conn.close()
            return lista_dict
        
        conn.close()
        return None

    def actualizar_estado_lista(self, lista_id, nuevo_estado, usuario_proceso=None):
        """Actualiza el estado de una lista de pedidos y el usuario que la procesó."""
        conn = get_connection()
        cursor = conn.cursor()
        if usuario_proceso:
            cursor.execute("""
                UPDATE listas_pedidos
                SET estado = ?, usuario_proceso = ?
                WHERE id = ?
            """, (nuevo_estado, usuario_proceso, lista_id))
        else:
            cursor.execute("""
                UPDATE listas_pedidos
                SET estado = ?
                WHERE id = ?
            """, (nuevo_estado, lista_id))
        conn.commit()
        conn.close()

    def actualizar_surtido_item(self, item_id, surtido_estado):
        """Actualiza si un item de la lista fue surtido (1) o no (0)."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE listas_pedidos_items
            SET surtido = ?
            WHERE id = ?
        """, (surtido_estado, item_id))
        conn.commit()
        conn.close()

    def eliminar_item_lista_por_id(self, item_id):
        """Elimina un ítem de la lista por su ID."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM listas_pedidos_items WHERE id = ?", (item_id,))
        conn.commit()
        conn.close()

    def actualizar_cantidad_item_lista(self, item_id, nueva_cantidad):
        """Actualiza la cantidad sugerida de un ítem en la lista."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE listas_pedidos_items
            SET cantidad_sugerida = ?
            WHERE id = ?
        """, (nueva_cantidad, item_id))
        conn.commit()
        conn.close()

    def obtener_listas_pendientes(self):
        """Obtiene las listas que aún no han sido surtidas ni canceladas."""
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, codigo_lista, fecha_creacion, estado, usuario_genero
            FROM listas_pedidos
            WHERE estado NOT IN ('SURTIDA', 'CANCELADA')
            ORDER BY fecha_creacion DESC
        """)
        listas = cursor.fetchall()
        conn.close()
        return listas
