# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console
from datetime import datetime, timedelta # Add timedelta
import calendar

# Define Spanish day names for schedules
DIAS_SEMANA_ES = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.personal_repo import PersonalRepository
from core.privileges import admin_required, role_required # Import decorators
from modules.horarios import HorariosModule # Import HorariosModule

console = Console()

class PersonalModule:
    def __init__(self, current_user):
        self.personal_repo = PersonalRepository()
        self.current_user = current_user # Store current user


    def menu(self):
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones permitidas:
        # 1: Agregar, 2: Editar, 3: Eliminar, 4: Ver, 5: Horarios, 0: Volver
        ACCESOS = {
            'owner': ["1", "2", "3", "4", "5", "0"],
            'admin': ["1", "2", "3", "4", "5", "0"],
            'comun': ["4", "5", "0"] # Solo consulta
        }
        
        mis_opciones = ACCESOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]👥 Gestión de Personal[/bold cyan] - Rol: [bold white]{role.upper()}[/bold white]\n")

            if "1" in mis_opciones: opcion_menu([1], "Agregar Trabajador")
            if "2" in mis_opciones: opcion_menu([2], "Editar Trabajador")
            if "3" in mis_opciones: opcion_menu([3], "Eliminar Trabajador")
            if "4" in mis_opciones: opcion_menu([4], "Ver Listado de Trabajadores")
            if "5" in mis_opciones: opcion_menu([5], "Consultar Horarios y Descansos")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            try:
                # Validar si la opción elegida está permitida para el rol actual
                if opcion != "0" and opcion not in mis_opciones:
                    mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no tiene permisos para esta acción.")
                    input("Presione Enter...")
                    continue

                if opcion == "1":
                    self._agregar_trabajador()
                elif opcion == "2":
                    self._editar_trabajador()
                elif opcion == "3":
                    self._eliminar_trabajador()
                elif opcion == "4":
                    self._ver_trabajadores()
                elif opcion == "5":
                    modulo_horarios = HorariosModule(self.current_user)
                    modulo_horarios.menu()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Go back to main personal menu

    @admin_required
    def _agregar_trabajador(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]➕ Agregar Nuevo Trabajador[/bold cyan]\n")

        nombre = input_prompt("Nombre completo")
        if not nombre:
            mostrar_error("El nombre no puede estar vacío.")
            input("Presione Enter...")
            return
        
        cargo = input_prompt("Cargo/Rol")
        if not cargo:
            mostrar_error("El cargo no puede estar vacío.")
            input("Presione Enter...")
            return

        fecha_ingreso = input_prompt("Fecha de ingreso (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
        try:
            datetime.strptime(fecha_ingreso, "%Y-%m-%d")
        except ValueError:
            mostrar_error("Formato de fecha inválido. Use YYYY-MM-DD.")
            input("Presione Enter...")
            return

        telefono = input_prompt("Teléfono (opcional)", default="")
        email = input_prompt("Email (opcional)", default="")

        estatus_opciones = ['activo', 'inactivo', 'vacaciones', 'permiso', 'baja']
        estatus = ""
        while estatus not in estatus_opciones:
            estatus_str = ", ".join(estatus_opciones)
            estatus = input_prompt(f"Estatus ({estatus_str})", default="activo").lower()
            if estatus not in estatus_opciones:
                mostrar_error("Estatus inválido.")

        try:
            self.personal_repo.agregar_trabajador(nombre, cargo, fecha_ingreso, telefono, email, estatus)
            mostrar_exito(f"Trabajador '{nombre}' agregado exitosamente.")
        except Exception as e:
            mostrar_error(f"Error al agregar trabajador: {e}")
        input("Presione Enter...")

    @admin_required
    def _editar_trabajador(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Editar Trabajador[/bold cyan]\n")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados.")
            input("Presione Enter...")
            return
        
        self._mostrar_trabajadores_tabla(trabajadores)

        trabajador_id_str = input_prompt("Ingrese el ID del trabajador a editar")
        if not trabajador_id_str.isdigit():
            mostrar_error("ID de trabajador inválido.")
            input("Presione Enter...")
            return
        trabajador_id = int(trabajador_id_str)

        trabajador = self.personal_repo.obtener_trabajador_por_id(trabajador_id)
        if not trabajador:
            mostrar_error("Trabajador no encontrado.")
            input("Presione Enter...")
            return
        
        nombre = input_prompt("Nombre completo", default=trabajador["nombre"])
        cargo = input_prompt("Cargo/Rol", default=trabajador["cargo"])
        fecha_ingreso = input_prompt("Fecha de ingreso (YYYY-MM-DD)", default=trabajador["fecha_ingreso"])
        telefono = input_prompt("Teléfono", default=trabajador["telefono"] if trabajador["telefono"] else "")
        email = input_prompt("Email", default=trabajador["email"] if trabajador["email"] else "")
        
        estatus_opciones = ['activo', 'inactivo', 'vacaciones', 'permiso', 'baja']
        estatus = trabajador["estatus"]
        while estatus not in estatus_opciones:
            estatus_str = ", ".join(estatus_opciones)
            estatus = input_prompt(f"Estatus ({estatus_str})", default=trabajador["estatus"]).lower()
            if estatus not in estatus_opciones:
                mostrar_error("Estatus inválido.")

        try:
            self.personal_repo.actualizar_trabajador(trabajador_id, nombre, cargo, fecha_ingreso, telefono, email, estatus)
            mostrar_exito(f"Trabajador '{nombre}' actualizado exitosamente.")
        except Exception as e:
            mostrar_error(f"Error al actualizar trabajador: {e}")
        input("Presione Enter...")

    @admin_required
    def _eliminar_trabajador(self):
        clear()
        show_logo()
        console.print("\n[bold red]❌ Eliminar Trabajador[/bold red]\n")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados.")
            input("Presione Enter...")
            return
        
        self._mostrar_trabajadores_tabla(trabajadores)

        trabajador_id_str = input_prompt("Ingrese el ID del trabajador a eliminar")
        if not trabajador_id_str.isdigit():
            mostrar_error("ID de trabajador inválido.")
            input("Presione Enter...")
            return
        trabajador_id = int(trabajador_id_str)

        trabajador = self.personal_repo.obtener_trabajador_por_id(trabajador_id)
        if not trabajador:
            mostrar_error("Trabajador no encontrado.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar al trabajador '{trabajador['nombre']}'? Esta acción es irreversible (s/n)").lower()
        if confirm == "s":
            try:
                self.personal_repo.eliminar_trabajador(trabajador_id)
                mostrar_exito(f"Trabajador '{trabajador['nombre']}' eliminado exitosamente.")
            except Exception as e:
                mostrar_error(f"Error al eliminar trabajador: {e}")
        else:
            mostrar_advertencia("Eliminación de trabajador cancelada.")
        input("Presione Enter...")

    def _ver_trabajadores(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]👁️ Ver Trabajadores[/bold cyan]\n")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados.")
        else:
            self._mostrar_trabajadores_tabla(trabajadores)
        input("Presione Enter...")

    def _mostrar_trabajadores_tabla(self, trabajadores):
        table = Table(box=box.SIMPLE, title="Listado de Trabajadores")
        table.add_column("ID", style="cyan")
        table.add_column("Nombre")
        table.add_column("Cargo")
        table.add_column("Fecha Ingreso")
        table.add_column("Teléfono")
        table.add_column("Email")
        table.add_column("Estatus")

        for t in trabajadores:
            table.add_row(
                str(t["id"]),
                t["nombre"],
                t["cargo"],
                t["fecha_ingreso"],
                t["telefono"] if t["telefono"] else "N/A",
                t["email"] if t["email"] else "N/A",
                t["estatus"]
            )
        console.print(table)


