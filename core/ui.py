# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import os
import json
import time
from rich.console import Console
from rich.panel import Panel

console = Console()

# ==============================
# ESCANEAR CÓDIGO DE BARRAS (ZXing + Clipboard)
# ==============================

def scan_barcode():
    """
    Lanza la aplicación ZXing para escanear un código de barras.
    Requiere que ZXing esté configurado para copiar al portapapeles.
    """
    try:
        # Limpiar portapapeles antes de empezar
        os.system("termux-clipboard-set ''")
        
        console.print("\n[bold yellow]Abriendo escáner (ZXing)...[/bold yellow]")
        
        # Intentar lanzar ZXing usando el componente de escaneo directo
        # Este comando es el estándar para invocar el escaneo en ZXing
        os.system("am start -a com.google.zxing.client.android.SCAN > /dev/null 2>&1")
        
        console.print("1. Escanee el código con la cámara.")
        console.print("2. Asegúrese de que ZXing tenga activada la opción 'Copiar al portapapeles'.")
        console.print("3. Una vez escaneado, regrese a Termux.")
        
        console.input("\n[bold green]Presione ENTER cuando haya terminado de escanear...[/bold green]")
        
        import subprocess
        # Obtener resultado del portapapeles
        barcode = subprocess.check_output(["termux-clipboard-get"]).decode("utf-8").strip()
        
        # Validaciones para evitar errores comunes
        if not barcode:
            mostrar_advertencia("No se detectó ningún código en el portapapeles.")
            barcode = input("\nIngrese el código manualmente (o presione Enter para cancelar): ").strip()
        elif barcode == "com.google.zxing.client.android":
            mostrar_error("Se capturó el nombre de la aplicación en lugar del código.")
            barcode = input("\nIngrese el código manualmente: ").strip()
            
        return barcode if barcode else None

    except Exception as e:
        mostrar_error(f"Error al iniciar el escáner: {e}")
        barcode = input("\nIngrese el código manualmente: ").strip()
        return barcode if barcode else None

# ==============================
# LIMPIAR PANTALLA
# ==============================

def clear():
    os.system("cls" if os.name == "nt" else "clear")


# ==============================
# LOGO
# ==============================

def show_logo():
    console.print(
        Panel(
            '[bold cyan].:: RESmil ::.[/bold cyan]  =([green]Gestión De Restaurante[/green])= ',
            expand=False
        )
    )
    print ("Developed by milux to DNP\n")


# ==============================
# OPCIONES DE MENÚ
# ==============================

def opcion_menu(numero, texto):
    console.print(f"[yellow][ {numero[0]} ][/yellow] [white]{texto}[/white]")


def opcion_salida():
    console.print("[yellow][ 0 ][/yellow] [white]Volver[/white]")


# ==============================
# MENSAJES
# ==============================

def msg_success(texto):
    console.print(f"[green]{texto}[/green]")


def msg_error(texto):
    console.print(f"[red]{texto}[/red]")


def msg_warning(texto):
    console.print(f"[yellow]{texto}[/yellow]")


def pause():
    input("\nPresione Enter para continuar...")

def mostrar_error(mensaje):
    console.print(f"[bold red]Error:[/bold red] {mensaje}")

def mostrar_exito(mensaje):
    console.print(f"[bold green]{mensaje}[/bold green]")

def mostrar_advertencia(mensaje):
    console.print(f"[bold yellow]{mensaje}[/bold yellow]")

def mostrar_info(mensaje):
    console.print(f"[cyan]{mensaje}[/cyan]")

def pausar():
    input("\nPresione Enter para continuar...")

###### CARGAR DATOS
def cargar_datos(archivo):
    """Carga datos desde un archivo JSON."""
    try:
        with open(archivo, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    except Exception as e:
        console.print(f"[red]Error cargando {archivo.name}: {str(e)}")
        return None
