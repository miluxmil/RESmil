# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import json
import os
import shutil
from rich.console import Console
from core.navigation import input_prompt
from core.ui import clear
from core.repositories.config_repo import ConfigRepository

console = Console()

class ConfigManager:

    def __init__(self):
        self.repo = ConfigRepository()

    # =========================
    # UNIDADES
    # =========================
    def get_unidades(self):
        """Obtiene la lista de unidades. Devuelve una lista default si no está configurada."""
        data = self.repo.obtener("unidades")
        if data:
            return json.loads(data)
        return ["kg", "lt", "pza"]

    def set_unidades(self, lista_unidades):
        """Guarda la lista de unidades como un JSON."""
        self.repo.guardar("unidades", json.dumps(lista_unidades))

    # =========================
    # MONEDA
    # =========================
    def get_moneda(self):
        """Obtiene la moneda. Devuelve 'MXN' si no está configurada."""
        return self.repo.obtener("moneda") or "MXN"

    def set_moneda(self, moneda):
        """Guarda la moneda."""
        self.repo.guardar("moneda", moneda)

    # =========================
    # DATOS EMPRESA
    # =========================
    def get_empresa(self):
        """Obtiene los datos de la empresa como un diccionario."""
        data = self.repo.obtener("empresa")
        if data:
            return json.loads(data)
        return {}

    def set_empresa(self, datos_dict):
        """Guarda los datos de la empresa desde un diccionario."""
        self.repo.guardar("empresa", json.dumps(datos_dict))

    # =========================
    # RUTA LOGO EMPRESA
    # =========================
    def get_logo_path(self):
        """Obtiene la ruta del logo de la empresa. Devuelve None si no está configurada."""
        return self.repo.obtener("logo_path")

    def set_logo_path(self, path):
        """Guarda la ruta del logo de la empresa."""
        self.repo.guardar("logo_path", path)

    # =========================
    # RUTA EXPORTACIONES
    # =========================
    def get_ruta_exportaciones(self):
        """Obtiene la ruta de exportación. Devuelve '.' si no está configurada."""
        return self.repo.obtener("ruta_exportaciones") or "."

    def set_ruta_exportaciones(self, path):
        """Guarda la ruta de exportación."""
        self.repo.guardar("ruta_exportaciones", path)

    # =========================
    # PERIODO HORARIOS
    # =========================
    def get_schedule_period_type(self):
        """Obtiene el tipo de periodo para horarios. Devuelve 'fixed_7_days' si no está configurado."""
        return self.repo.obtener("schedule_period_type") or "fixed_7_days"

    def set_schedule_period_type(self, period_type):
        """Guarda el tipo de periodo para horarios."""
        # Validate period_type if necessary (e.g., 'fixed_7_days', 'fixed_14_days', 'custom_range')
        self.repo.guardar("schedule_period_type", period_type)

    def get_custom_schedule_start_date(self):
        """Obtiene la fecha de inicio para periodo personalizado. Devuelve None si no está configurada."""
        return self.repo.obtener("custom_schedule_start_date")

    def set_custom_schedule_start_date(self, date_str):
        """Guarda la fecha de inicio para periodo personalizado."""
        self.repo.guardar("custom_schedule_start_date", date_str)

    def get_custom_schedule_end_date(self):
        """Obtiene la fecha de fin para periodo personalizado. Devuelve None si no está configurada."""
        return self.repo.obtener("custom_schedule_end_date")

    def set_custom_schedule_end_date(self, date_str):
        """Guarda la fecha de fin para periodo personalizado."""
        self.repo.guardar("custom_schedule_end_date", date_str)

    # =========================
    # RUTA DE ACTUALIZACIÓN
    # =========================
    def get_update_source_path(self):
        """Obtiene la ruta/URL de donde se buscarán actualizaciones."""
        return self.repo.obtener("update_source_path")
    
    def set_update_source_path(self, path):
        """Guarda la ruta/URL de donde se buscarán actualizaciones."""
        self.repo.guardar("update_source_path", path)

    # =========================
    # LÍMITE DE BÚSQUEDA
    # =========================
    def get_limite_busqueda(self):
        """Obtiene el límite de resultados para búsquedas. Devuelve 500 por defecto."""
        val = self.repo.obtener("limite_busqueda")
        if val and val.isdigit():
            return int(val)
        return 500

    def set_limite_busqueda(self, limite):
        """Guarda el límite de resultados para búsquedas."""
        self.repo.guardar("limite_busqueda", str(limite))


    # =========================
    # OTROS MÉTODOS DE CONFIGURACIÓN
    # =========================

    def configurar_ruta_exportacion(self):
        ruta = input_prompt("Ruta donde se guardarán los PDF")
        self.set_ruta_exportaciones(ruta)
        console.print("[green]Ruta configurada[/green]")
        input("Presione Enter...")

    def backups(self):
        db_path = "data/resmil.db"
        backup_dir = "backups"
        os.makedirs(backup_dir, exist_ok=True)
        from datetime import datetime

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"backup_{timestamp}.db"
        destino = os.path.join(backup_dir, backup_name)

        try:
            shutil.copy(db_path, destino)
            console.print(f"[green]Copia de seguridad creada en {destino}[/green]")
        except FileNotFoundError:
            console.print(f"[red]Error: No se encontró la base de datos en '{db_path}'[/red]")
        input("Presione Enter...")

    def importar_exportar(self):
        from core.repositories.productos_repo import ProductosRepository
        from core.repositories.proveedores_repo import ProveedoresRepository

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
        ruta = "export_resmil.json"

        try:
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            console.print(f"[green]Datos exportados correctamente en '{ruta}'[/green]")
        except IOError as e:
            console.print(f"[red]Error al escribir el archivo de exportación: {e}[/red]")

        input("Presione Enter...")

    def actualizar(self):
        console.print("[yellow]Sistema de actualización aún no implementado[/yellow]")
        input("Presione Enter...")

    def acerca_de(self):
        clear()
        console.print("[bold cyan]RESmil[/bold cyan]")
        console.print("Sistema profesional de gestión de restaurante")
        console.print("Desarrollado para operación real en cocina.")
        console.print("\nGracias por utilizar RESmil.")
        console.print("Contacto: t.me/miluxmil\n")
        input("Presione Enter...")