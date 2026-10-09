# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console

from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.productos_repo import ProductosRepository
from core.repositories.precios_repo import PreciosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.config_manager import ConfigManager
from core.privileges import admin_required, role_required # Import decorators

console = Console()

class CostosModule:
    def __init__(self, current_user):
        self.productos_repo = ProductosRepository()
        self.precios_repo = PreciosRepository()
        self.proveedores_repo = ProveedoresRepository()
        self.rel_repo = PresentacionProveedorRepository()
        self.presentaciones_repo = PresentacionesRepository()
        self.config_manager = ConfigManager()
        self.current_user = current_user # Store current user


    def menu(self):
        while True:
            clear()
            show_logo()
            console.print("""
[bold cyan]💰 Gestión de Costos[/bold cyan]
""")

            opcion_menu([1], "Ver Costos de Productos")
            opcion_menu([2], "Registrar Nuevo Precio/Actualizar Costo")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            try:
                if opcion == "1":
                    self._ver_costos_productos()
                elif opcion == "2":
                    self._registrar_nuevo_precio()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Go back to main costos menu

    @role_required(['admin', 'financiero', 'operativo'])
    def _ver_costos_productos(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📊 Consulta de Costos Actuales[/bold cyan]\n")
            
            # --- Fase 1: Selección de Filtro ---
            console.print("Seleccione un filtro para visualizar costos:")
            console.print("[ 1 ] Ver todos los costos (Sin filtro)")
            console.print("[ 2 ] Filtrar por Proveedor")
            opcion_salida()
            
            sel_filtro = input_prompt("Seleccione una opción")
            
            productos = []
            proveedor_nombre = "Todos los Proveedores"
            
            if sel_filtro == "1":
                productos = self.productos_repo.obtener_todos()
            elif sel_filtro == "2":
                from modules.proveedores import ProveedoresModule
                proveedor_sel = ProveedoresModule.seleccionar_proveedor()
                if not proveedor_sel: return
                proveedor_nombre = proveedor_sel["nombre"]
                productos = self.productos_repo.obtener_productos_por_proveedor(proveedor_sel["id"])
            elif sel_filtro == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")
                continue

            if not productos:
                mostrar_advertencia("No se encontraron productos con el filtro seleccionado.")
                input("Presione Enter...")
                continue

            # --- Fase 2: Visualización ---
            clear()
            show_logo()
            console.print(f"\n[bold green]COSTOS ACTUALES - FILTRO: {proveedor_nombre.upper()}[/bold green]\n")
            
            moneda = self.config_manager.get_moneda()
            table = Table(box=box.ROUNDED, expand=True)
            table.add_column("ID", justify="center", style="cyan", width=6)
            table.add_column("Producto", style="green", ratio=3)
            table.add_column("Presentación", style="magenta", ratio=3)
            table.add_column("Unidad", style="yellow", ratio=1)
            table.add_column("Último Costo", justify="right", style="bold green", ratio=2)

            for p in productos:
                presentaciones = self.presentaciones_repo.obtener_por_producto_id(p["id"])
                for pres in presentaciones:
                    # Si filtramos por proveedor, asegurar que la presentación pertenezca a ese proveedor
                    if sel_filtro == "2":
                        provs_pres = self.rel_repo.obtener_proveedores(pres["id"])
                        if not any(pr["id"] == proveedor_sel["id"] for pr in provs_pres):
                            continue

                    ultimo_costo = self.precios_repo.obtener_ultimo_precio_presentacion(pres["id"])
                    costo_display = f"{moneda} {ultimo_costo:.2f}" if ultimo_costo is not None else "N/D"

                    table.add_row(
                        str(pres["id"]),
                        p["nombre"],
                        pres["nombre_presentacion"],
                        pres["unidad_medida"],
                        costo_display
                    )
            
            console.print(table)
            input("\nPresione Enter para volver a filtros...")

    @role_required(['admin', 'financiero'])
    def _registrar_nuevo_precio(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]✏️ Registrar Nuevo Precio / Actualizar Costo[/bold cyan]
""")
        proveedores = self.proveedores_repo.obtener_todos()
        if not proveedores:
            mostrar_advertencia("No hay proveedores registrados. Registre uno para asignar precios.")
            input("Presione Enter...")
            return

        table_prov = Table(box=box.SIMPLE, title="Proveedores Disponibles")
        table_prov.add_column("ID", style="cyan")
        table_prov.add_column("Nombre")
        for prov in proveedores:
            table_prov.add_row(str(prov["id"]), prov["nombre"])
        console.print(table_prov)

        proveedor_id_str = input_prompt("""
Ingrese el ID del proveedor (quien suministra este precio)""")
        if not proveedor_id_str.isdigit():
            mostrar_error("ID de proveedor inválido.")
            input("Presione Enter...")
            return
        proveedor_id = int(proveedor_id_str)

        proveedor = self.proveedores_repo.obtener_por_id(proveedor_id)
        if not proveedor:
            mostrar_error("Proveedor no encontrado.")
            input("Presione Enter...")
            return
        
        selected_presentacion_ids = self._seleccionar_multiples_presentaciones(proveedor_id=proveedor_id)
        if not selected_presentacion_ids:
            return

        precio_str = input_prompt(f"Ingrese el nuevo precio a registrar para las presentaciones seleccionadas")
        try:
            precio = float(precio_str)
            if precio <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Precio inválido. Debe ser un número positivo.")
            input("Presione Enter...")
            return
        
        assigned_count = 0
        for presentacion_id in selected_presentacion_ids:
            presentacion_details = self.presentaciones_repo.obtener_por_id(presentacion_id)
            if presentacion_details:
                producto_parent = self.productos_repo.obtener_por_id(presentacion_details["producto_id"])
                producto_parent_name = producto_parent["nombre"] if producto_parent else "Producto Desconocido"
                presentacion_name = presentacion_details["nombre_presentacion"]

                try:
                    self.rel_repo.asignar(presentacion_id, proveedor_id) 
                    self.precios_repo.registrar_precio(presentacion_id, proveedor_id, precio)
                    mostrar_exito(f"Precio {precio:.2f} registrado para '{producto_parent_name} ({presentacion_name})' de '{proveedor['nombre']}'.")
                    assigned_count += 1
                except Exception as e:
                    mostrar_error(f"Error al registrar precio para '{producto_parent_name} ({presentacion_name})': {e}")
            else:
                mostrar_advertencia(f"Presentación con ID {presentacion_id} no encontrada, se omitirá.")

        if assigned_count == 0:
            mostrar_error("No se pudo registrar el precio para ninguna presentación seleccionada.")
        
        input("Presione Enter...")
        
    def _obtener_todas_las_presentaciones_con_producto_info(self):
        presentaciones_con_info = []
        all_products = self.productos_repo.obtener_todos()
        for prod in all_products:
            prod_presentations = self.presentaciones_repo.obtener_por_producto_id(prod["id"])
            for pres_row in prod_presentations:
                pres_dict = dict(pres_row)
                pres_dict["producto_nombre"] = prod["nombre"]
                presentaciones_con_info.append(pres_dict)
        return presentaciones_con_info

    def _seleccionar_multiples_presentaciones(self, proveedor_id=None):
        clear()
        if proveedor_id:
            proveedor_obj = self.proveedores_repo.obtener_por_id(proveedor_id)
            if not proveedor_obj:
                mostrar_error("Proveedor no encontrado.")
                input("Presione Enter...")
                return []
            console.print(f"[bold cyan]Seleccionar Presentación(es) para {proveedor_obj['nombre']}[/bold cyan]\n")
            # Fetch only presentations associated with the given supplier
            all_presentations_for_selection = self.rel_repo.obtener_presentaciones_por_proveedor(proveedor_id)
            if not all_presentations_for_selection:
                mostrar_advertencia(f"No hay presentaciones asignadas al proveedor '{proveedor_obj['nombre']}'.")
                input("Presione Enter...")
                return []
        else:
            console.print("[bold cyan]Seleccionar Presentación(es)[/bold cyan]\n")
            all_presentations_for_selection = self._obtener_todas_las_presentaciones_con_producto_info()
        
        if not all_presentations_for_selection:
            mostrar_error("No hay presentaciones registradas en el inventario.")
            input("Presione Enter...")
            return []

        table = Table(title="Presentaciones Disponibles", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan")
        table.add_column("Producto", style="green")
        table.add_column("Presentación", style="magenta")
        table.add_column("Unidad", style="yellow")
        table.add_column("Stock", justify="right")
        table.add_column("Código", style="blue")

        for p in all_presentations_for_selection:
            table.add_row(
                str(p["id"]),
                p.get("producto_nombre", "N/A"),
                p["nombre_presentacion"],
                p["unidad_medida"],
                str(p["stock_actual"]),
                p["codigo"] if p["codigo"] else "N/A",
            )
        console.print(table)

        selected_ids_input = input_prompt("Ingrese los IDs de las presentaciones a seleccionar (ej. '1,3,5' o '3-6')")
        
        selected_presentacion_ids_set = set()
        valid_presentation_ids = {p["id"] for p in all_presentations_for_selection}

        for part in selected_ids_input.split(','):
            part = part.strip()
            if not part:
                continue

            if '-' in part:
                try:
                    start_id_str, end_id_str = part.split('-')
                    start_id = int(start_id_str.strip())
                    end_id = int(end_id_str.strip())

                    if start_id > end_id:
                        mostrar_advertencia(f"Rango inválido '{part}'. El inicio debe ser menor o igual al fin. Omitido.")
                        continue
                    
                    for p_id in range(start_id, end_id + 1):
                        if p_id in valid_presentation_ids:
                            selected_presentacion_ids_set.add(p_id)
                        else:
                            mostrar_advertencia(f"Presentación con ID {p_id} (en rango '{part}') no encontrada. Será omitida.")

                except ValueError:
                    mostrar_advertencia(f"Formato de rango inválido '{part}'. Omitido.")
                except Exception as e:
                    mostrar_advertencia(f"Error procesando rango '{part}': {e}. Omitido.")
            else:
                try:
                    p_id = int(part)
                    if p_id in valid_presentation_ids:
                        selected_presentacion_ids_set.add(p_id)
                    else:
                        mostrar_advertencia(f"Presentación con ID {p_id} no encontrada. Será omitida.")
                except ValueError:
                    mostrar_advertencia(f"ID de presentación inválido '{part}'. Omitido.")
        
        selected_presentacion_ids = sorted(list(selected_presentacion_ids_set))

        if not selected_presentacion_ids:
            mostrar_error("No se seleccionaron presentaciones válidas.")
            input("Presione Enter...")
            return []
        
        return selected_presentacion_ids

    