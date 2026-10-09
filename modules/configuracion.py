# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import json
import difflib # Added for similarity checks
from rich.table import Table as RichTable
from rich import box
from core.ui import clear, console, show_logo, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito
from core.navigation import input_prompt
from core.config_manager import ConfigManager
from core.repositories.productos_repo import ProductosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.repositories.recetas_repo import RecetasRepository # New
from core.repositories.compras_repo import ComprasRepository # New
import os
import shutil
import auth # Import the auth module
from core.privileges import admin_required, role_required, owner_required # Import decorators
import requests # For fetching updates from URLs
from packaging.version import Version # For robust version comparison
import sys # For exiting the application after update download

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, TableStyle, PageBreak, Image, Table as ReportLabTable
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from datetime import datetime
from pathlib import Path

class GestionUsuariosModule:
    def __init__(self, current_user):
        self.current_user = current_user # Store current user

    @admin_required
    def menu(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]👥 Gestión de Usuarios[/bold cyan]\n")

            console.print("[ 1 ]  Listar Usuarios")
            console.print("[ 2 ]  Crear Usuario")
            console.print("[ 3 ]  Editar Usuario")
            console.print("[ 4 ]  Cambiar Rol de Usuario")
            console.print("[ 5 ]  Cambiar Contraseña de Usuario")
            console.print("[ 6 ]  Activar/Desactivar Usuario")
            console.print("[ 7 ]  Eliminar Usuario")
            console.print("[ 0 ]  Volver\n")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._list_users()
            elif opcion == "2":
                self._create_user()
            elif opcion == "3":
                self._edit_user()
            elif opcion == "4":
                self._change_user_role()
            elif opcion == "5":
                self._change_user_password()
            elif opcion == "6":
                self._toggle_user_active_status()
            elif opcion == "7":
                self._delete_user()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    @role_required(['admin', 'operativo', 'financiero'])
    def _list_users(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]📋 Listado de Usuarios[/bold cyan]\n")
        users = auth.get_users()

        if not users:
            mostrar_advertencia("No hay usuarios registrados.")
        else:
            table = RichTable(box=box.ROUNDED, expand=True)
            table.add_column("ID", style="cyan", justify="center")
            table.add_column("Usuario", style="green")
            table.add_column("Nombre Personal", style="white")
            table.add_column("Cargo", style="yellow")
            table.add_column("Rol", style="magenta")
            table.add_column("Estado", justify="center")

            for user in users:
                status = "[green]Activo[/green]" if user["active"] else "[red]Inactivo[/red]"
                table.add_row(
                    str(user["id"]),
                    user["username"],
                    user["nombre_personal"] if user["nombre_personal"] else "N/A",
                    user["cargo"] if user["cargo"] else "N/A",
                    user["role"].upper(),
                    status
                )
            console.print(table)
        input("Presione Enter...")

    @admin_required
    def _create_user(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]➕ Crear Nuevo Usuario[/bold cyan]\n")
        username = input_prompt("Ingrese nombre de usuario")
        if not username:
            mostrar_error("Nombre de usuario no puede estar vacío.")
            input("Presione Enter...")
            return

        nombre_personal = input_prompt("Ingrese nombre personal (ej: Juan Martinez)")
        cargo = input_prompt("Ingrese cargo (ej: Chef)")

        password = input_prompt("Ingrese contraseña")
        if not password:
            mostrar_error("Contraseña no puede estar vacía.")
            input("Presione Enter...")
            return

        allowed_roles_str = "operativo, admin, financiero"
        if self.current_user.get('role') == 'owner':
            allowed_roles_str += ", owner"
        
        while True:
            role = input_prompt(f"Ingrese rol ({allowed_roles_str})")
            if role in ["operativo", "admin", "financiero"] or (role == "owner" and self.current_user.get('role') == 'owner'):
                break
            else:
                mostrar_error(f"Rol inválido. Debe ser uno de: {allowed_roles_str}.")

        if auth.create_user(username, password, role, nombre_personal, cargo):
            mostrar_info(f"Usuario '{username}' creado exitosamente.")
        else:
            mostrar_error(f"Error al crear usuario '{username}'. Puede que ya exista o ya exista un owner.")
        input("Presione Enter...")

    @admin_required
    def _edit_user(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Editar Datos de Usuario[/bold cyan]\n")
        self._list_users_simple()

        user_id_str = input_prompt("Ingrese el ID del usuario a editar")
        if not user_id_str.isdigit():
            mostrar_error("ID inválido.")
            input("Presione Enter...")
            return
        
        user_id = int(user_id_str)
        users = auth.get_users()
        user_to_edit = next((u for u in users if u["id"] == user_id), None)
        
        if not user_to_edit:
            mostrar_error("Usuario no encontrado.")
            input("Presione Enter...")
            return

        nuevo_nombre = input_prompt("Nuevo Nombre Personal", default=user_to_edit["nombre_personal"] if user_to_edit["nombre_personal"] else "")
        nuevo_cargo = input_prompt("Nuevo Cargo", default=user_to_edit["cargo"] if user_to_edit["cargo"] else "")

        if auth.update_user_details(user_id, nuevo_nombre, nuevo_cargo):
            mostrar_exito("Datos de usuario actualizados correctamente.")
        else:
            mostrar_error("Error al actualizar datos del usuario.")
        input("Presione Enter...")

    @admin_required
    def _change_user_role(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Cambiar Rol de Usuario[/bold cyan]\n")
        self._list_users_simple() # Helper to list users for selection

        user_id_str = input_prompt("Ingrese el ID del usuario a modificar")
        if not user_id_str.isdigit():
            mostrar_error("ID de usuario inválido.")
            input("Presione Enter...")
            return
        user_id = int(user_id_str)

        users_list = auth.get_users()
        user_to_modify = next((u for u in users_list if u["id"] == user_id), None)
        if not user_to_modify:
            mostrar_error("Usuario no encontrado.")
            input("Presione Enter...")
            return
        
        # OWNER specific restrictions
        if user_to_modify["role"] == 'owner' and self.current_user.get('role') != 'owner':
            mostrar_error("Acceso denegado: Solo el owner puede cambiar el rol del usuario 'owner'.")
            input("Presione Enter...")
            return
        
        # ADMIN specific restrictions (non-owner admin)
        if self.current_user.get('role') == 'admin' and user_to_modify["role"] in ['admin', 'owner']:
            mostrar_error("Acceso denegado: Un administrador no puede cambiar el rol de otro administrador o del owner.")
            input("Presione Enter...")
            return

        allowed_roles_str = "operativo, financiero"
        if self.current_user.get('role') in ['admin', 'owner']: # Admin or owner can create other admins
            allowed_roles_str += ", admin"
        if self.current_user.get('role') == 'owner': # Only owner can set owner role
            allowed_roles_str += ", owner"

        while True:
            new_role = input_prompt(f"Ingrese nuevo rol ({allowed_roles_str})")
            if new_role in ["operativo", "financiero"] or \
               (new_role == "admin" and self.current_user.get('role') in ['admin', 'owner']) or \
               (new_role == "owner" and self.current_user.get('role') == 'owner'):
                break
            else:
                mostrar_error(f"Rol inválido. Debe ser uno de: {allowed_roles_str}.")
        
        if auth.update_user_role(user_id, new_role):
            mostrar_info(f"Rol del usuario ID {user_id} actualizado a '{new_role}'.")
        else:
            mostrar_error("Error al actualizar rol del usuario.")
        input("Presione Enter...")

    @admin_required
    def _change_user_password(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔑 Cambiar Contraseña de Usuario[/bold cyan]\n")
        self._list_users_simple()

        user_id_str = input_prompt("Ingrese el ID del usuario para cambiar contraseña")
        if not user_id_str.isdigit():
            mostrar_error("ID de usuario inválido.")
            input("Presione Enter...")
            return
        user_id = int(user_id_str)

        users = auth.get_users()
        user_exists = any(u["id"] == user_id for u in users)
        if not user_exists:
            mostrar_error("Usuario no encontrado.")
            input("Presione Enter...")
            return

        new_password = input_prompt("Ingrese la nueva contraseña")
        if not new_password:
            mostrar_error("La contraseña no puede estar vacía.")
            input("Presione Enter...")
            return
        
        if auth.change_user_password(user_id, new_password):
            mostrar_info(f"Contraseña del usuario ID {user_id} actualizada.")
        else:
            mostrar_error("Error al cambiar contraseña del usuario.")
        input("Presione Enter...")

    @admin_required
    def _toggle_user_active_status(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔄 Activar/Desactivar Usuario[/bold cyan]\n")
        self._list_users_simple()

        user_id_str = input_prompt("Ingrese el ID del usuario a activar/desactivar")
        if not user_id_str.isdigit():
            mostrar_error("ID de usuario inválido.")
            input("Presione Enter...")
            return
        user_id = int(user_id_str)

        users_list = auth.get_users()
        user_to_toggle = next((u for u in users_list if u["id"] == user_id), None)
        if not user_to_toggle:
            mostrar_error("Usuario no encontrado.")
            input("Presione Enter...")
            return
        
        # Restrictions based on current_user's role
        if self.current_user.get('role') != 'owner':
            if user_to_toggle["role"] == 'owner':
                mostrar_error("Acceso denegado: Solo el owner puede activar/desactivar al usuario 'owner'.")
                input("Presione Enter...")
                return
            if user_to_toggle["role"] == 'admin':
                mostrar_error("Acceso denegado: Un administrador no puede activar/desactivar a otro administrador.")
                input("Presione Enter...")
                return

        current_status = "activo" if user_to_toggle["active"] else "inactivo"
        action = input_prompt(f"El usuario ID {user_id} está {current_status}. ¿Desea [A]ctivar o [D]esactivar? (A/D)").lower()

        if action == "a":
            if auth.set_user_active_status(user_id, True):
                mostrar_info(f"Usuario ID {user_id} activado.")
            else:
                mostrar_error("Error al activar usuario.")
        elif action == "d":
            if auth.set_user_active_status(user_id, False):
                mostrar_info(f"Usuario ID {user_id} desactivado.")
            else:
                mostrar_error("Error al desactivar usuario.")
        else:
            mostrar_error("Opción inválida.")
        input("Presione Enter...")
    
    @admin_required
    def _delete_user(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🗑️ Eliminar Usuario[/bold cyan]\n")
        self._list_users_simple()

        user_id_str = input_prompt("Ingrese el ID del usuario a eliminar")
        if not user_id_str.isdigit():
            mostrar_error("ID de usuario inválido.")
            input("Presione Enter...")
            return
        user_id = int(user_id_str)

        users_list = auth.get_users()
        user_to_delete = next((u for u in users_list if u["id"] == user_id), None)
        if not user_to_delete:
            mostrar_error("Usuario no encontrado.")
            input("Presione Enter...")
            return
        
        # Prevent owner from deleting themselves
        if user_to_delete["id"] == self.current_user["id"] and user_to_delete["role"] == 'owner':
            mostrar_error("Acceso denegado: El usuario 'owner' no puede eliminarse a sí mismo.")
            input("Presione Enter...")
            return

        # Restrictions based on current_user's role
        if self.current_user.get('role') != 'owner':
            if user_to_delete["role"] == 'owner':
                mostrar_error("Acceso denegado: Solo el owner puede eliminar al usuario 'owner'.")
                input("Presione Enter...")
                return
            if user_to_delete["role"] == 'admin':
                mostrar_error("Acceso denegado: Un administrador no puede eliminar a otro administrador.")
                input("Presione Enter...")
                return

        confirm = input_prompt(f"¿Está seguro de que desea eliminar al usuario '{user_to_delete['username']}' (ID: {user_id})? Esta acción es irreversible (s/n)").lower()
        
        if confirm == "s":
            # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
            if auth.solicitar_confirmacion_password(self.current_user):
                if auth.delete_user(user_id):
                    mostrar_info(f"Usuario '{user_to_delete['username']}' eliminado exitosamente.")
                else:
                    mostrar_error("Error al eliminar usuario.")
            else:
                mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        else:
            mostrar_advertencia("Eliminación cancelada.")
        input("Presione Enter...")
    
    def _list_users_simple(self):
        users = auth.get_users()
        if not users:
            mostrar_advertencia("No hay usuarios registrados.")
            return
        table = RichTable(box=box.SIMPLE)
        table.add_column("ID", style="cyan")
        table.add_column("Usuario")
        table.add_column("Rol")
        table.add_column("Estado")
        for user in users:
            status = "[green]Activo[/green]" if user["active"] else "[red]Inactivo[/red]"
            table.add_row(str(user["id"]), user["username"], user["role"], status)
        console.print(table)


class ConfiguracionModule:
    CURRENT_VERSION = "1.0" # Define current version of the application

    def __init__(self, current_user):
        self.current_user = current_user
        self.config = ConfigManager()
        self.presentaciones_repo = PresentacionesRepository()
        self.productos_repo = ProductosRepository() # Already imported, but good to explicitly initialize
        self.proveedores_repo = ProveedoresRepository() # Already imported, but good to explicitly initialize
        self.recetas_repo = RecetasRepository() # New
        self.compras_repo = ComprasRepository() # New

    def _validar_duplicado_importacion(self, nombre):
        """
        Verifica duplicados o similares durante la importación.
        Retorna: 'SKIP' (omitir), 'UPDATE' (actualizar), 'NEW' (crear nuevo).
        """
        productos_existentes = self.productos_repo.obtener_todos()
        nombre_normalizado = nombre.strip().lower()
        
        similares = []
        for p in productos_existentes:
            existente_nom = p["nombre"].strip().lower()
            
            # 1. Coincidencia Exacta
            if existente_nom == nombre_normalizado:
                mostrar_advertencia(f"El producto '{nombre}' ya existe exactamente igual.")
                opcion = input_prompt("¿Qué desea hacer? [A]ctualizar existente, [O]mitir este producto (A/O)", default="O").upper()
                return "UPDATE" if opcion == "A" else "SKIP"
                
            # 2. Coincidencia Similar
            similitud = difflib.SequenceMatcher(None, nombre_normalizado, existente_nom).ratio()
            if similitud > 0.7:
                similares.append(p["nombre"])
        
        if similares:
            clear()
            show_logo()
            mostrar_advertencia(f"Importación: Se encontraron productos similares a '{nombre}':")
            for s in similares:
                console.print(f" - [bold yellow]{s}[/bold yellow]")
            
            confirm = input_prompt(f"\n¿Desea registrar '{nombre}' como un producto NUEVO? (S/N)", default="N")
            if confirm.upper() != "S":
                return "SKIP"
                
        return "NEW"

    # =============================
    # MENÚ PRINCIPAL
    # =============================
    @admin_required
    def menu(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]⚙ Configuración del Sistema[/bold cyan]\n")

            console.print("[ 1 ]  Configuración de Unidades")
            console.print("[ 2 ]  Configurar Moneda")
            console.print("[ 3 ]  Datos de la Empresa")
            console.print("[ 4 ]  Gestionar Copias de Seguridad")
            console.print("[ 5 ]  Importar/Exportar Datos")
            console.print("[ 6 ]  Configurar Ruta de Exportación")
            console.print("[ 7 ]  Configurar Ruta del Logo")
            
            # Show "Configurar Ruta de Actualización" only to owner
            if self.current_user and self.current_user.get('role') == 'owner':
                console.print("[ 8 ]  Configurar Ruta de Actualización")
                console.print("[ 9 ]  Actualizar Programa")
                console.print("[ 10 ] Gestión de Usuarios")
                console.print("[ 11 ] Acerca de...")
                console.print("[ 0 ]  Volver\n")

                opcion = input_prompt("Seleccione una opción")

                if opcion == "1":
                    self.configurar_unidades()
                elif opcion == "2":
                    self.configurar_moneda()
                elif opcion == "3":
                    self.datos_empresa()
                elif opcion == "4":
                    self.backups()
                elif opcion == "5":
                        self.importar_exportar()
                elif opcion == "6":
                    self.configurar_ruta_exportacion()
                elif opcion == "7":
                    self.configurar_ruta_logo()
                elif opcion == "8":
                    self._configurar_ruta_actualizacion()
                elif opcion == "9":
                    self.actualizar()
                elif opcion == "10":
                    GestionUsuariosModule(self.current_user).menu()
                elif opcion == "11":
                    self.acerca_de()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")
            else: # For non-owner users
                console.print("[ 8 ]  Actualizar Programa")
                console.print("[ 9 ]  Gestión de Usuarios")
                console.print("[ 10 ] Acerca de...")
                console.print("[ 0 ]  Volver\n")

                opcion = input_prompt("Seleccione una opción")

                if opcion == "1":
                    self.configurar_unidades()
                elif opcion == "2":
                    self.configurar_moneda()
                elif opcion == "3":
                    self.datos_empresa()
                elif opcion == "4":
                    self.backups()
                elif opcion == "5":
                        self.importar_exportar()
                elif opcion == "6":
                    self.configurar_ruta_exportacion()
                elif opcion == "7":
                    self.configurar_ruta_logo()
                elif opcion == "8":
                    self.actualizar()
                elif opcion == "9":
                    GestionUsuariosModule(self.current_user).menu()
                elif opcion == "10":
                    self.acerca_de()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")

    def configurar_unidades(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📐 Configuración de Unidades[/bold cyan]\n")
    
            unidades = self.config.get_unidades()
    
            # Ordenar siempre alfabéticamente
            unidades = sorted(unidades, key=lambda x: x.lower())
            self.config.set_unidades(unidades)
    
            if not unidades:
                console.print("[yellow]No hay unidades configuradas.[/yellow]\n")
            else:
                tabla = RichTable(box=box.SIMPLE)
                tabla.add_column("N°", style="yellow")
                tabla.add_column("Unidad")
    
                for i, unidad in enumerate(unidades, 1):
                    tabla.add_row(str(i), unidad)
    
                console.print(tabla)
    
            console.print("\n[ 1 ] Agregar unidad")
            console.print("[ 2 ] Editar unidad")
            console.print("[ 3 ] Eliminar unidad")
            console.print("[ 0 ] Volver\n")
    
            opcion = input_prompt("Seleccione una opción")
    
            # ========================
            # AGREGAR
            # ========================
            if opcion == "1":
                nueva_unidad = input_prompt("Ingrese el nombre de la nueva unidad")
    
                if nueva_unidad:
                    nueva_unidad = nueva_unidad.strip()
    
                    if any(u.lower() == nueva_unidad.lower() for u in unidades):
                        console.print(f"[red]La unidad '{nueva_unidad}' ya existe.[/red]")
                    else:
                        unidades.append(nueva_unidad)
                        unidades = sorted(unidades, key=lambda x: x.lower())
                        self.config.set_unidades(unidades)
                        console.print(f"[green]Unidad '{nueva_unidad}' agregada.[/green]")
                else:
                    console.print("[yellow]Nombre de unidad no válido.[/yellow]")
    
                input("Presione Enter...")
    
            # ========================
            # EDITAR
            # ========================
            elif opcion == "2":
                if not unidades:
                    console.print("[red]No hay unidades para editar.[/red]")
                    input("Presione Enter...")
                    continue
    
                num_str = input_prompt("Ingrese el número de la unidad a editar")
    
                if num_str.isdigit():
                    num = int(num_str)
    
                    if 1 <= num <= len(unidades):
                        nombre_actual = unidades[num - 1]
                        nuevo_nombre = input_prompt(f"Nuevo nombre para '{nombre_actual}'")
    
                        if nuevo_nombre:
                            nuevo_nombre = nuevo_nombre.strip()
    
                            if any(
                                u.lower() == nuevo_nombre.lower() and u != nombre_actual
                                for u in unidades
                            ):
                                console.print(f"[red]La unidad '{nuevo_nombre}' ya existe.[/red]")
                            else:
                                unidades[num - 1] = nuevo_nombre
                                unidades = sorted(unidades, key=lambda x: x.lower())
                                self.config.set_unidades(unidades)
                                console.print(
                                    f"[green]Unidad '{nombre_actual}' actualizada a '{nuevo_nombre}'.[/green]"
                                )
                        else:
                            console.print("[yellow]El nombre no puede estar vacío.[/yellow]")
                    else:
                        console.print("[red]Número fuera de rango.[/red]")
                else:
                    console.print("[red]Entrada inválida. Ingrese un número.[/red]")
    
                input("Presione Enter...")
    
            # ========================
            # ELIMINAR
            # ========================
            elif opcion == "3":
                if not unidades:
                    console.print("[red]No hay unidades para eliminar.[/red]")
                    input("Presione Enter...")
                    continue
    
                num_str = input_prompt("Ingrese el número de la unidad a eliminar")
    
                if num_str.isdigit():
                    num = int(num_str)
    
                    if 1 <= num <= len(unidades):
                        unidad_eliminada = unidades.pop(num - 1)
                        self.config.set_unidades(unidades)
                        console.print(
                            f"[green]Unidad '{unidad_eliminada}' eliminada.[/green]"
                        )
                    else:
                        console.print("[red]Número fuera de rango.[/red]")
                else:
                    console.print("[red]Entrada inválida. Ingrese un número.[/red]")
    
                input("Presione Enter...")
    
            # ========================
            # VOLVER
            # ========================
            elif opcion == "0":
                break
    
            else:
                console.print("[red]Opción inválida.[/red]")
                input("Presione Enter...")

    def configurar_moneda(self):
        moneda_actual = self.config.get_moneda()
        moneda = input_prompt(f"Símbolo de moneda (actual: {moneda_actual})")
        if moneda:
            self.config.set_moneda(moneda)
            console.print("[green]Moneda configurada[/green]")
        else:
            console.print("[yellow]No se realizaron cambios[/yellow]")
        input("Enter...")

    def datos_empresa(self):
        empresa_actual = self.config.get_empresa()
        nombre = input_prompt(f"Nombre de la empresa (actual: {empresa_actual.get('nombre', '')})")
        direccion = input_prompt(f"Dirección (actual: {empresa_actual.get('direccion', '')})")
        telefono = input_prompt(f"Teléfono (actual: {empresa_actual.get('telefono', '')})")
        email = input_prompt(f"Email (actual: {empresa_actual.get('email', '')})")
        rfc = input_prompt(f"RFC (Registro Federal de Contribuyentes) (actual: {empresa_actual.get('rfc', '')})")

        # Build the dictionary with new data, keeping old if no new input
        datos_nuevos = {
            "nombre": nombre if nombre else empresa_actual.get('nombre'),
            "direccion": direccion if direccion else empresa_actual.get('direccion'),
            "telefono": telefono if telefono else empresa_actual.get('telefono'),
            "email": email if email else empresa_actual.get('email'),
            "rfc": rfc if rfc else empresa_actual.get('rfc')
        }

        self.config.set_empresa(datos_nuevos)

        console.print("[green]Datos guardados[/green]")
        input("Enter...")

    def importar_exportar(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📂 Importar/Exportar Datos[/bold cyan]\n")

            console.print("[ 1 ] 📥 Importar Productos")
            console.print("[ 2 ] 📤 Exportar Productos (General)")
            console.print("[ 3 ] 📤 Exportar Productos por Proveedor")
            console.print("[ 4 ] 📤 Exportar a PDF")
            console.print("[ 5 ] 🔄 Convertir e Importar Inventario (JSON Externo)")
            console.print("[ 0 ] 🚪 Volver\n")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._importar_productos()
            elif opcion == "2":
                self._exportar_productos_general()
            elif opcion == "3":
                self._exportar_productos_por_proveedor()
            elif opcion == "4":
                self._menu_exportar_a_pdf()
            elif opcion == "5":
                self._convertir_e_importar_inventario_externo()
            elif opcion == "0":
                return
            else:
                console.print("[red]Opción inválida.[/red]")
                input("Presione Enter...")

    def _exportar_productos_general(self):
        productos_repo = ProductosRepository()
        proveedores_repo = ProveedoresRepository()

        try:
            productos = [dict(p) for p in productos_repo.obtener_todos()]
            proveedores = [dict(p) for p in proveedores_repo.obtener_todos()]
        except Exception as e:
            console.print(f"[red]Error al obtener datos de la base de datos: {e}[/red]")
            input("Presione Enter...")
            return

        data = {
            "productos": productos,
            "proveedores": proveedores
        }
        
        # Wrap data with version info
        export_data = {
            "resmil_version": self.CURRENT_VERSION,
            "export_data": data
        }
        
        export_path = self.config.get_ruta_exportaciones()
        if not os.path.exists(export_path):
            os.makedirs(export_path)

        ruta = os.path.join(export_path, "export_resmil_general.json")

        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=4, ensure_ascii=False)
            console.print(f"[green]Datos exportados correctamente en '{ruta}'[/green]")
        except IOError as e:
            console.print(f"[red]Error al escribir el archivo de exportación: {e}[/red]")

        input("Presione Enter...")

    def _exportar_productos_por_proveedor(self):
        proveedores_repo = ProveedoresRepository()
        productos_repo = ProductosRepository()

        proveedores = proveedores_repo.obtener_todos()
        if not proveedores:
            console.print("[yellow]No hay proveedores registrados para exportar productos.[/yellow]")
            input("Presione Enter...")
            return

        tabla_prov = RichTable(box=box.SIMPLE, title="Seleccione un Proveedor")
        tabla_prov.add_column("ID", style="cyan")
        tabla_prov.add_column("Nombre")
        for p in proveedores:
            tabla_prov.add_row(str(p["id"]), p["nombre"])
        console.print(tabla_prov)

        proveedor_id_str = input_prompt("\nID del proveedor para exportar productos")
        if not proveedor_id_str.isdigit():
            console.print("[red]ID de proveedor inválido.[/red]")
            input("Presione Enter...")
            return
        
        proveedor_id = int(proveedor_id_str)
        proveedor = proveedores_repo.obtener_por_id(proveedor_id)

        if not proveedor:
            console.print("[red]Proveedor no encontrado.[/red]")
            input("Presione Enter...")
            return

        productos = productos_repo.obtener_productos_por_proveedor(proveedor_id)

        if not productos:
            console.print(f"[yellow]No hay productos asociados al proveedor '{proveedor['nombre']}'.[/yellow]")
            input("Presione Enter...")
            return

        data = {
            "proveedor": dict(proveedor),
            "productos": [dict(p) for p in productos]
        }
        
        # Wrap data with version info
        export_data = {
            "resmil_version": self.CURRENT_VERSION,
            "export_data": data
        }

        export_path = self.config.get_ruta_exportaciones()
        if not os.path.exists(export_path):
            os.makedirs(export_path)

        ruta = os.path.join(export_path, f"export_resmil_proveedor_{proveedor_id}.json")

        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(export_data, f, indent=4, ensure_ascii=False)
            console.print(f"[green]Productos del proveedor '{proveedor['nombre']}' exportados correctamente en '{ruta}'[/green]")
        except IOError as e:
            console.print(f"[red]Error al escribir el archivo de exportación: {e}[/red]")

        input("Presione Enter...")

    def _importar_productos(self, data_to_import=None):
        productos_repo = ProductosRepository()
        presentaciones_repo = self.presentaciones_repo
        clear()
        show_logo()
        console.print("\n[bold cyan]📥 Importar Productos[/bold cyan]\n")

        if data_to_import:
            data = data_to_import
        else:
            ruta_importacion = input_prompt("Ingrese la ruta completa del archivo JSON a importar")

            if not os.path.exists(ruta_importacion):
                console.print("[red]Error: El archivo especificado no existe.[/red]")
                input("Presione Enter...")
                return

            try:
                with open(ruta_importacion, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except json.JSONDecodeError:
                console.print("[red]Error: El archivo no es un JSON válido.[/red]")
                input("Presione Enter...")
                return
            except Exception as e:
                console.print(f"[red]Error al leer el archivo: {e}[/red]")
                input("Presione Enter...")
                return

        if "productos" not in data or not isinstance(data["productos"], list):
            console.print("[red]Error: El archivo JSON debe contener una clave 'productos' con una lista de productos.[/red]")
            input("Presione Enter...")
            return

        productos_importados_count = 0
        productos_actualizados_count = 0
        presentaciones_importadas_count = 0
        presentaciones_actualizadas_count = 0
        productos_fallidos = []

        for p_data in data["productos"]:
            nombre = p_data.get("nombre")
            descripcion = p_data.get("descripcion")
            unidad_medida = p_data.get("unidad_medida")
            stock_actual = p_data.get("stock_actual", 0)
            stock_minimo = p_data.get("stock_minimo", 0)
            codigo = p_data.get("codigo")
            if codigo == '': # Treat empty string as None for uniqueness
                codigo = None

            if not nombre:
                productos_fallidos.append(f"Producto con nombre incompleto: {p_data}")
                continue

            # Validar duplicados/similares antes de procesar
            decision = self._validar_duplicado_importacion(nombre)
            
            if decision == "SKIP":
                mostrar_info(f"Producto '{nombre}' omitido por el usuario.")
                continue

            code_to_use = codigo
            if code_to_use:
                existing_pres_with_code = presentaciones_repo.obtener_por_codigo(code_to_use)
                if existing_pres_with_code:
                    # Si el código existe pero el nombre NO es el mismo (ya validado antes), omitimos código
                    mostrar_advertencia(f"Código '{code_to_use}' ya existe para otra presentación. El código para '{nombre}' será omitido.")
                    code_to_use = None

            existing_product = productos_repo.obtener_por_nombre(nombre)

            if existing_product:
                # Si llegamos aquí y existe, es porque el usuario eligió UPDATE
                productos_repo.actualizar(existing_product["id"], nombre, descripcion)
                productos_actualizados_count += 1
                
                existing_presentations = presentaciones_repo.obtener_por_producto_id(existing_product["id"])
                if existing_presentations:
                    first_pres = existing_presentations[0]
                    if code_to_use is None or presentaciones_repo.obtener_por_codigo(code_to_use) is None:
                         presentaciones_repo.actualizar(
                            first_pres["id"],
                            first_pres["nombre_presentacion"],
                            unidad_medida,
                            first_pres["cantidad_equivalente"],
                            stock_actual,
                            stock_minimo,
                            code_to_use
                        )
                         presentaciones_actualizadas_count += 1
                    else:
                        mostrar_advertencia(f"Código '{code_to_use}' de '{nombre}' ya existe para otra presentación. El código de la presentación existente no será actualizado.")
                        presentaciones_repo.actualizar(
                            first_pres["id"],
                            first_pres["nombre_presentacion"],
                            unidad_medida,
                            first_pres["cantidad_equivalente"],
                            stock_actual,
                            stock_minimo,
                            first_pres["codigo"]
                        )
                        presentaciones_actualizadas_count += 1

                else:
                    presentaciones_repo.crear(
                        existing_product["id"],
                        "Unidad Base",
                        unidad_medida,
                        1.0,
                        stock_actual,
                        stock_minimo,
                        code_to_use
                    )
                    presentaciones_importadas_count += 1
            else:
                new_product_id = productos_repo.crear(nombre, descripcion)
                productos_importados_count += 1

                presentaciones_repo.crear(
                    new_product_id,
                    "Unidad Base",
                    unidad_medida,
                    1.0,
                    stock_actual,
                    stock_minimo,
                    code_to_use
                )
                presentaciones_importadas_count += 1
        
        console.print(f"\n[green]Resumen de importación:[/green]")
        console.print(f"[green]  - Productos importados: {productos_importados_count}[/green]")
        console.print(f"[green]  - Productos actualizados: {productos_actualizados_count}[/green]")
        console.print(f"[green]  - Presentaciones importadas: {presentaciones_importadas_count}[/green]")
        console.print(f"[green]  - Presentaciones actualizadas: {presentaciones_actualizadas_count}[/green]")

        if productos_fallidos:
            console.print("\n[yellow]⚠️ Productos con errores o datos incompletos:[/yellow]")
            for error in productos_fallidos:
                console.print(f"  - {error}")
        
        input("Presione Enter...")
    def _convertir_e_importar_inventario_externo(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔄 Convertir e Importar Inventario (JSON Externo)[/bold cyan]\n")

        ruta_json_externo = input_prompt("Ingrese la ruta completa del archivo JSON externo a convertir e importar")

        if not os.path.exists(ruta_json_externo):
            console.print("[red]Error: El archivo especificado no existe.[/red]")
            input("Presione Enter...")
            return

        try:
            with open(ruta_json_externo, "r", encoding="utf-8") as f:
                external_data = json.load(f)
        except json.JSONDecodeError:
            console.print("[red]Error: El archivo no es un JSON válido.[/red]")
            input("Presione Enter...")
            return
        except Exception as e:
            console.print(f"[red]Error al leer el archivo: {e}[/red]")
            input("Presione Enter...")
            return

        resmil_products = []
        conversion_errors = []

        for product_entry in external_data:
            if not isinstance(product_entry, dict):
                conversion_errors.append(f"Entrada de inventario inesperada (no es un objeto): {product_entry}. Omitida.")
                continue

            # Assuming 'nombre' is the key for product name in each product_entry
            if "nombre" not in product_entry:
                conversion_errors.append(f"Entrada de producto sin clave 'nombre'. Omitida: {product_entry}.")
                continue
            
            product_name = product_entry["nombre"].strip()
            product_data = product_entry # The whole dictionary is the product data
            
            product_handled = False

            # SCENARIO 1: Product has 'presentaciones'
            if "presentaciones" in product_data and isinstance(product_data["presentaciones"], list):
                if not product_data["presentaciones"]:
                    conversion_errors.append(f"Producto '{product_name}' sin presentaciones válidas. Omitido.")
                    product_handled = True # Corrected
                else:
                    for presentation in product_data["presentaciones"]:
                        if not all(k in presentation for k in ["nombre", "cantidad", "unidad"]):
                            conversion_errors.append(f"Presentación incompleta para '{product_name}' ('{presentation.get('nombre', 'N/A')}'). Omitida.")
                            continue
                        
                        try:
                            cantidad = float(presentation["cantidad"])
                        except (ValueError, TypeError):
                            conversion_errors.append(f"Cantidad inválida para '{product_name}' ('{presentation.get('nombre', 'N/A')}'). Usando 0 como stock.")
                            cantidad = 0.0
                        
                        resmil_product = {
                            "nombre": f"{product_name} ({presentation['nombre']})",
                            "unidad_medida": presentation["unidad"],
                            "stock_actual": cantidad,
                            "stock_minimo": 0,
                            "codigo": product_data.get("codigo_barras", "")
                        }
                        resmil_products.append(resmil_product)
                product_handled = True # Corrected

            # SCENARIO 2: Product has direct 'unidad' (and optionally 'cantidad')
            # This block is only reached if SCENARIO 1 was NOT met
            if not product_handled and "unidad" in product_data:
                cantidad = 0.0
                if "cantidad" in product_data:
                    try:
                        cantidad = float(product_data["cantidad"])
                    except (ValueError, TypeError):
                        conversion_errors.append(f"Cantidad inválida para producto '{product_name}'. Usando 0 como stock.")
                else:
                    conversion_errors.append(f"Producto '{product_name}': Falta la clave 'cantidad'. Usando 0 como stock.")

                resmil_product = {
                    "nombre": product_name,
                    "unidad_medida": product_data["unidad"],
                    "stock_actual": cantidad,
                    "stock_minimo": 0,
                    "codigo": product_data.get("codigo_barras", "")
                }
                resmil_products.append(resmil_product)
                product_handled = True
            
            # SCENARIO 3: Product data is empty or very minimal (e.g. just a name, or empty dict)
            # This block is only reached if SCENARIO 1 and 2 were NOT met
            if not product_handled and (not product_data or (len(product_data) == 1 and "codigo_barras" in product_data)): # Handle empty dict or only codigo_barras
                conversion_errors.append(f"Producto '{product_name}': Datos insuficientes. Importado con stock 0 y unidad 'N/A'.")
                resmil_product = {
                    "nombre": product_name,
                    "unidad_medida": "N/A", # Default unit
                    "stock_actual": 0.0,
                    "stock_minimo": 0,
                    "codigo": product_data.get("codigo_barras", "")
                }
                resmil_products.append(resmil_product)
                product_handled = True
            
            # SCENARIO 4: Truly Unrecognized format - if neither of the above handled it
            if not product_handled:
                conversion_errors.append(f"Producto '{product_name}': Formato no reconocido o incompleto. Faltan 'presentaciones' o 'unidad'. Datos: {product_data}. Omitido.")

        if not resmil_products:
            console.print("[red]No se pudieron convertir productos válidos desde el archivo externo.[/red]")
            if conversion_errors:
                console.print("\n[yellow]⚠️ Errores durante la conversión:[/yellow]")
                for err in conversion_errors:
                    console.print(f"  - {err}")
            input("Presione Enter...")
            return
        
        console.print(f"\n[green]Conversión completada. Se prepararon {len(resmil_products)} productos para importar.[/green]")

        # Now call the internal _importar_productos with the converted data
        # We need to pass a dictionary with a "productos" key as _importar_productos expects it.
        self._importar_productos(data_to_import={"productos": resmil_products})

        if conversion_errors:
            console.print("\n[yellow]⚠️ Se encontraron errores durante la conversión de algunos productos:[/yellow]")
            for err in conversion_errors:
                console.print(f"  - {err}")
        
        input("Presione Enter...")

    def _menu_exportar_a_pdf(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📄 Exportar a PDF[/bold cyan]\n")

            console.print("[ 1 ] 📝 Recetas")
            console.print("[ 2 ] 📦 Inventario General")
            console.print("[ 3 ] 🚚 Inventario por Proveedor")
            console.print("[ 4 ] 🛒 Compras")
            console.print("[ 0 ] 🚪 Volver\n")

            opcion = input_prompt("Seleccione el tipo de datos a exportar")

            if opcion == "1":
                self._exportar_a_pdf("recetas")
            elif opcion == "2":
                self._exportar_a_pdf("inventario_general")
            elif opcion == "3":
                # Supplier selection logic moved here
                proveedores = self.proveedores_repo.obtener_todos()
                if not proveedores:
                    mostrar_advertencia("No hay proveedores registrados para exportar inventario.")
                    input("Presione Enter...")
                    continue

                table_prov = RichTable(box=box.SIMPLE, title="Seleccione un Proveedor")
                table_prov.add_column("ID", style="cyan")
                table_prov.add_column("Nombre")
                for p in proveedores:
                    table_prov.add_row(str(p["id"]), p["nombre"])
                console.print(table_prov)

                proveedor_id_str = input_prompt("\nID del proveedor para exportar inventario")
                if not proveedor_id_str.isdigit():
                    mostrar_error("ID de proveedor inválido.")
                    input("Presione Enter...")
                    continue
                
                proveedor_id = int(proveedor_id_str)
                selected_proveedor = self.proveedores_repo.obtener_por_id(proveedor_id)

                if not selected_proveedor:
                    mostrar_error("Proveedor no encontrado.")
                    input("Presione Enter...")
                    continue

                self._exportar_a_pdf("inventario_proveedor", proveedor_id=proveedor_id) # Pass proveedor_id

            elif opcion == "4":
                self._exportar_a_pdf("compras")
            elif opcion == "0":
                return
            else:
                console.print("[red]Opción inválida.[/red]")
                input("Presione Enter...")

    def _exportar_a_pdf(self, data_type, proveedor_id=None):
        export_path = self.config.get_ruta_exportaciones()
        if not export_path:
            mostrar_error("Ruta de exportación no configurada. Por favor, configurela en 'Configurar Ruta de Exportación'.")
            input("Presione Enter...")
            return

        if not os.path.exists(export_path):
            try:
                os.makedirs(export_path)
            except OSError as e:
                mostrar_error(f"No se pudo crear la carpeta de exportación '{export_path}': {e}")
                input("Presione Enter...")
                return

        # Sanitize data_type for filename
        clean_data_type = data_type.replace(" ", "_").lower()
        filename = os.path.join(export_path, f"export_{clean_data_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}.pdf")

        styles = getSampleStyleSheet()
        story = []
        doc = SimpleDocTemplate(filename, pagesize=A4, rightMargin=cm, leftMargin=cm, topMargin=2.5*cm, bottomMargin=2.5*cm)

        empresa_info = self.config.get_empresa()
        logo_path = self.config.get_logo_path()
        
        # Define header and footer
        def _header_footer(canvas_obj, doc_obj):
            canvas_obj.saveState()
            
            # Header
            canvas_obj.setFont('Helvetica-Bold', 10)
            if logo_path and os.path.exists(logo_path):
                try:
                    # Adjust image size and position as needed
                    img_width = 1.5 * cm
                    img_height = 1.5 * cm
                    canvas_obj.drawImage(logo_path, cm, A4[1] - (cm + img_height), width=img_width, height=img_height, preserveAspectRatio=True, mask='auto')
                except Exception as e:
                    mostrar_advertencia(f"No se pudo cargar el logo: {e}. Continuando sin logo.")

            header_text = []
            if empresa_info.get("nombre"):
                header_text.append(empresa_info["nombre"])
            if empresa_info.get("direccion"):
                header_text.append(empresa_info["direccion"])
            if empresa_info.get("telefono"):
                header_text.append(f"Tel: {empresa_info['telefono']}")
            if empresa_info.get("rfc"):
                header_text.append(f"RFC: {empresa_info['rfc']}")
            
            y_pos_header = A4[1] - cm - (0.5 * cm if logo_path and os.path.exists(logo_path) else 0) # Adjust if logo is present
            
            for i, line in enumerate(header_text):
                canvas_obj.drawString(3*cm, y_pos_header - (i * 0.5 * cm), line)

            # Footer
            canvas_obj.setFont('Helvetica', 8)
            canvas_obj.drawString(cm, cm, f"Página {doc_obj.page}")
            
            # Obtener datos del usuario para el pie de página
            import auth
            user_display = self.current_user['username']
            user_info = auth.get_user_by_username(self.current_user['username'])
            if user_info and user_info.get("nombre_personal"):
                cargo_prefix = f"{user_info.get('cargo')} " if user_info.get('cargo') else ""
                user_display = f"{cargo_prefix}{user_info.get('nombre_personal')}"

            # Add version and user info to the footer
            footer_text = f"Generado por: {user_display} | {datetime.now().strftime('%Y-%m-%d %H:%M')} | RESmil v{self.CURRENT_VERSION}"
            canvas_obj.drawString(A4[0] - (len(footer_text) * 0.13 * cm) - cm, cm, footer_text)
            
            canvas_obj.restoreState()

        title_text = ""
        headers = []
        data = []

        try:
            match data_type:
                case "recetas":
                    title_text = "Listado de Recetas"
                    # Define headers
                    headers = ["Nombre", "Descripción", "Costo", "Rendimiento"] # Removed "ID"
                    recetas = self.recetas_repo.obtener_todos()
                    for r in recetas:
                        data.append([r["nombre"], r["descripcion"], f"{self.config.get_moneda()} {r['costo_total']:.2f}", r["rendimiento"]])
                    product_column_index = headers.index("Nombre") if "Nombre" in headers else -1
                
                case "inventario_general":
                    title_text = "Inventario General de Productos"
                    headers = ["Producto", "Presentación", "Unidad", "Stock Actual"] # Removed "ID Prod", "Stock Mínimo", "Código"
                    productos = self.productos_repo.obtener_todos()
                    for p in productos:
                        presentations = self.presentaciones_repo.obtener_por_producto_id(p["id"])
                        if presentations:
                            for pres in presentations:
                                data.append([
                                    p["nombre"],
                                    pres["nombre_presentacion"],
                                    pres["unidad_medida"],
                                    str(pres["stock_actual"])
                                ])
                        else:
                            # If a product has no presentations, still list it
                            data.append([
                                p["nombre"],
                                "N/A", # No presentation
                                "N/A", # No unit
                                "0"    # Stock actual
                            ])
                    product_column_index = headers.index("Producto") if "Producto" in headers else -1

                case "inventario_proveedor":
                    if proveedor_id is None:
                        mostrar_error("Error interno: ID de proveedor no proporcionado para la exportación.")
                        input("Presione Enter...")
                        return

                    selected_proveedor = self.proveedores_repo.obtener_por_id(proveedor_id)
                    if not selected_proveedor:
                        mostrar_error(f"Proveedor con ID {proveedor_id} no encontrado.")
                        input("Presione Enter...")
                        return
                    
                    title_text = f"Inventario por Proveedor: {selected_proveedor['nombre']}"
                    headers = ["Producto", "Presentación", "Unidad", "Stock Actual"]
                    
                    productos_by_supplier = self.productos_repo.obtener_productos_por_proveedor(proveedor_id)
                    
                    for p in productos_by_supplier:
                        presentations = self.presentaciones_repo.obtener_por_producto_id(p["id"])
                        if presentations:
                            for pres in presentations:
                                # Filtrar: solo añadir si esta presentación está vinculada a este proveedor
                                provs_pres = self.rel_repo.obtener_proveedores(pres["id"])
                                if any(pr["id"] == proveedor_id for pr in provs_pres):
                                    data.append([
                                        p["nombre"],
                                        pres["nombre_presentacion"],
                                        pres["unidad_medida"],
                                        str(pres["stock_actual"])
                                    ])
                    product_column_index = headers.index("Producto") if "Producto" in headers else -1                
                case "compras":
                    title_text = "Listado de Compras"
                    headers = ["Fecha", "Proveedor", "Producto", "Presentación", "Cantidad", "Costo Unitario", "Costo Total"] # Removed "ID"
                    compras = self.compras_repo.obtener_todos() 
                    for c in compras:
                        proveedor_nombre = self.proveedores_repo.obtener_por_id(c['proveedor_id'])['nombre'] if c.get('proveedor_id') else 'N/A'
                        producto_nombre = self.productos_repo.obtener_por_id(c['producto_id'])['nombre'] if c.get('producto_id') else 'N/A'
                        presentacion_nombre = self.presentaciones_repo.obtener_por_id(c['presentacion_id'])['nombre_presentacion'] if c.get('presentacion_id') else 'N/A'
                        
                        data.append([
                            c["fecha_compra"],
                            proveedor_nombre,
                            producto_nombre,
                            presentacion_nombre,
                            str(c["cantidad"]),
                            f"{self.config.get_moneda()} {c['costo_unitario']:.2f}",
                            f"{self.config.get_moneda()} {c['costo_total']:.2f}"
                        ])
                    product_column_index = headers.index("Producto") if "Producto" in headers else -1

                case _:
                    mostrar_error(f"Tipo de exportación desconocido: {data_type}")
                    input("Presione Enter...")
                    return

            if not data:
                mostrar_advertencia(f"No hay datos para exportar en '{title_text}'.")
                input("Presione Enter...")
                return

            title_style = styles['h2']
            title_style.alignment = TA_RIGHT
            story.append(Paragraph(title_text, title_style))
            story.append(Spacer(1, 0.5 * cm))

            # Add headers to data for the table
            table_data = [headers] + data
            
            # Calculate column widths dynamically
            available_width = A4[0] - 2 * cm  # Total page width minus margins
            col_widths = []
            if product_column_index != -1 and len(headers) > 1:
                # Assign 35% of available width to the 'Producto' column (or 'Nombre' for recetas)
                product_width = available_width * 0.35
                remaining_width = available_width - product_width
                # Distribute remaining width among other columns
                other_cols_count = len(headers) - 1
                if other_cols_count > 0:
                    width_per_other_col = remaining_width / other_cols_count
                else:
                    width_per_other_col = 0 # Should not happen if headers > 1

                for i in range(len(headers)):
                    if i == product_column_index:
                        col_widths.append(product_width)
                    else:
                        col_widths.append(width_per_other_col)
            else:
                # Default to even distribution if no specific 'Producto' column or only one column
                col_widths = [available_width / len(headers)] * len(headers)

            table = ReportLabTable(table_data, colWidths=col_widths)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'), # Changed to LEFT for data readability
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'), # Keep header centered
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('WORDWRAP', (product_column_index, 1), (product_column_index, -1), True) # Enable word wrap for product/nombre column
            ]))
            story.append(table)

            doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
            mostrar_exito(f"PDF de '{title_text}' generado exitosamente en '{filename}'")

        except Exception as e:
            mostrar_error(f"Error al generar el PDF de {title_text}: {e}")
        
        input("Presione Enter...")



    def configurar_ruta_exportacion(self):
        ruta = input_prompt("Ruta donde se guardarán los PDF")
        self.config.set_ruta_exportaciones(ruta)
        console.print("[green]Ruta configurada[/green]")
        input("Enter...")

    def configurar_ruta_logo(self):
        ruta_actual = self.config.get_logo_path()
        ruta = input_prompt(f"Ruta completa al archivo del logo (actual: {ruta_actual if ruta_actual else 'No configurado'})")
        if ruta:
            if os.path.exists(ruta) and os.path.isfile(ruta):
                self.config.set_logo_path(ruta)
                console.print("[green]Ruta del logo configurada correctamente.[/green]")
            else:
                console.print("[red]Error: La ruta especificada no es un archivo válido o no existe.[/red]")
        else:
            console.print("[yellow]No se realizaron cambios en la ruta del logo.[/yellow]")
        input("Enter...")



    def actualizar(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔄 Actualizar Programa[/bold cyan]\n")

        update_source_path = self.config.get_update_source_path()
        if not update_source_path:
            mostrar_error("Ruta de actualización no configurada. Por favor, configurela en el menú de Configuración.")
            input("Presione Enter...")
            return

        remote_update_info = None
        try:
            if update_source_path.startswith("http://") or update_source_path.startswith("https://"):
                console.print(f"Buscando actualizaciones en [blue]{update_source_path}[/blue]...")
                response = requests.get(update_source_path)
                response.raise_for_status() # Raise an exception for HTTP errors
                remote_update_info = response.json()
            else:
                # Assume local file path
                console.print(f"Buscando actualizaciones en [blue]{update_source_path}[/blue]...")
                with open(update_source_path, 'r', encoding='utf-8') as f:
                    remote_update_info = json.load(f)
        except requests.exceptions.RequestException as e:
            mostrar_error(f"Error de red al buscar actualizaciones: {e}")
            input("Presione Enter...")
            return
        except FileNotFoundError:
            mostrar_error(f"Error: No se encontró el archivo de actualización en '{update_source_path}'.")
            input("Presione Enter...")
            return
        except json.JSONDecodeError:
            mostrar_error(f"Error: El archivo de actualización en '{update_source_path}' no es un JSON válido.")
            input("Presione Enter...")
            return
        except Exception as e:
            mostrar_error(f"Error inesperado al obtener información de actualización: {e}")
            input("Presione Enter...")
            return

        if not remote_update_info:
            mostrar_error("No se pudo obtener información de actualización.")
            input("Presione Enter...")
            return

        try:
            latest_version_str = remote_update_info.get("latest_version")
            changelog = remote_update_info.get("changelog", [])
            download_url = remote_update_info.get("download_url")

            if not all([latest_version_str, download_url]):
                mostrar_error("La información de actualización remota está incompleta (falta versión o URL de descarga).")
                input("Presione Enter...")
                return

            current_version = Version(self.CURRENT_VERSION)
            latest_version = Version(latest_version_str)

            if latest_version > current_version:
                console.print(f"\n[bold green]¡Nueva versión disponible![/bold green]")
                console.print(f"  Versión actual: [yellow]{current_version}[/yellow]")
                console.print(f"  Nueva versión: [green]{latest_version}[/green]\n")

                if changelog:
                    console.print("[bold]Registro de Cambios:[/bold]")
                    if isinstance(changelog, list):
                        for item in changelog:
                            console.print(f"  - {item}")
                    else:
                        console.print(f"  {changelog}")
                    console.print("\n")

                confirm = input_prompt("¿Desea descargar e instalar la nueva versión? (s/n)").lower()
                if confirm == "s":
                    console.print(f"Descargando actualización desde [blue]{download_url}[/blue]...")
                    
                    try:
                        # Determine temporary download path
                        temp_dir = os.path.join(os.getcwd(), ".gemini", "tmp") # Use a temporary directory within the project
                        os.makedirs(temp_dir, exist_ok=True)
                        
                        # Extract filename from URL
                        filename = download_url.split('/')[-1]
                        if not filename or '.' not in filename: # Simple check to ensure it looks like a file
                            filename = "update_resmil.zip" # Fallback filename

                        download_path = os.path.join(temp_dir, filename)

                        with requests.get(download_url, stream=True) as r:
                            r.raise_for_status()
                            with open(download_path, 'wb') as f:
                                for chunk in r.iter_content(chunk_size=8192):
                                    f.write(chunk)
                        
                        mostrar_exito(f"Actualización descargada en: [green]{download_path}[/green]")
                        console.print("\n[bold yellow]Por favor, cierre la aplicación y ejecute el archivo descargado para completar la actualización.[/bold yellow]")
                        console.print("[bold red]La aplicación se cerrará automáticamente.[/bold red]")
                        input("Presione Enter para salir...")
                        sys.exit(0) # Exit cleanly
                        
                    except requests.exceptions.RequestException as e:
                        mostrar_error(f"Error al descargar la actualización: {e}")
                    except IOError as e:
                        mostrar_error(f"Error al guardar el archivo de actualización: {e}")
                    except Exception as e:
                        mostrar_error(f"Error inesperado durante la descarga: {e}")
                else:
                    mostrar_advertencia("Actualización cancelada.")
            else:
                mostrar_info("Ya tienes la última versión de RESmil.")

        except KeyError as e:
            mostrar_error(f"La información de actualización remota está incompleta (falta clave: {e}).")
        except ValueError as e:
            mostrar_error(f"Error de formato de versión en la información de actualización: {e}")
        except Exception as e:
            mostrar_error(f"Error inesperado al procesar la actualización: {e}")

        input("Presione Enter...")

    def acerca_de(self):
        clear()
        console.print("[bold cyan]RESmil[/bold cyan]")
        console.print("Sistema profesional de gestión de restaurante")
        console.print("Desarrollado para operación real en cocina.")
        console.print("\nGracias por utilizar RESmil.")
        console.print("Contacto: t.me/miluxmil\n")
        input("Enter...")

    @owner_required # Apply owner_required decorator
    def _configurar_ruta_actualizacion(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔗 Configurar Ruta de Actualización[/bold cyan]\n")
        
        ruta_actual = self.config.get_update_source_path()
        console.print(f"Ruta/URL de actualización actual: [yellow]{ruta_actual if ruta_actual else 'No configurada'}[/yellow]\n")
        
        nueva_ruta = input_prompt("Ingrese la nueva ruta o URL para buscar actualizaciones (ej: 'https://example.com/updates/' o '/ruta/local/updates')")
        
        if nueva_ruta:
            self.config.set_update_source_path(nueva_ruta)
            mostrar_exito(f"Ruta de actualización configurada a: '{nueva_ruta}'")
        else:
            mostrar_advertencia("No se realizó ningún cambio en la ruta de actualización.")
        input("Presione Enter...")

    def configurar_periodo_horarios(self):
        from datetime import datetime # Import datetime here
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]🗓️ Configurar Periodo de Horarios[/bold cyan]\n")

            current_period_type = self.config.get_schedule_period_type()
            current_start_date = self.config.get_custom_schedule_start_date()
            current_end_date = self.config.get_custom_schedule_end_date()

            periodos_legibles = {
                "fixed_7_days": "Periodo fijo de 7 días",
                "fixed_14_days": "Periodo fijo de 14 días",
                "custom_range": "Rango de fechas personalizado"
            }
            
            periodo_mostrar = periodos_legibles.get(current_period_type, current_period_type)
            
            console.print(f"Tipo de periodo actual: [yellow]{periodo_mostrar}[/yellow]")
            if current_period_type == "custom_range":
                console.print(f"  Fecha inicio personalizada: [yellow]{current_start_date or 'N/A'}[/yellow]")
                console.print(f"  Fecha fin personalizada: [yellow]{current_end_date or 'N/A'}[/yellow]")
            console.print("\n")

            console.print("[ 1 ] 🗓️  Periodo fijo de 7 días (a partir de mañna)")
            console.print("[ 2 ] 🗓️  Periodo fijo de 14 días (a partir de mañana)")
            console.print("[ 3 ] 📅  Rango de fechas personalizado")
            console.print("[ 0 ] 🚪 Volver\n")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self.config.set_schedule_period_type("fixed_7_days")
                mostrar_exito("Periodo configurado a 7 días fijos.")
            elif opcion == "2":
                self.config.set_schedule_period_type("fixed_14_days")
                mostrar_exito("Periodo configurado a 14 días fijos.")
            elif opcion == "3":
                while True:
                    start_date_str = input_prompt("Ingrese fecha de inicio (YYYY-MM-DD)")
                    end_date_str = input_prompt("Ingrese fecha de fin (YYYY-MM-DD)")
                    try:
                        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
                        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
                        if start_date > end_date:
                            mostrar_error("La fecha de inicio no puede ser posterior a la fecha de fin.")
                            continue
                        self.config.set_schedule_period_type("custom_range")
                        self.config.set_custom_schedule_start_date(start_date_str)
                        self.config.set_custom_schedule_end_date(end_date_str)
                        mostrar_exito(f"Periodo configurado a rango personalizado: {start_date_str} al {end_date_str}.")
                        break
                    except ValueError:
                        mostrar_error("Formato de fecha inválido. Use YYYY-MM-DD.")
            elif opcion == "0":
                break
            else:
                mostrar_error("Opción inválida.")
            input("Presione Enter...")

    # =============================
    # GESTIONAR COPIAS DE SEGURIDAD
    # =============================
    def backups(self):
        import os
        import shutil
        from datetime import datetime

        db_path = os.path.join("data", "resmil.db")
        backup_dir = "backups"

        os.makedirs(backup_dir, exist_ok=True)

        while True:
            clear()
            console.print("[bold cyan]🗄️ Gestión de Copias de Seguridad[/bold cyan]\n")

            console.print("[ 1 ] Crear copia de seguridad")
            console.print("[ 2 ] Restaurar copia existente")
            console.print("[ 0 ] Volver\n")

            opcion = input_prompt("Seleccione una opción")

            # =============================
            # CREAR BACKUP
            # =============================
            if opcion == "1":
                if not os.path.exists(db_path):
                    console.print("[red]Base de datos no encontrada[/red]")
                    input("Enter...")
                    continue

                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"backup_{timestamp}.db"
                destino = os.path.join(backup_dir, backup_name)

                shutil.copy2(db_path, destino)

                console.print(f"[green]Backup creado: {backup_name}[/green]")
                input("Enter...")

            # =============================
            # RESTAURAR BACKUP
            # =============================
            elif opcion == "2":
                backups = [f for f in os.listdir(backup_dir) if f.endswith(".db")]

                if not backups:
                    console.print("[yellow]No hay copias disponibles[/yellow]")
                    input("Enter...")
                    continue

                console.print("\nBackups disponibles:\n")

                for i, b in enumerate(backups, start=1):
                    console.print(f"{i}. {b}")

                seleccion = input_prompt("\nSeleccione número de backup")

                if not seleccion.isdigit():
                    console.print("[red]Selección inválida[/red]")
                    input("Enter...")
                    continue

                index = int(seleccion) - 1

                if index < 0 or index >= len(backups):
                    console.print("[red]Selección fuera de rango[/red]")
                    input("Enter...")
                    continue

                backup_seleccionado = backups[index]
                ruta_backup = os.path.join(backup_dir, backup_seleccionado)

                confirm = input_prompt(
                    f"⚠️ Esto reemplazará la base actual. ¿Continuar? (s/n)"
                ).lower()

                if confirm != "s":
                    console.print("[yellow]Restauración cancelada[/yellow]")
                    input("Enter...")
                    continue

                shutil.copy2(ruta_backup, db_path)

                console.print("[green]Base de datos restaurada correctamente[/green]")
                console.print("[bold red]Reinicie el programa para aplicar cambios[/bold red]")
                input("Enter...")
                return

            elif opcion == "0":
                return
