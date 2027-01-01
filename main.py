# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import shutil
import os
from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, pausar, console
from core.navigation import input_prompt, BackException, MainMenuException
from core.db import init_db
from modules.proveedores import ProveedoresModule
from core.license_manager import validar_licencia
from modules.inventario import InventarioModule
from modules.compras import ComprasModule
from modules.configuracion import ConfiguracionModule
from modules.recetas import RecetasModule # Add this import
from modules.personal import PersonalModule # Add this import
from modules.carta import CartaModule # Add this import
from modules.costos import CostosModule # Add this import
from modules.eventos import EventosModule # Add this import
from modules.productos_y_presentaciones import ProductosYPresentacionesModule # NEW IMPORT
from datetime import datetime, timedelta
from core.license_manager import (
    generar_system_id,
    validar_licencia,
    guardar_licencia
)
from rich.table import Table
from rich import box
from core.repositories.eventos_repo import EventosRepository
from core.repositories.personal_repo import PersonalRepository
from core.repositories.listas_pedidos_repo import ListasPedidosRepository
from auth import create_users_table, ensure_owner_exists, login

CONTACTO = "t.me/miluxmil"

def mostrar_dashboard(current_user):
    """Muestra un resumen informativo atractivo al iniciar el sistema."""
    clear()
    show_logo()
    console.print(f"[bold cyan]┏{"━"*60}┓[/bold cyan]")
    console.print(f"[bold cyan]┃[/bold cyan] [bold white]DASHBOARD INFORMATIVO[/bold white] - Usuario: [bold green]{current_user['username'].upper()}[/bold green]{" "*(32-len(current_user['username']))} [bold cyan]┃[/bold cyan]")
    console.print(f"[bold cyan]┗{"━"*60}┛[/bold cyan]\n")
    
    repo_ev = EventosRepository()
    repo_pers = PersonalRepository()
    repo_lp = ListasPedidosRepository()
    
    hoy_dt = datetime.now()
    una_semana_dt = hoy_dt + timedelta(days=7)
    hoy = hoy_dt.strftime("%Y-%m-%d")
    en_una_semana = una_semana_dt.strftime("%Y-%m-%d")
    
    # --- 1. PRÓXIMOS EVENTOS ---
    eventos = repo_ev.get_upcoming_events(hoy, en_una_semana)
    table_ev = Table(title="[bold blue]📅 PRÓXIMOS EVENTOS (7 DÍAS)[/bold blue]", box=box.ROUNDED, expand=True, border_style="blue")
    table_ev.add_column("Fecha", style="cyan", no_wrap=True)
    table_ev.add_column("Tipo de Evento", style="white")
    table_ev.add_column("Lugar", style="yellow")
    table_ev.add_column("Personas", justify="right", style="green")

    if not eventos:
        table_ev.add_row("-", "No hay eventos programados", "-", "-")
    else:
        for ev in eventos:
            table_ev.add_row(ev[2], ev[1].capitalize(), ev[3], str(ev[4]))
    
    console.print(table_ev)
    print()

    # --- 2. LISTAS DE PEDIDOS PENDIENTES ---
    listas_pendientes = repo_lp.obtener_listas_pendientes()
    table_lp = Table(title="[bold yellow]🛒 LISTAS DE PEDIDOS POR SURTIR[/bold yellow]", box=box.ROUNDED, expand=True, border_style="yellow")
    table_lp.add_column("Código", style="bold yellow")
    table_lp.add_column("Fecha", style="white")
    table_lp.add_column("Estado", style="cyan")
    table_lp.add_column("Generado por", style="magenta")

    if not listas_pendientes:
        table_lp.add_row("-", "No hay pedidos pendientes", "-", "-")
    else:
        for lp in listas_pendientes:
            table_lp.add_row(lp[1], lp[2][:10], lp[3], lp[4])
    
    console.print(table_lp)
    print()

    # --- 3. PERSONAL Y HORARIOS DE HOY ---
    horarios_hoy = repo_pers.obtener_horarios_fecha(hoy)
    table_pers = Table(title=f"[bold green]👨‍🍳 EQUIPO EN TURNO ({hoy})[/bold green]", box=box.ROUNDED, expand=True, border_style="green")
    table_pers.add_column("Nombre", style="white bold")
    table_pers.add_column("Cargo", style="cyan")
    table_pers.add_column("Horario / Actividad", style="yellow")
    table_pers.add_column("Detalles", style="dim")

    descansos = 0
    en_turno = 0

    if not horarios_hoy:
        table_pers.add_row("-", "Sin horarios registrados", "-", "-")
    else:
        for h in horarios_hoy:
            nombre, cargo, inicio, fin, tipo, desc = h[0], h[1], h[2], h[3], h[4], h[5]
            if tipo in ('descanso', 'libre', 'vacaciones'):
                table_pers.add_row(nombre, cargo, f"[bold red]{tipo.upper()}[/bold red]", desc or "-")
                descansos += 1
            else:
                table_pers.add_row(nombre, cargo, f"{inicio} - {fin}", desc or "Turno Normal")
                en_turno += 1

    console.print(table_pers)
    
    # Resumen rápido al pie
    console.print(f"\n[bold white]Resumen:[/bold white] [green]{en_turno} en turno[/green] | [red]{descansos} libres/descanso[/red]")
    print()
    pausar()

