# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from datetime import datetime
from core.db import get_connection

class PersonalRepository:
    # Trabajadores
    def agregar_trabajador(self, nombre, cargo, fecha_ingreso, telefono, email, estatus='activo'):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO trabajadores (nombre, cargo, fecha_ingreso, telefono, email, estatus)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (nombre, cargo, fecha_ingreso, telefono, email, estatus))
            trabajador_id = cursor.lastrowid
            conn.commit()
            return trabajador_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_todos_trabajadores(self):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM trabajadores ORDER BY id ASC")
        trabajadores = cursor.fetchall()
        conn.close()
        return trabajadores

    def obtener_trabajador_por_id(self, trabajador_id):
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM trabajadores WHERE id = ?", (trabajador_id,))
        trabajador = cursor.fetchone()
        conn.close()
        return trabajador

    def actualizar_trabajador(self, trabajador_id, nombre, cargo, fecha_ingreso, telefono, email, estatus):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE trabajadores
                SET nombre = ?, cargo = ?, fecha_ingreso = ?, telefono = ?, email = ?, estatus = ?
                WHERE id = ?
            """, (nombre, cargo, fecha_ingreso, telefono, email, estatus, trabajador_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_trabajador(self, trabajador_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM trabajadores WHERE id = ?", (trabajador_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
            
    # Horarios
    def agregar_horario(self, trabajador_id, fecha, hora_inicio, hora_fin, tipo_actividad, descripcion=None):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO horarios (trabajador_id, fecha, hora_inicio, hora_fin, tipo_actividad, descripcion)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (trabajador_id, fecha, hora_inicio, hora_fin, tipo_actividad, descripcion))
            horario_id = cursor.lastrowid
            conn.commit()
            return horario_id
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_horarios_trabajador(self, trabajador_id, fecha_inicio=None, fecha_fin=None):
        conn = get_connection()
        cursor = conn.cursor()
        query = """
            SELECT * FROM horarios 
            WHERE trabajador_id = ?
        """
        params = [trabajador_id]

        if fecha_inicio:
            query += " AND fecha >= ?"
            params.append(fecha_inicio)
        if fecha_fin:
            query += " AND fecha <= ?"
            params.append(fecha_fin)
        
        query += " ORDER BY fecha ASC, hora_inicio ASC"

        cursor.execute(query, tuple(params))
        horarios = cursor.fetchall()
        conn.close()
        return horarios

    def actualizar_horario(self, horario_id, fecha, hora_inicio, hora_fin, tipo_actividad, descripcion):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                UPDATE horarios
                SET fecha = ?, hora_inicio = ?, hora_fin = ?, tipo_actividad = ?, descripcion = ?
                WHERE id = ?
            """, (fecha, hora_inicio, hora_fin, tipo_actividad, descripcion, horario_id))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_horario(self, horario_id):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM horarios WHERE id = ?", (horario_id,))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def eliminar_horarios_por_rango(self, trabajador_id, fecha_inicio, fecha_fin):
        conn = get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                DELETE FROM horarios
                WHERE trabajador_id = ? AND fecha >= ? AND fecha <= ?
            """, (trabajador_id, fecha_inicio, fecha_fin))
            conn.commit()
            return True
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def obtener_horarios_fecha(self, fecha):
        """Obtiene los horarios de todos los trabajadores para una fecha específica."""
        conn = get_connection()
        cursor = conn.cursor()
        # Unimos con trabajadores para tener los nombres y cargos
        cursor.execute("""
            SELECT t.nombre, t.cargo, h.hora_inicio, h.hora_fin, h.tipo_actividad, h.descripcion
            FROM trabajadores t
            LEFT JOIN horarios h ON t.id = h.trabajador_id AND h.fecha = ?
            WHERE t.estatus = 'activo'
            ORDER BY h.tipo_actividad DESC, h.hora_inicio ASC
        """, (fecha,))
        horarios = cursor.fetchall()
        conn.close()
        return horarios
