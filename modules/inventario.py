# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console

from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito, scan_barcode
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.productos_repo import ProductosRepository
from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
from core.repositories.precios_repo import PreciosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.config_manager import ConfigManager
import subprocess
import requests
import json
console = Console()

from core.privileges import admin_required, role_required # Import decorators

class InventarioModule:

    def __init__(self, current_user=None):
        self.productos_repo = ProductosRepository()
        self.rel_repo = PresentacionProveedorRepository()
        self.precios_repo = PreciosRepository()
        self.proveedores_repo = ProveedoresRepository()
        self.presentaciones_repo = PresentacionesRepository()
        self.config = ConfigManager()
        self.current_user = current_user or {'role': 'comun'} # Default if not provided

    # =============================
    # MENÚ PRINCIPAL
    # =============================
    def menu(self):
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones permitidas:
        # 1: Ver Prov, 2: Agregar Stock, 3: Asignar Prov, 4: Reg. Precio, 5: Eliminar, 6: Editar, 0: Salir
        ACCESOS = {
            'owner': ["1", "2", "3", "4", "5", "6", "0"],
            'admin': ["1", "2", "3", "4", "5", "6", "0"],
            'operativo': ["1", "2", "0"],
            'financiero': ["1", "4", "0"],
            'comun': ["1", "0"] # Solo consulta
        }
        
        mis_opciones = ACCESOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]Gestión de Inventario[/bold cyan] - Rol: [bold white]{role.upper()}[/bold white]\n")

            if "1" in mis_opciones: opcion_menu([1], "Ver Productos por Proveedor")
            if "2" in mis_opciones: opcion_menu([2], "Ajustar Stock de Presentación")
            if "3" in mis_opciones: opcion_menu([3], "Asignar Proveedor a Presentación")
            if "4" in mis_opciones: opcion_menu([4], "Registrar Precio de Compra")
            if "5" in mis_opciones: opcion_menu([5], "Eliminar Presentaciones sin Proveedor")
            if "6" in mis_opciones: opcion_menu([6], "Editar Producto y/o Sincronización")
            opcion_salida()
            print()

            try:
                opcion = input_prompt("Seleccione una opción")

                # Validar si la opción elegida está permitida para el rol actual
                if opcion != "0" and opcion not in mis_opciones:
                    mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no tiene permisos para esta acción.")
                    input("Presione Enter...")
                    continue

                if opcion == "1":
                    self._ver_productos_por_proveedor()
                elif opcion == "2":
                    self.agregar_stock_a_presentacion()
                elif opcion == "3":
                    self.asignar_proveedor()
                elif opcion == "4":
                    self.registrar_precio()
                elif opcion == "5":
                    self.eliminar_presentaciones_sin_proveedor()
                elif opcion == "6":
                    from modules.productos_y_presentaciones import ProductosYPresentacionesModule
                    modulo_prod = ProductosYPresentacionesModule()
                    modulo_prod.editar_producto_o_presentacion()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")

            except BackException:
                return
            except MainMenuException:
                return "main"

    # =============================
    # AGREGAR STOCK A PRESENTACIÓN
    # =============================
    @role_required(['admin', 'operativo'])
    def agregar_stock_a_presentacion(self):
        try:
            while True:
                clear()
                show_logo()
                console.print("\n[bold cyan]📦 Agregar Stock a Presentación[/bold cyan]\n")
                
                console.print("¿Cómo desea localizar el producto?")
                console.print("[ 1 ] Buscar por Nombre")
                console.print("[ 2 ] Buscar por Proveedor")
                console.print("[ 3 ] Escanear Código de Barras")
                opcion_salida()
                
                opcion = input_prompt("Seleccione una opción")
                
                selected_presentacion = None
                if opcion == "1":
                    selected_presentacion = self._buscar_presentacion_por_nombre()
                elif opcion == "2":
                    selected_presentacion = self._buscar_presentacion_por_proveedor()
                elif opcion == "3":
                    selected_presentacion = self._buscar_presentacion_por_barcode()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")
                    continue

                if selected_presentacion:
                    break # Salir del bucle de búsqueda si se seleccionó uno
                else:
                    # Si no se seleccionó nada (cancelado dentro del buscador)
                    continue

            presentacion_id = selected_presentacion["id"]
            producto_nombre = selected_presentacion["producto_nombre"]
            presentacion_nombre = selected_presentacion["nombre_presentacion"]
            stock_actual = selected_presentacion["stock_actual"]
            stock_minimo = selected_presentacion["stock_minimo"]

            clear()
            show_logo()
            console.print(f"\n[bold cyan]📦 Actualizando Stock de:[/bold cyan] [green]{producto_nombre}[/green]")
            console.print(f"Presentación: [magenta]{presentacion_nombre}[/magenta]")
            console.print(f"Stock actual: [yellow]{stock_actual}[/yellow]")
            console.print(f"Stock mínimo: [yellow]{stock_minimo}[/yellow]\n")

            cantidad_str = input_prompt("Ingrese la cantidad a agregar (use negativo para restar)")
            try:
                cantidad = float(cantidad_str)
            except ValueError:
                mostrar_error("Cantidad inválida. Debe ser un número.")
                input("Presione Enter...")
                return
            
            nuevo_stock = stock_actual + cantidad
            
            nuevo_stock_minimo_str = input_prompt(f"Nuevo Stock Mínimo (actual: {stock_minimo}). ENTER para mantener.", default=str(stock_minimo))
            try:
                nuevo_stock_minimo = float(nuevo_stock_minimo_str)
                if nuevo_stock_minimo < 0:
                    mostrar_error("El stock mínimo no puede ser negativo.")
                    input("Presione Enter...")
                    return
                self.presentaciones_repo.actualizar_stock_y_minimo(presentacion_id, nuevo_stock, nuevo_stock_minimo)
                mostrar_exito(f"Stock actualizado correctamente.")
            except ValueError:
                self.presentaciones_repo.actualizar_stock_y_minimo(presentacion_id, nuevo_stock, stock_minimo)
                mostrar_exito(f"Stock actualizado (mínimo sin cambios).")

            input("Presione Enter para continuar...")

        except BackException:
            return
        except MainMenuException:
            return "main"
        except Exception as e:
            mostrar_error(f"Error al agregar stock: {e}")
            input("Presione Enter...")

    # =============================
    # MÉTODOS DE BÚSQUEDA ESPECÍFICOS
    # =============================

    def _buscar_presentacion_por_nombre(self):
        busqueda = input_prompt("Ingrese el nombre del producto o presentación a buscar")
        if not busqueda: return None
        
        all_products = self.productos_repo.obtener_todos()
        coincidencias = []
        
        for prod in all_products:
            if busqueda.lower() in prod["nombre"].lower():
                presentaciones = self.presentaciones_repo.obtener_por_producto_id(prod["id"])
                for pres in presentaciones:
                    p_dict = dict(pres)
                    p_dict["producto_nombre"] = prod["nombre"]
                    coincidencias.append(p_dict)
            else:
                # Buscar también en el nombre de la presentación
                presentaciones = self.presentaciones_repo.obtener_por_producto_id(prod["id"])
                for pres in presentaciones:
                    if busqueda.lower() in pres["nombre_presentacion"].lower():
                        p_dict = dict(pres)
                        p_dict["producto_nombre"] = prod["nombre"]
                        coincidencias.append(p_dict)
        
        if not coincidencias:
            mostrar_advertencia(f"No se encontraron resultados para '{busqueda}'")
            input("Presione Enter...")
            return None
            
        return self._mostrar_tabla_seleccion(coincidencias, "Resultados de Búsqueda")

    def _buscar_presentacion_por_proveedor(self):
        proveedores = self.proveedores_repo.obtener_todos()
        if not proveedores:
            mostrar_error("No hay proveedores registrados.")
            input("Presione Enter...")
            return None
            
        table = Table(title="Proveedores", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan")
        table.add_column("Nombre", style="green")
        for p in proveedores:
            table.add_row(str(p["id"]), p["nombre"])
        console.print(table)
        
        prov_id_str = input_prompt("ID del proveedor")
        if not prov_id_str.isdigit(): return None
        
        presentaciones_prov = self.rel_repo.obtener_presentaciones_por_proveedor(int(prov_id_str))
        if not presentaciones_prov:
            mostrar_advertencia("Este proveedor no tiene presentaciones asignadas.")
            input("Presione Enter...")
            return None
            
        return self._mostrar_tabla_seleccion(presentaciones_prov, f"Presentaciones del Proveedor")

    def _buscar_presentacion_por_barcode(self):
        barcode = scan_barcode()
        if not barcode: return None
        
        mostrar_info(f"Buscando código localmente: {barcode}...")
        pres = self.presentaciones_repo.obtener_por_codigo(barcode)
        
        if not pres:
            mostrar_error("Código no encontrado en la base de datos local.")
            input("Presione Enter...")
            return None
            
        producto = self.productos_repo.obtener_por_id(pres["producto_id"])
        pres_dict = dict(pres)
        pres_dict["producto_nombre"] = producto["nombre"]
        return pres_dict

    def _mostrar_tabla_seleccion(self, items, titulo):
        clear()
        table = Table(title=titulo, box=box.ROUNDED, expand=True)
        table.add_column("ID", justify="center", style="cyan", width=8)
        table.add_column("Producto", style="green bold", ratio=4)
        table.add_column("Presentación", style="magenta", ratio=3)
        table.add_column("Unidad", style="yellow", ratio=1)
        table.add_column("Stock", justify="right", ratio=1)

        current_product = ""
        first_row = True
        for p in items:
            if p.get("producto_nombre") != current_product:
                if not first_row:
                    table.add_section()
                first_row = False
                current_product = p.get("producto_nombre", "N/A")
                
                table.add_row(
                    f"[bold cyan]{p['id']}[/bold cyan]",
                    f"[bold green]{current_product}[/bold green]",
                    p["nombre_presentacion"],
                    p["unidad_medida"],
                    str(p["stock_actual"])
                )
            else:
                table.add_row(
                    str(p["id"]),
                    "", # Producto vacío para agrupar
                    p["nombre_presentacion"],
                    p["unidad_medida"],
                    str(p["stock_actual"])
                )
        console.print(table)
        
        id_str = input_prompt("ID de la presentación seleccionada (ENTER para cancelar)")
        if not id_str.isdigit(): return None
        
        selected_id = int(id_str)
        return next((p for p in items if p["id"] == selected_id), None)

    # =============================
    # MÉTODOS AUXILIARES DE SELECCIÓN Y PROCESO
    # =============================

    def _parse_range_input(self, input_str):
        """Parsea entradas tipo '1 2 4-9' o '1,2,4-9' y devuelve una lista de IDs."""
        normalized = input_str.replace(',', ' ')
        parts = normalized.split()
        selected_ids = set()
        for part in parts:
            if '-' in part:
                try:
                    start_str, end_str = part.split('-', 1)
                    start, end = int(start_str), int(end_str)
                    selected_ids.update(range(start, end + 1))
                except ValueError:
                    continue
            else:
                try:
                    selected_ids.add(int(part))
                except ValueError:
                    continue
        return sorted(list(selected_ids))

    def _seleccionar_presentacion(self, solo_sin_proveedor=False, multi=False):
        clear()
        title = "Seleccionar Presentación"
        if solo_sin_proveedor:
            title = "Seleccionar Presentación (Sin Proveedor Asignado)"
        console.print(f"[bold cyan]{title}[/bold cyan]\n")

        # --- Filtro de Búsqueda ---
        filtro = input_prompt("Filtrar por nombre o código (Opcional, ENTER para ver últimos 100)")
        
        # --- Consulta Eficiente Unificada (JOIN en SQL) ---
        limite_config = self.config.get_limite_busqueda()
        presentaciones_con_info = self.presentaciones_repo.obtener_con_info_producto_filtrado(
            termino_busqueda=filtro,
            solo_sin_proveedor=solo_sin_proveedor,
            limite=limite_config
        )
        
        if not presentaciones_con_info:
            mostrar_advertencia("No se encontraron productos con los criterios ingresados.")
            input("Presione Enter...")
            return None

        # Formatear proveedores_nombres para que no sea None y se vea bien
        for p in presentaciones_con_info:
            if not p["proveedores_nombres"]:
                p["proveedores_nombres"] = "[red]Sin Proveedor[/red]"

        # --- Visualización por Partes (Paginación) ---
        page_size = 20
        total_items = len(presentaciones_con_info)
        selected_items_final = []

        for start_idx in range(0, total_items, page_size):
            end_idx = min(start_idx + page_size, total_items)
            chunk = presentaciones_con_info[start_idx:end_idx]
            
            clear()
            show_logo()
            status_text = f" (Mostrando {start_idx+1}-{end_idx} de {total_items})"
            if total_items >= limite_config and not filtro:
                status_text += f" [yellow]- Ver últimos {limite_config}[/yellow]"
                
            console.print(f"[bold cyan]{title}[/bold cyan]{status_text}\n")
            
            table = Table(box=box.ROUNDED, expand=True)
            table.add_column("ID", justify="center", style="cyan", width=8)
            table.add_column("Producto", style="green bold", ratio=3)
            table.add_column("Presentación", style="magenta", ratio=3)
            table.add_column("Unidad", style="yellow", ratio=1)
            table.add_column("Stock", justify="right", ratio=1)
            table.add_column("Proveedores Actuales", style="blue", ratio=3)

            current_prod_name = ""
            first_row_in_chunk = True
            for p in chunk:
                if p["producto_nombre"] != current_prod_name:
                    if not first_row_in_chunk:
                        table.add_section()
                    first_row_in_chunk = False
                    current_prod_name = p["producto_nombre"]
                    
                    table.add_row(
                        f"[bold cyan]{p['id']}[/bold cyan]",
                        f"[bold green]{current_prod_name}[/bold green]",
                        p["nombre_presentacion"],
                        p["unidad_medida"],
                        str(p["stock_actual"]),
                        p["proveedores_nombres"]
                    )
                else:
                    table.add_row(
                        str(p["id"]),
                        "", # Producto vacío para agrupación
                        p["nombre_presentacion"],
                        p["unidad_medida"],
                        str(p["stock_actual"]),
                        p["proveedores_nombres"]
                    )
            console.print(table)

            prompt = "IDs a seleccionar (ej: 1 2 4-9), 'N' para Siguiente Página, 'S' para salir" if total_items > end_idx else "IDs a seleccionar (ej: 1 2 4-9), 'S' para salir"
            res = input_prompt(prompt).strip().upper()

            if res == 'S':
                break
            elif res == 'N' and total_items > end_idx:
                continue
            elif res:
                # Procesar IDs
                if multi:
                    parsed_ids = self._parse_range_input(res)
                    # Buscar en toda la lista de los resultados ya filtrados
                    found = [p for p in presentaciones_con_info if p["id"] in parsed_ids]
                    if found:
                        selected_items_final.extend(found)
                        if input_prompt("¿Desea seleccionar más de otra página? (S/N)", default="N").upper() == 'S':
                            continue
                        break
                else:
                    if res.isdigit():
                        selected_id = int(res)
                        selected_item = next((p for p in presentaciones_con_info if p["id"] == selected_id), None)
                        if selected_item:
                            return selected_item
                        else:
                            mostrar_error("ID no encontrado en los resultados actuales.")
                            input("Presione Enter...")
                    else:
                        mostrar_error("Entrada inválida.")
                        input("Presione Enter...")
                
            if selected_items_final:
                break
        
        if multi:
            return selected_items_final if selected_items_final else None
        return None

    # =============================
    # ASIGNAR PROVEEDOR A PRESENTACIÓN
    # =============================
    @admin_required
    def asignar_proveedor(self):
        try:
            clear()
            show_logo()
            console.print("\n[bold cyan]Asignar proveedor a presentación[/bold cyan]\n")

            # Permitir elegir presentaciones que ya tengan proveedor para agregar más
            selected_items = self._seleccionar_presentacion(solo_sin_proveedor=False, multi=True)
            if not selected_items:
                return

            proveedores = self.proveedores_repo.obtener_todos()
            if not proveedores:
                mostrar_error("No hay proveedores registrados.")
                input("Presione Enter...")
                return

            table_p = Table(title="Proveedores Disponibles", box=box.ROUNDED)
            table_p.add_column("ID", justify="center", style="cyan")
            table_p.add_column("Nombre", style="green")
            for p in proveedores:
                table_p.add_row(str(p["id"]), p["nombre"])

            console.print(table_p)
            proveedor_id_str = input_prompt("ID del proveedor a asignar a los productos seleccionados")

            if not proveedor_id_str.isdigit():
                mostrar_error("ID inválido")
                input("Presione Enter...")
                return

            proveedor_id = int(proveedor_id_str)
            proveedor_obj = self.proveedores_repo.obtener_por_id(proveedor_id)
            if not proveedor_obj:
                mostrar_error("Proveedor no encontrado.")
                input("Presione Enter...")
                return

            count = 0
            for item in selected_items:
                # El repo usa INSERT OR IGNORE, así que es seguro
                self.rel_repo.asignar(item["id"], proveedor_id)
                count += 1

            mostrar_exito(f"Se vinculó el proveedor '{proveedor_obj['nombre']}' a {count} presentaciones.")
            mostrar_info("Ahora estas presentaciones pueden tener precios específicos para este proveedor.")
            input("Presione Enter...")

        except Exception as e:
            mostrar_error(f"Error al asignar proveedor: {e}")
            input("Presione Enter...")

    # =============================
    # REGISTRAR PRECIO
    # =============================
    @role_required(['admin', 'financiero'])
    def registrar_precio(self):
        try:
            while True:
                clear()
                show_logo()
                console.print("\n[bold cyan]💰 Registrar nuevo precio de presentación[/bold cyan]\n")
                
                console.print("¿Cómo desea localizar el producto?")
                console.print("[ 1 ] Buscar por Nombre")
                console.print("[ 2 ] Buscar por Proveedor")
                console.print("[ 3 ] Escanear Código de Barras")
                opcion_salida()
                
                opcion = input_prompt("Seleccione una opción")
                
                selected_presentacion = None
                if opcion == "1":
                    selected_presentacion = self._buscar_presentacion_por_nombre()
                elif opcion == "2":
                    selected_presentacion = self._buscar_presentacion_por_proveedor()
                elif opcion == "3":
                    selected_presentacion = self._buscar_presentacion_por_barcode()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")
                    continue

                if selected_presentacion:
                    break
                else:
                    continue
            
            presentacion_id = selected_presentacion["id"]
            presentacion_name = selected_presentacion["nombre_presentacion"]
    
            proveedores = self.rel_repo.obtener_proveedores(presentacion_id)
    
            if not proveedores:
                mostrar_advertencia(f"La presentación '{presentacion_name}' no tiene proveedores asignados.")
                input("Presione Enter...")
                return
    
            table = Table(title=f"Proveedores asignados a '{presentacion_name}'", box=box.ROUNDED, expand=True)
            table.add_column("ID", justify="center", style="cyan", ratio=1)
            table.add_column("Nombre", style="green", ratio=9)
    
            for p in proveedores:
                table.add_row(str(p["id"]), p["nombre"])
    
            console.print(table)
            console.print()
    
            proveedor_id_str = input_prompt("ID del proveedor")
    
            if not proveedor_id_str.isdigit():
                mostrar_error("ID inválido")
                input("Presione Enter...")
                return
    
            proveedor_id = int(proveedor_id_str)
            
            # Verificar que el proveedor seleccionado esté realmente asignado
            if not any(p["id"] == proveedor_id for p in proveedores):
                mostrar_error("El proveedor seleccionado no está asignado a esta presentación.")
                input("Presione Enter...")
                return
    
            precio_str = input_prompt("Nuevo precio")
            try:
                precio = float(precio_str)
                if precio < 0:
                    mostrar_error("El precio no puede ser negativo.")
                    input("Presione Enter...")
                    return
            except ValueError:
                mostrar_error("Precio inválido.")
                input("Presione Enter...")
                return
    
            self.precios_repo.registrar_precio(presentacion_id, proveedor_id, precio)
    
            mostrar_exito(f"Precio registrado correctamente para '{presentacion_name}'")
            input("Presione Enter...")
    
        except BackException:
            return
        except MainMenuException:
            return "main"
        except Exception as e:
            mostrar_error(f"Error: {e}")
            input("Presione Enter...")

    # =============================
    # ELIMINAR PRESENTACIONES SIN PROVEEDOR
    # =============================
    @admin_required
    def eliminar_presentaciones_sin_proveedor(self):
        try:
            clear()
            show_logo()
            console.print("\n[bold red]Eliminar Presentaciones sin Proveedor[/bold red]\n")

            selected_items = self._seleccionar_presentacion(solo_sin_proveedor=True, multi=True)
            if not selected_items:
                return

            console.print(f"\n[bold red]ATENCIÓN:[/bold red] Se eliminarán [bold]{len(selected_items)}[/bold] presentaciones.")
            confirm = input_prompt("¿Está seguro de continuar? Escriba 'SI' para confirmar")

            if confirm.upper() != "SI":
                mostrar_advertencia("Operación cancelada.")
                input("Presione Enter...")
                return

            count = 0
            for item in selected_items:
                self.presentaciones_repo.eliminar(item["id"])
                count += 1

            mostrar_exito(f"Se han eliminado {count} presentaciones correctamente.")
            input("Presione Enter...")

        except Exception as e:
            mostrar_error(f"Error al eliminar presentaciones: {e}")
            input("Presione Enter...")

    # =============================
    # VER PRODUCTOS POR PROVEEDOR
    # =============================
    def _ver_productos_por_proveedor(self):
        try:
            clear()
            show_logo()
            console.print("\n[bold cyan]Ver Productos por Proveedor[/bold cyan]\n")
    
            proveedores = self.proveedores_repo.obtener_todos()
    
            if not proveedores:
                mostrar_advertencia("No hay proveedores registrados.")
                input("Presione Enter...")
                return
    
            table_prov = Table(title="Proveedores", box=box.ROUNDED)
            table_prov.add_column("ID", justify="center", style="cyan")
            table_prov.add_column("Nombre", style="green")
    
            for pr in proveedores:
                table_prov.add_row(str(pr["id"]), pr["nombre"])
    
            console.print(table_prov)
            console.print()
    
            proveedor_id_str = input_prompt("Ingrese ID del proveedor para ver sus productos")
    
            if not proveedor_id_str.isdigit():
                mostrar_error("ID inválido.")
                input("Presione Enter...")
                return
    
            proveedor_id = int(proveedor_id_str)
            proveedor = self.proveedores_repo.obtener_por_id(proveedor_id)
    
            if not proveedor:
                mostrar_error("Proveedor no encontrado.")
                input("Presione Enter...")
                return
    
            productos_base = self.productos_repo.obtener_productos_por_proveedor(proveedor_id)
    
            if not productos_base:
                mostrar_advertencia(f"No hay productos asociados al proveedor '{proveedor['nombre']}'.")
                input("Presione Enter...")
                return
    
            table_prod_prov = Table(title=f"Catálogo Unificado - Proveedor: {proveedor['nombre']}", box=box.ROUNDED, expand=True)
            table_prod_prov.add_column("ID", justify="center", style="cyan", width=6)
            table_prod_prov.add_column("Producto", style="green", ratio=3)
            table_prod_prov.add_column("Presentación", style="magenta", ratio=3)
            table_prod_prov.add_column("Unidad", style="yellow", ratio=1)
            table_prod_prov.add_column("Stock", justify="right", ratio=1)
            table_prod_prov.add_column("Mínimo", justify="right", ratio=1)
            table_prod_prov.add_column("Equiv.", justify="right", ratio=1)
            table_prod_prov.add_column("Código", style="blue", ratio=2)
    
            first_product = True
            for p_base in productos_base:
                presentaciones = self.presentaciones_repo.obtener_por_producto_id(p_base["id"])
                
                # Filtrar presentaciones por este proveedor
                pres_filtradas = []
                for pres in presentaciones:
                    provs_pres = self.rel_repo.obtener_proveedores(pres["id"])
                    if any(pr["id"] == proveedor_id for pr in provs_pres):
                        pres_filtradas.append(pres)
                
                if not pres_filtradas:
                    continue

                # Añadir sección divisoria entre productos
                if not first_product:
                    table_prod_prov.add_section()
                first_product = False

                first_pres_row = True
                for pres in pres_filtradas:
                    stock_style = "green"
                    if pres["stock_actual"] < pres["stock_minimo"]:
                        stock_style = "bold red"

                    if first_pres_row:
                        table_prod_prov.add_row(
                            f"[bold green]{pres['id']}[/bold green]",
                            f"[bold green]{p_base['nombre']}[/bold green]",
                            pres["nombre_presentacion"],
                            pres["unidad_medida"],
                            f"[{stock_style}]{pres['stock_actual']}[/{stock_style}]",
                            str(pres["stock_minimo"]),
                            str(pres["cantidad_equivalente"]),
                            pres["codigo"] if pres["codigo"] else "N/A"
                        )
                        first_pres_row = False
                    else:
                        table_prod_prov.add_row(
                            str(pres["id"]),
                            "", # Nombre de producto vacío para filas subsiguientes
                            pres["nombre_presentacion"],
                            pres["unidad_medida"],
                            f"[{stock_style}]{pres['stock_actual']}[/{stock_style}]",
                            str(pres["stock_minimo"]),
                            str(pres["cantidad_equivalente"]),
                            pres["codigo"] if pres["codigo"] else "N/A"
                        )
            console.print(table_prod_prov)
            input("\nPresione Enter para volver...")
    
        except Exception as e:
            mostrar_error(f"Error: {e}")
            input("Presione Enter...")