def backup_database():
    db_path = os.path.join("data", "resmil.db")
    backup_folder = "backups"
    max_backups = 7

    # Si no existe la BD, salir
    if not os.path.exists(db_path):
        return

    # Crear carpeta si no existe
    if not os.path.exists(backup_folder):
        os.makedirs(backup_folder)

    today_str = datetime.now().strftime("%Y%m%d")
    backup_name = os.path.join(backup_folder, f"backup_{today_str}.db")

    # Crear backup solo si no existe hoy
    if not os.path.exists(backup_name):
        shutil.copy(db_path, backup_name)

    # 🔹 Limpiar backups antiguos (mantener solo los últimos 7)
    backups = sorted(
        [f for f in os.listdir(backup_folder) if f.startswith("backup_")],
        reverse=True
    )

    if len(backups) > max_backups:
        for old_backup in backups[max_backups:]:
            os.remove(os.path.join(backup_folder, old_backup))

def activar_sistema():
    show_logo()
    mostrar_info("Sistema no activado.\n")

    system_id = generar_system_id()
    mostrar_info(f"ID del sistema:\n{system_id}\n")
    mostrar_info(f"Envíe este ID para generar su licencia.\nContacto: {CONTACTO}\n")

    licencia = input("Ingrese su licencia: ").strip()
    guardar_licencia(licencia)

def verificar_licencia():
    valido, estado = validar_licencia()

    if not valido:
        if estado == "EXPIRED":
            mostrar_error("Licencia expirada.")
        else:
            mostrar_error("Licencia inválida.")

        mostrar_info(f"Contacto: {CONTACTO}")
        activar_sistema()
        return verificar_licencia()

    if estado.startswith("WARNING"):
        dias = estado.split(":")[1]
        mostrar_advertencia(f"⚠ Su licencia vence en {dias} días.")

    return True

def menu_principal(current_user):
    # Definir privilegios de acceso al menú principal por rol
    role = current_user.get('role', 'comun').lower()
    
    # Mapeo de opciones permitidas:
    # 1: Prov, 2: Prod, 3: Inv, 4: Compras, 5: Recetas, 6: Personal, 7: Carta, 8: Costos, 9: Eventos, 10: Config, 0: Salir
    ACCESOS = {
        'owner': ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "0"],
        'admin': ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "0"],
        'comun': ["3", "4", "5", "7", "9", "0"] # Solo consulta e inventario
    }
    
    mis_opciones = ACCESOS.get(role, ["0"]) # Por defecto solo salir si el rol es desconocido

    while True:
        clear()
        show_logo()
        print(f"Menú Principal - Bienvenido {current_user['username']} ({current_user['role'].upper()})\n")

        # Renderizar opciones dinámicamente según permisos
        if "1" in mis_opciones: opcion_menu([1], "Proveedores")
        if "2" in mis_opciones: opcion_menu([2], "Productos y Presentaciones")
        if "3" in mis_opciones: opcion_menu([3], "Inventario")
        if "4" in mis_opciones: opcion_menu([4], "Compras (Pedidos)")
        if "5" in mis_opciones: opcion_menu([5], "Recetas") 
        if "6" in mis_opciones: opcion_menu([6], "Personal") 
        if "7" in mis_opciones: opcion_menu([7], "Carta") 
        if "8" in mis_opciones: opcion_menu([8], "Costos") 
        if "9" in mis_opciones: opcion_menu([9], "Eventos")
        if "10" in mis_opciones: opcion_menu([10], "Configuración")
        opcion_menu([0], "Salir")

        try:
            opcion = input_prompt("\nSeleccione una opción")

            # Validar si la opción elegida está permitida para el rol actual
            if opcion != "0" and opcion not in mis_opciones:
                mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no tiene permisos para esta sección.")
                pausar()
                continue

            if opcion == "1":
                modulo = ProveedoresModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "2":
                modulo = ProductosYPresentacionesModule()
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "3":
                modulo = InventarioModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "4":
                modulo = ComprasModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "5":
                modulo = RecetasModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "6":
                modulo = PersonalModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "7":
                modulo = CartaModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "8":
                modulo = CostosModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "9":
                modulo = EventosModule(current_user)
                resultado = modulo.menu()
                if resultado == "main": continue

            elif opcion == "10":
                modulo = ConfiguracionModule(current_user)
                resultado = modulo.menu()            

            elif opcion == "0":
                clear()
                print("Gracias por usar RESmil 🔥")
                break

            else:
                mostrar_error("Opción inválida")
                pausar()

        except BackException:
            continue
        except MainMenuException:
            continue


def main():
    # Initialize the complete schema and apply pending migrations before auth setup.
    init_db()
    create_users_table()
    ensure_owner_exists()
    current_user = None

    if not verificar_licencia():
        return
    
    current_user = login()
    if not current_user: # If login was cancelled
        return

    mostrar_dashboard(current_user)
    backup_database() # Keep backup_database, it's good practice
    menu_principal(current_user)

if __name__ == "__main__":
    main()
