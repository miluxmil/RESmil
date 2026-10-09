# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from core.navigation import input_prompt, BackException, MainMenuException # Import input_prompt
from rich.table import Table # Import Table
from rich.panel import Panel # Import Panel
from rich.prompt import Prompt
from rich import box # Import box
from rich.console import Console

from core.ui import (
    clear,
    show_logo,
    opcion_menu,
    opcion_salida,
    msg_success,
    msg_error,
    msg_warning,
    pause
)

from core.repositories.proveedores_repo import ProveedoresRepository
from core.privileges import admin_required, role_required # Import decorators

console = Console()


class ProveedoresModule:

    def __init__(self, current_user):
        self.repo = ProveedoresRepository()
        self.current_user = current_user # Store current user
    
    @staticmethod
    def seleccionar_proveedor():
        proveedores_repo = ProveedoresRepository()
        proveedores = proveedores_repo.obtener_todos()

        if not proveedores:
            msg_warning("No hay proveedores registrados.")
            pause()
            return None

        clear()
        show_logo()
        console.print("\n[bold cyan]Seleccionar Proveedor[/bold cyan]\n")

        table = Table(title="Proveedores Disponibles", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan")
        table.add_column("Nombre", style="green")
        table.add_column("Teléfono", style="white")
        for p in proveedores:
            table.add_row(str(p["id"]), p["nombre"], p["telefono"])
        console.print(table)

        proveedor_id_str = input_prompt("Ingrese el ID del proveedor (0 para cancelar)")
        if proveedor_id_str == "0":
            return None
        if not proveedor_id_str.isdigit():
            msg_error("ID inválido.")
            pause()
            return None
        
        proveedor_id = int(proveedor_id_str)
        proveedor = proveedores_repo.obtener_por_id(proveedor_id)

        if not proveedor:
            msg_error("Proveedor no encontrado.")
            pause()
            return None
        
        return proveedor

    # =============================
    # MENÚ PRINCIPAL DEL MÓDULO
    # =============================
    def menu(self):
        while True:
            clear()
            show_logo()

            print()
            console.print("[yellow][ 1 ][/yellow] [white]Ver proveedores[/white]")
            console.print("[yellow][ 2 ][/yellow] [white]Registrar proveedor[/white]")
            console.print("[yellow][ 3 ][/yellow] [white]Editar proveedor[/white]")
            console.print("[yellow][ 4 ][/yellow] [white]Eliminar proveedor[/white]")
            console.print("[yellow][ b ][/yellow] [white]Volver[/white]")

            print()
            opcion = Prompt.ask("Seleccione una opción").strip().lower()

            if opcion == "1":
                self.ver()
            elif opcion == "2":
                self.registrar()
            elif opcion == "3":
                self.editar()
            elif opcion == "4":
                self.eliminar()
            elif opcion == "b":
                return
            elif opcion == "mi":
                return "main"
            else:
                msg_error("Opción inválida")
                pause()

    # =============================
    # VER PROVEEDORES
    # =============================
    def ver(self):
        clear()
        proveedores = self.repo.obtener_todos()

        table = Table(title="Lista de Proveedores", box=box.ROUNDED)
        table.add_column("ID", style="cyan", justify="center")
        table.add_column("Nombre", style="green")
        table.add_column("Teléfono", style="white")
        table.add_column("Dirección", style="white")
        table.add_column("Email", style="magenta")
        table.add_column("Fecha Registro", style="yellow")

        for p in proveedores:
            table.add_row(
                str(p["id"]),
                p["nombre"],
                p["telefono"],
                p["direccion"] or "-",
                p["email"] or "-",
                p["fecha_registro"]
            )

        console.print(table)
        pause()

    # =============================
    # REGISTRAR
    # =============================
    @admin_required
    def registrar(self):
        try:
            while True:
                clear()
                console.print("[bold green]Registrar nuevo proveedor[/bold green]\n")
                console.print("[dim]Escriba 'b' para volver o 'mi' para menú principal[/dim]\n")

                nombre = input_prompt("Nombre")
                telefono = input_prompt("Teléfono (obligatorio)")

                if not nombre or not telefono:
                    msg_error("Nombre y teléfono son obligatorios")
                    pause()
                    continue

                direccion = input_prompt("Dirección", default="")
                email = input_prompt("Email", default="")

                self.repo.crear(nombre, telefono, direccion, email)

                msg_success("Proveedor registrado correctamente")
                pause()
                return

        except BackException:
            return
        except MainMenuException:
            return "main"

    # =============================
    # EDITAR
    # =============================
    @admin_required
    def editar(self):
        try:
            while True:
                clear()
                console.print("[bold green]Editar proveedor[/bold green]\n")
                console.print("[dim]Escriba 'b' para volver o 'mi' para menú principal[/dim]\n")

                proveedores = self.repo.obtener_todos()

                if not proveedores:
                    msg_warning("No hay proveedores registrados")
                    pause()
                    return

                table = Table(title="Proveedores disponibles", box=box.ROUNDED)
                table.add_column("ID", style="cyan", justify="center")
                table.add_column("Nombre", style="green")
                table.add_column("Teléfono", style="white")

                for p in proveedores:
                    table.add_row(str(p["id"]), p["nombre"], p["telefono"])

                console.print(table)
                console.print()

                proveedor_id = input_prompt("Ingrese ID del proveedor a editar")

                if not proveedor_id.isdigit():
                    msg_error("ID inválido")
                    pause()
                    continue

                proveedor_id = int(proveedor_id)
                proveedor = self.repo.obtener_por_id(proveedor_id)

                if not proveedor:
                    msg_error("Proveedor no encontrado")
                    pause()
                    continue

                nombre = input_prompt("Nombre", default=proveedor["nombre"])
                telefono = input_prompt("Teléfono", default=proveedor["telefono"])
                direccion = input_prompt("Dirección", default=proveedor["direccion"] or "")
                email = input_prompt("Email", default=proveedor["email"] or "")

                if not nombre or not telefono:
                    msg_error("Nombre y teléfono no pueden quedar vacíos")
                    pause()
                    continue

                self.repo.actualizar(proveedor_id, nombre, telefono, direccion, email)

                msg_success("Proveedor actualizado correctamente")
                pause()
                return

        except BackException:
            return
        except MainMenuException:
            return "main"

    # =============================
    # ELIMINAR
    # =============================
    @admin_required
    def eliminar(self):
        try:
            while True:
                clear()
                console.print("[bold red]Eliminar proveedor[/bold red]\n")
                console.print("[dim]Escriba 'b' para volver o 'mi' para menú principal[/dim]\n")

                proveedores = self.repo.obtener_todos()

                if not proveedores:
                    msg_warning("No hay proveedores registrados")
                    pause()
                    return

                table = Table(title="Proveedores disponibles", box=box.ROUNDED)
                table.add_column("ID", style="cyan", justify="center")
                table.add_column("Nombre", style="green")
                table.add_column("Teléfono", style="white")

                for p in proveedores:
                    table.add_row(str(p["id"]), p["nombre"], p["telefono"])

                console.print(table)
                console.print()

                proveedor_id = input_prompt("Ingrese ID del proveedor a eliminar")

                if not proveedor_id.isdigit():
                    msg_error("ID inválido")
                    pause()
                    continue

                proveedor_id = int(proveedor_id)
                proveedor = self.repo.obtener_por_id(proveedor_id)

                if not proveedor:
                    msg_error("Proveedor no encontrado")
                    pause()
                    continue

                confirmacion = input_prompt(
                    f"¿Eliminar proveedor '{proveedor['nombre']}'? (s/n)"
                ).lower()

                if confirmacion == "s":
                    # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
                    import auth
                    if auth.solicitar_confirmacion_password(self.current_user):
                        self.repo.eliminar(proveedor_id)
                        msg_success("Proveedor eliminado correctamente")
                    else:
                        msg_warning("Eliminación cancelada: Verificación de identidad fallida")
                else:
                    msg_warning("Operación cancelada")

                pause()
                return

        except BackException:
            return
        except MainMenuException:
            return "main"

