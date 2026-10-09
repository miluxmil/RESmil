# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from core.db import get_connection

class EventosRepository:
    def __init__(self):
        # Tables are created by init_db in core/db.py
        pass

    # --- Event Menu Items ---
    def add_event_menu_item(self, nombre, tipo, descripcion=None, receta_id=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO items_evento_menu (nombre, tipo, descripcion, receta_id) VALUES (?, ?, ?, ?)",
                (nombre, tipo, descripcion, receta_id)
            )
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_event_menu_items(self, tipo=None):
        conn = get_connection()
        cursor = conn.cursor()
        if tipo:
            cursor.execute("SELECT id, nombre, tipo, descripcion, receta_id FROM items_evento_menu WHERE tipo = ? ORDER BY nombre ASC", (tipo,))
        else:
            cursor.execute("SELECT id, nombre, tipo, descripcion, receta_id FROM items_evento_menu ORDER BY tipo, nombre ASC")
        items = cursor.fetchall()
        conn.close()
        return items

    def get_event_menu_item_by_id(self, item_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre, tipo, descripcion, receta_id FROM items_evento_menu WHERE id = ?", (item_id,))
        item = cursor.fetchone()
        conn.close()
        return item
    
    def get_event_menu_item_by_name_and_type(self, nombre, tipo):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nombre, tipo, descripcion, receta_id FROM items_evento_menu WHERE nombre = ? AND tipo = ?", (nombre, tipo))
        item = cursor.fetchone()
        conn.close()
        return item

    def update_event_menu_item(self, item_id, nombre, tipo, descripcion, receta_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE items_evento_menu SET nombre = ?, tipo = ?, descripcion = ?, receta_id = ? WHERE id = ?",
                (nombre, tipo, descripcion, receta_id, item_id)
            )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def delete_event_menu_item(self, item_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM items_evento_menu WHERE id = ?", (item_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    # --- Events ---
    def add_event(self, event_type, fecha, lugar, numero_personas, details):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO eventos (tipo_evento_general, fecha, lugar, numero_personas) VALUES (?, ?, ?, ?)",
                (event_type, fecha, lugar, numero_personas)
            )
            event_id = cursor.lastrowid

            if event_type == "grupo":
                cursor.execute(
                    """
                    INSERT INTO eventos_grupos (
                        evento_id, tipo_grupo, lleva_galletas, lleva_cafe,
                        lleva_platillo, platillo_id, complementos_ids
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (event_id, details["tipo_grupo"], details["lleva_galletas"],
                     details["lleva_cafe"], details["lleva_platillo"],
                     details["platillo_id"], details["complementos_ids"])
                )
            elif event_type == "general":
                cursor.execute(
                    """
                    INSERT INTO eventos_generales (
                        evento_id, tipo_evento_especifico, entrada_id, platillo_id,
                        postre_id, lleva_pastel
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (event_id, details["tipo_evento_especifico"], details["entrada_id"],
                     details["platillo_id"], details["postre_id"], details["lleva_pastel"])
                )
            conn.commit()
            return event_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def update_event(self, event_id, event_type, fecha, lugar, numero_personas, details):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE eventos SET tipo_evento_general = ?, fecha = ?, lugar = ?, numero_personas = ? WHERE id = ?",
                (event_type, fecha, lugar, numero_personas, event_id)
            )

            if event_type == "grupo":
                cursor.execute(
                    """
                    UPDATE eventos_grupos SET
                        tipo_grupo = ?, lleva_galletas = ?, lleva_cafe = ?,
                        lleva_platillo = ?, platillo_id = ?, complementos_ids = ?
                    WHERE evento_id = ?
                    """,
                    (details["tipo_grupo"], details["lleva_galletas"],
                     details["lleva_cafe"], details["lleva_platillo"],
                     details["platillo_id"], details["complementos_ids"], event_id)
                )
            elif event_type == "general":
                cursor.execute(
                    """
                    UPDATE eventos_generales SET
                        tipo_evento_especifico = ?, entrada_id = ?, platillo_id = ?,
                        postre_id = ?, lleva_pastel = ?
                    WHERE evento_id = ?
                    """,
                    (details["tipo_evento_especifico"], details["entrada_id"],
                     details["platillo_id"], details["postre_id"], details["lleva_pastel"], event_id)
                )
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def delete_event(self, event_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM eventos WHERE id = ?", (event_id,))
            # ON DELETE CASCADE will handle child tables
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def get_event_by_id(self, event_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                e.id, e.tipo_evento_general, e.fecha, e.lugar, e.numero_personas,
                eg.tipo_grupo, eg.lleva_galletas, eg.lleva_cafe, eg.lleva_platillo, eg.platillo_id, eg.complementos_ids,
                el_plat.nombre AS platillo_nombre_grupo, el_comp.nombre AS complementos_nombre_grupo,
                egs.tipo_evento_especifico, egs.entrada_id, egs.platillo_id AS platillo_id_general, egs.postre_id, egs.lleva_pastel,
                el_entr.nombre AS entrada_nombre_general, el_plat_gen.nombre AS platillo_nombre_general, el_post.nombre AS postre_nombre_general
            FROM eventos e
            LEFT JOIN eventos_grupos eg ON e.id = eg.evento_id
            LEFT JOIN items_evento_menu el_plat ON eg.platillo_id = el_plat.id
            LEFT JOIN items_evento_menu el_comp ON INSTR(',' || eg.complementos_ids || ',', ',' || el_comp.id || ',') > 0 AND el_comp.tipo = 'complemento'
            LEFT JOIN eventos_generales egs ON e.id = egs.evento_id
            LEFT JOIN items_evento_menu el_entr ON egs.entrada_id = el_entr.id
            LEFT JOIN items_evento_menu el_plat_gen ON egs.platillo_id = el_plat_gen.id
            LEFT JOIN items_evento_menu el_post ON egs.postre_id = el_post.id
            WHERE e.id = ?
        """, (event_id,))
        event = cursor.fetchone()
        conn.close()
        return event

    def get_all_events(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                e.id, e.tipo_evento_general, e.fecha, e.lugar, e.numero_personas,
                eg.tipo_grupo, eg.lleva_galletas, eg.lleva_cafe, eg.lleva_platillo, eg.platillo_id, eg.complementos_ids,
                el_plat.nombre AS platillo_nombre_grupo, el_comp.nombre AS complementos_nombre_grupo,
                egs.tipo_evento_especifico, egs.entrada_id, egs.platillo_id AS platillo_id_general, egs.postre_id, egs.lleva_pastel,
                el_entr.nombre AS entrada_nombre_general, el_plat_gen.nombre AS platillo_nombre_general, el_post.nombre AS postre_nombre_general
            FROM eventos e
            LEFT JOIN eventos_grupos eg ON e.id = eg.evento_id
            LEFT JOIN items_evento_menu el_plat ON eg.platillo_id = el_plat.id
            LEFT JOIN items_evento_menu el_comp ON INSTR(',' || eg.complementos_ids || ',', ',' || el_comp.id || ',') > 0 AND el_comp.tipo = 'complemento'
            LEFT JOIN eventos_generales egs ON e.id = egs.evento_id
            LEFT JOIN items_evento_menu el_entr ON egs.entrada_id = el_entr.id
            LEFT JOIN items_evento_menu el_plat_gen ON egs.platillo_id = el_plat_gen.id
            LEFT JOIN items_evento_menu el_post ON egs.postre_id = el_post.id
            ORDER BY e.fecha ASC
        """)
        events = cursor.fetchall()
        conn.close()
        return events

    def get_events_by_date(self, date):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                e.id, e.tipo_evento_general, e.fecha, e.lugar, e.numero_personas,
                eg.tipo_grupo, eg.lleva_galletas, eg.lleva_cafe, eg.lleva_platillo, eg.platillo_id, eg.complementos_ids,
                el_plat.nombre AS platillo_nombre_grupo, el_comp.nombre AS complementos_nombre_grupo,
                egs.tipo_evento_especifico, egs.entrada_id, egs.platillo_id AS platillo_id_general, egs.postre_id, egs.lleva_pastel,
                el_entr.nombre AS entrada_nombre_general, el_plat_gen.nombre AS platillo_nombre_general, el_post.nombre AS postre_nombre_general
            FROM eventos e
            LEFT JOIN eventos_grupos eg ON e.id = eg.evento_id
            LEFT JOIN items_evento_menu el_plat ON eg.platillo_id = el_plat.id
            LEFT JOIN items_evento_menu el_comp ON INSTR(',' || eg.complementos_ids || ',', ',' || el_comp.id || ',') > 0 AND el_comp.tipo = 'complemento'
            LEFT JOIN eventos_generales egs ON e.id = egs.evento_id
            LEFT JOIN items_evento_menu el_entr ON egs.entrada_id = el_entr.id
            LEFT JOIN items_evento_menu el_plat_gen ON egs.platillo_id = el_plat_gen.id
            LEFT JOIN items_evento_menu el_post ON egs.postre_id = el_post.id
            WHERE e.fecha = ?
            ORDER BY e.fecha ASC
        """, (date,))
        events = cursor.fetchall()
        conn.close()
        return events

    def get_upcoming_events(self, start_date, end_date):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                e.id, e.tipo_evento_general, e.fecha, e.lugar, e.numero_personas,
                eg.tipo_grupo, eg.lleva_galletas, eg.lleva_cafe, eg.lleva_platillo, eg.platillo_id, eg.complementos_ids,
                el_plat.nombre AS platillo_nombre_grupo, el_comp.nombre AS complementos_nombre_grupo,
                egs.tipo_evento_especifico, egs.entrada_id, egs.platillo_id AS platillo_id_general, egs.postre_id, egs.lleva_pastel,
                el_entr.nombre AS entrada_nombre_general, el_plat_gen.nombre AS platillo_nombre_general, el_post.nombre AS postre_nombre_general
            FROM eventos e
            LEFT JOIN eventos_grupos eg ON e.id = eg.evento_id
            LEFT JOIN items_evento_menu el_plat ON eg.platillo_id = el_plat.id
            LEFT JOIN items_evento_menu el_comp ON INSTR(',' || eg.complementos_ids || ',', ',' || el_comp.id || ',') > 0 AND el_comp.tipo = 'complemento'
            LEFT JOIN eventos_generales egs ON e.id = egs.evento_id
            LEFT JOIN items_evento_menu el_entr ON egs.entrada_id = el_entr.id
            LEFT JOIN items_evento_menu el_plat_gen ON egs.platillo_id = el_plat_gen.id
            LEFT JOIN items_evento_menu el_post ON egs.postre_id = el_post.id
            WHERE e.fecha BETWEEN ? AND ?
            ORDER BY e.fecha ASC
        """, (start_date, end_date))
        events = cursor.fetchall()
        conn.close()
        return events