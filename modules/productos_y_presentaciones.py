# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console
from rich.panel import Panel
from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito, scan_barcode
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.productos_repo import ProductosRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.repositories.precios_repo import PreciosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
from core.config_manager import ConfigManager
from modules.proveedores import ProveedoresModule # Import ProveedoresModule
import requests
import math
import difflib
console = Console()

class ProductosYPresentacionesModule:

    def __init__(self):
        self.productos_repo = ProductosRepository()
        self.presentaciones_repo = PresentacionesRepository()
        self.precios_repo = PreciosRepository()
        self.proveedores_repo = ProveedoresRepository()
        self.rel_repo = PresentacionProveedorRepository()
        self.config = ConfigManager()

    def _parse_selection_input(self, input_str):
        """Parsea entradas tipo '1 2 4-9' o '1,2,4-9' y devuelve una lista de IDs únicos."""
        selected_ids = set()
        normalized_input = input_str.replace(" ", ",").replace(",,", ",")
        parts = normalized_input.split(',')
        for part in parts:
            if not part.strip(): continue
            if '-' in part:
                try:
                    start, end = map(int, part.split('-'))
                    selected_ids.update(range(start, end + 1))
                except ValueError: continue
            else:
                try:
                    selected_ids.add(int(part))
                except ValueError: continue
        return sorted(list(selected_ids))

    def _validar_duplicados(self, nombre):
        """
        Verifica si ya existe un producto con el mismo nombre o similar.
        Retorna True si el producto puede registrarse, False si no.
        """
        productos_existentes = self.productos_repo.obtener_todos()
        nombre_normalizado = nombre.strip().lower()
        
        similares = []
        for p in productos_existentes:
            existente_nom = p["nombre"].strip().lower()
            
            # 1. Coincidencia Exacta
            if existente_nom == nombre_normalizado:
                mostrar_error(f"Ya existe un producto con el nombre exacto: '{p['nombre']}'.")
                input("Presione Enter para cancelar...")
                return False
                
            # 2. Coincidencia Similar (Usa difflib para calcular ratio de similitud)
            similitud = difflib.SequenceMatcher(None, nombre_normalizado, existente_nom).ratio()
            if similitud > 0.7: # Umbral del 70% de similitud
                similares.append(p["nombre"])
        
        if similares:
            clear()
            show_logo()
            mostrar_advertencia(f"Se encontraron productos similares al que desea registrar:")
            for s in similares:
                console.print(f" - [bold yellow]{s}[/bold yellow]")
            
            confirm = input_prompt(f"\n¿Está seguro de que desea registrar '{nombre}' como un producto nuevo? (S/N)", default="N")
            if confirm.upper() != "S":
                return False
                
        return True

    def menu(self):
        while True:
            clear()
            show_logo()
            print("\nGestión de Productos y Presentaciones\n")

            opcion_menu([1], "Ver por proveedor")
            opcion_menu([2], "Agregar Producto y Presentación")
            opcion_menu([3], "Editar Producto y/o Presentaciones")
            opcion_menu([4], "Eliminar Producto")
            opcion_menu([5], "Buscar Producto por Código de Barras (Local)")
            opcion_menu([6], "Agregar Producto por Código de Barras (Online)")
            opcion_salida()
            print()

            try:
                opcion = input_prompt("Seleccione una opción")

                if opcion == "1":
                    self.ver_por_proveedor()
                elif opcion == "2":
                    self.agregar_producto_y_presentacion()
                elif opcion == "3":
                    self.editar_producto_o_presentacion()
                elif opcion == "4":
                    self.eliminar_producto()
                elif opcion == "5":
                    self.buscar_por_codigo_barras()
                elif opcion == "6":
                    self.agregar_por_codigo_barras()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida")
                    input("Presione Enter...")

            except BackException:
                return
            except MainMenuException:
                return "main"
            except Exception as e:
                mostrar_error(f"Error en el módulo de Productos y Presentaciones: {e}")
                input("Presione Enter...")

    def ver_productos_y_presentaciones(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]Listado de Productos y sus Presentaciones[/bold cyan]\n")

        productos = self.productos_repo.obtener_todos()

        if not productos:
            mostrar_advertencia("No hay productos registrados.")
            input("Presione Enter...")
            return

        table = Table(title="Productos y Presentaciones", box=box.ROUNDED, expand=True)
        table.add_column("N.º Prod.", justify="center", style="cyan", ratio=1)
        table.add_column("Producto", style="green", ratio=3)
        table.add_column("Rend.", justify="right", style="yellow", ratio=1)
        table.add_column("Descripción", ratio=3)
        table.add_column("ID Pres", justify="center", style="magenta", ratio=1)
        table.add_column("Presentación", style="yellow", ratio=3)
        table.add_column("Unidad", style="blue", ratio=1)
        table.add_column("Equiv.", justify="right", ratio=1)
        table.add_column("Código", style="red", ratio=2)

        first_product = True
        for p in productos:
            presentaciones = self.presentaciones_repo.obtener_por_producto_id(p["id"])
            
            # Añadir una sección divisoria entre productos
            if not first_product:
                table.add_section()
            first_product = False

            rendimiento_display = f"{p['rendimiento']*100:.0f}%"

            if not presentaciones:
                table.add_row(
                    f"[bold green]{p['numero_producto']:04d}[/bold green]",
                    f"[bold green]{p['nombre']}[/bold green]",
                    rendimiento_display,
                    p["descripcion"] if p["descripcion"] else "N/A",
                    "", "", "", "", "[red]Sin presentaciones[/red]"
                )
                continue

            first_presentation = True
            for pres in presentaciones:
                if first_presentation:
                    table.add_row(
                        f"[bold green]{p['numero_producto']:04d}[/bold green]",
                        f"[bold green]{p['nombre']}[/bold green]",
                        rendimiento_display,
                        p["descripcion"] if p["descripcion"] else "N/A",
                        str(pres["id"]),
                        pres["nombre_presentacion"],
                        pres["unidad_medida"],
                        str(pres["cantidad_equivalente"]),
                        pres["codigo"] if pres["codigo"] else "N/A"
                    )
                    first_presentation = False
                else:
                    table.add_row(
                        "", "", "", "", # Celdas vacías para detalles del producto
                        str(pres["id"]),
                        pres["nombre_presentacion"],
                        pres["unidad_medida"],
                        str(pres["cantidad_equivalente"]),
                        pres["codigo"] if pres["codigo"] else "N/A"
                    )
        
        console.print(table)
        input("Presione Enter...")

    def ver_por_proveedor(self):
        clear()
        show_logo()
        console.print(Panel.fit("[bold cyan]👀 VER PRODUCTOS Y PRESENTACIONES POR PROVEEDOR", border_style="cyan"))
    
        proveedor_seleccionado = ProveedoresModule.seleccionar_proveedor()
        if not proveedor_seleccionado:
            return # User cancelled selection
        
        proveedor_id = proveedor_seleccionado["id"]
        proveedor_nombre = proveedor_seleccionado["nombre"]

        presentaciones = self.presentaciones_repo.obtener_presentaciones_por_proveedor(proveedor_id)

        if not presentaciones:
            mostrar_advertencia(f"El proveedor '{proveedor_nombre}' no tiene productos/presentaciones asociados.")
            input("\nPresione Enter para continuar...")
            return

        clear()
        show_logo()
        console.print(Panel.fit(f"[bold green]📦 CATÁLOGO UNIFICADO - PROVEEDOR: {proveedor_nombre.upper()}[/bold green]", border_style="green"))
    
        productos_por_id = {
            producto["id"]: producto
            for producto in self.productos_repo.obtener_todos()
        }
        table = Table(box=box.ROUNDED, expand=True)
        table.add_column("N.º Prod.", justify="center", style="cyan", width=8)
        table.add_column("N.º Pres.", justify="center", style="magenta", width=8)
        table.add_column("Producto", style="magenta", ratio=3)
        table.add_column("Presentación", style="bright_blue", ratio=3)
        table.add_column("Unidad", style="bright_cyan", ratio=1)
        table.add_column("Stock", justify="right", style="green", ratio=1)
        table.add_column("Mínimo", justify="right", style="yellow", ratio=1)
        table.add_column("Equiv.", justify="right", ratio=1)
        table.add_column("Código", style="green", ratio=2)

        for pres in presentaciones:
            stock_style = "green"
            if pres["stock_actual"] < pres["stock_minimo"]:
                stock_style = "bold red"
                
            producto = productos_por_id.get(pres["producto_id"])
            numero_producto = producto["numero_producto"] if producto else "—"
            table.add_row(
                str(numero_producto),
                str(pres["id"]),
                pres["nombre_producto"],
                pres["nombre_presentacion"],
                pres["unidad_medida"],
                f"[{stock_style}]{pres['stock_actual']}[/{stock_style}]",
                str(pres["stock_minimo"]),
                str(pres["cantidad_equivalente"]),
                pres["codigo"] if pres["codigo"] else "N/A"
            )
        
        console.print(table)
        input("\nPresione Enter para continuar...")
    
    def agregar_producto_y_presentacion(self):
        try:
            clear()
            show_logo()
            console.print("\n[bold cyan]Agregar Nuevo Producto y su Presentación[/bold cyan]\n")

            nombre_producto = input_prompt("Nombre del Producto")
            if not nombre_producto:
                mostrar_error("El nombre del producto no puede estar vacío.")
                input("Presione Enter...")
                return

            # Validar duplicados o similares
            if not self._validar_duplicados(nombre_producto):
                return

            descripcion_producto = input_prompt("Descripción del Producto (opcional)", default="")

            rendimiento_str = input_prompt("Factor de Rendimiento (0.0 a 1.0, donde 1.0 es 100% de aprovechamiento)", default="1.0")
            try:
                rendimiento = float(rendimiento_str)
                if not (0 < rendimiento <= 1.0):
                    mostrar_advertencia("El rendimiento debe estar entre 0.01 y 1.0. Se usará 1.0 por defecto.")
                    rendimiento = 1.0
            except ValueError:
                mostrar_advertencia("Entrada inválida. Se usará 1.0 por defecto.")
                rendimiento = 1.0

            # 1. Crear el producto base
            producto_id = self.productos_repo.crear(nombre_producto, descripcion_producto if descripcion_producto else None, rendimiento=rendimiento)
            producto_creado = self.productos_repo.obtener_por_id(producto_id)
            mostrar_exito(f"Producto '{nombre_producto}' creado con el número {producto_creado['numero_producto']:04d}.")

            # 2. Solicitar la primera presentación para este producto (solo definición)
            console.print("\n[bold cyan]Ahora cree la primera presentación para este producto (solo definición).[/bold cyan]\n")
            self._crear_presentacion_definicion(producto_id)

            input("Presione Enter...")
            return

        except BackException:
            return
        except MainMenuException:
            return "main"
        except Exception as e:
            mostrar_error(f"Error al agregar producto y presentación: {e}")
            input("Presione Enter...")

    def _crear_presentacion_definicion(self, producto_id, initial_barcode=None):
        while True:
            try:
                nombre_presentacion = input_prompt("Nombre de la Presentación (ej. 'Caja x 12 unidades')")
                if not nombre_presentacion:
                    mostrar_error("El nombre de la presentación no puede estar vacío.")
                    continue

                unidades = self.config.get_unidades()
                if not unidades:
                    mostrar_error("No hay unidades de medida configuradas. Configure las unidades en el módulo de Configuración.")
                    input("Presione Enter...")
                    return

                console.print("\n[bold]Seleccione unidad de medida para esta presentación:[/bold]\n")
                for i, u in enumerate(unidades, 1):
                    console.print(f"[ {i} ] {u}")

                opcion_unidad = input_prompt("Seleccione número")
                if not opcion_unidad.isdigit() or int(opcion_unidad) < 1 or int(opcion_unidad) > len(unidades):
                    mostrar_error("Opción de unidad inválida.")
                    continue
                unidad_medida = unidades[int(opcion_unidad) - 1]

                cantidad_equivalente_str = input_prompt(f"Cantidad que representa esta presentación en '{unidad_medida}' (ej. '12' si es una caja de 12 unidades)", default="1.0")
                try:
                    cantidad_equivalente = float(cantidad_equivalente_str)
                    if cantidad_equivalente <= 0:
                        mostrar_error("La cantidad equivalente debe ser mayor que 0.")
                        continue
                except ValueError:
                    mostrar_error("La cantidad equivalente debe ser un número.")
                    continue
                
                # Use initial_barcode if provided, otherwise prompt
                if initial_barcode:
                    codigo_presentacion = input_prompt(f"Código de barras/SKU para esta presentación (opcional) (Sugerido: '{initial_barcode}')", default=initial_barcode)
                else:
                    codigo_presentacion = input_prompt("Código de barras/SKU para esta presentación (opcional)", default="")

                codigo_to_store = codigo_presentacion if codigo_presentacion else None

                # Crear la presentación y configurar opcionalmente proveedor y costo inicial.
                presentacion_id = self.presentaciones_repo.crear(
                    producto_id,
                    nombre_presentacion,
                    unidad_medida,
                    cantidad_equivalente,
                    codigo=codigo_to_store
                )
                mostrar_exito(f"Presentación '{nombre_presentacion}' creada exitosamente para el producto.")
                try:
                    self._asignar_proveedor_y_precio(presentacion_id)
                except (BackException, MainMenuException):
                    raise
                except Exception as e:
                    mostrar_error(f"La presentación se creó, pero no se pudo configurar el proveedor o costo: {e}")
                return presentacion_id

            except BackException:
                raise # Re-raise to be caught by the calling function's try-except
            except MainMenuException:
                raise # Re-raise
            except Exception as e:
                mostrar_error(f"Error al crear presentación: {e}")
                input("Presione Enter...")
                # Continue loop to re-attempt creating presentation for the same product

    def _asignar_proveedor_y_precio(self, presentacion_id):
        """Asigna un proveedor a una presentación y registra su costo inicial opcional."""
        proveedores = self.proveedores_repo.obtener_todos()
        console.print("\n[bold cyan]Proveedor y costo de compra[/bold cyan]")
        if proveedores:
            table = Table(title="Proveedores disponibles", box=box.ROUNDED)
            table.add_column("ID", justify="center", style="cyan")
            table.add_column("Nombre", style="green")
            table.add_column("Teléfono", style="white")
            for proveedor in proveedores:
                table.add_row(str(proveedor["id"]), proveedor["nombre"], proveedor["telefono"])
            console.print(table)
        else:
            mostrar_info("Aún no hay proveedores registrados.")

        seleccion = input_prompt(
            "ID del proveedor, N para crear uno nuevo o 0 para omitir",
            default="0"
        ).strip()

        if seleccion == "0":
            return

        if seleccion.lower() in ("n", "nuevo"):
            nombre = input_prompt("Nombre del nuevo proveedor").strip()
            telefono = input_prompt("Teléfono del proveedor").strip()
            if not nombre or not telefono:
                mostrar_error("El nombre y el teléfono son obligatorios. Puede asignarlo después desde la edición.")
                return

            proveedor = self.proveedores_repo.obtener_por_nombre(nombre)
            if proveedor:
                mostrar_info(f"Ya existe el proveedor '{proveedor['nombre']}'. Se utilizará ese registro.")
                proveedor_id = proveedor["id"]
            else:
                direccion = input_prompt("Dirección (opcional)", default="")
                email = input_prompt("Email (opcional)", default="")
                proveedor_id = self.proveedores_repo.crear(
                    nombre, telefono,
                    direccion if direccion else None,
                    email if email else None
                )
                mostrar_exito(f"Proveedor '{nombre}' registrado correctamente.")
        else:
            if not seleccion.isdigit():
                mostrar_error("Selección de proveedor inválida. La presentación quedó creada; puede asignarlo después.")
                return
            proveedor = self.proveedores_repo.obtener_por_id(int(seleccion))
            if not proveedor:
                mostrar_error("Proveedor no encontrado. La presentación quedó creada; puede asignarlo después.")
                return
            proveedor_id = proveedor["id"]

        self.rel_repo.asignar(presentacion_id, proveedor_id)
        proveedor = self.proveedores_repo.obtener_por_id(proveedor_id)
        mostrar_exito(f"Proveedor '{proveedor['nombre']}' asignado a la presentación.")

        moneda = self.config.get_moneda()
        while True:
            precio_str = input_prompt(
                f"Costo de compra de esta presentación ({moneda}); ENTER para registrarlo después",
                default=""
            ).strip()
            if not precio_str:
                return
            try:
                precio = float(precio_str)
                if not math.isfinite(precio) or precio <= 0:
                    raise ValueError
            except ValueError:
                mostrar_error("El costo debe ser un número válido mayor que cero.")
                continue

            self.precios_repo.registrar_precio(presentacion_id, proveedor_id, precio)
            mostrar_exito(f"Costo {moneda} {precio:.2f} registrado para {proveedor['nombre']}.")
            return

    def editar_producto_o_presentacion(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]Editar Producto y/o Presentaciones[/bold cyan]\n")
            
            # --- Fase 1: Selección de Filtro ---
            console.print("¿Cómo desea buscar el producto a editar?")
            console.print("[ 1 ] Ver todos los productos (Sin filtro)")
            console.print("[ 2 ] Filtrar por Proveedor")
            console.print("[ 3 ] Buscar por Nombre de Producto")
            console.print("[ 4 ] Buscar por Código de Barras")
            console.print("[ 5 ] Buscar por Número de Producto")
            opcion_salida()
            
            sel_filtro = input_prompt("Seleccione una opción")
            
            productos = []
            proveedor_id_filtro = None
            
            if sel_filtro == "1":
                productos = self.productos_repo.obtener_todos()
            elif sel_filtro == "2":
                proveedor_sel = ProveedoresModule.seleccionar_proveedor()
                if not proveedor_sel: continue
                proveedor_id_filtro = proveedor_sel["id"]
                productos = self.productos_repo.obtener_productos_por_proveedor(proveedor_id_filtro)
            elif sel_filtro == "3":
                termino = input_prompt("Ingrese el nombre del producto a buscar").strip().lower()
                if not termino:
                    mostrar_advertencia("Término de búsqueda vacío.")
                    continue
                todos_productos = self.productos_repo.obtener_todos()
                # Filtrar en memoria por nombre (case-insensitive)
                productos = [p for p in todos_productos if termino in p['nombre'].lower()]
            elif sel_filtro == "5":
                numero_str = input_prompt("Ingrese el número de producto")
                try:
                    numero = int(numero_str)
                    producto = self.productos_repo.obtener_por_numero(numero)
                except (TypeError, ValueError):
                    producto = None
                if not producto:
                    mostrar_error("No se encontró un producto con ese número.")
                    input("Presione Enter...")
                    continue
                productos = [producto]
            elif sel_filtro == "4":
                barcode = scan_barcode()
                if not barcode:
                    continue
                pres = self.presentaciones_repo.obtener_por_codigo(barcode)
                if not pres:
                    mostrar_error(f"El código '{barcode}' no está registrado localmente.")
                    input("Presione Enter...")
                    continue
                # Si lo encuentra, saltamos directamente a editar ese producto
                self._editar_detalles_producto_y_presentaciones(pres["producto_id"])
                continue # Al terminar de editar, vuelve al menú de búsqueda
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

            # --- Fase 2: Visualización y Selección ---
            while True:
                clear()
                show_logo()
                console.print(f"\n[bold green]Seleccione el producto a editar ({len(productos)} encontrados):[/bold green]\n")

                table = Table(box=box.ROUNDED, expand=True)
                table.add_column("N.º", justify="center", style="cyan", width=8)
                table.add_column("Nombre", style="green", ratio=1)
                table.add_column("Descripción", ratio=2)
                table.add_column("Pres.", justify="center", style="magenta")

                first_row = True
                for numero_visible, p in enumerate(productos, start=1):
                    if not first_row:
                        table.add_section()
                    first_row = False
                    
                    pres = self.presentaciones_repo.obtener_por_producto_id(p["id"])
                    table.add_row(
                        f"[bold green]{numero_visible}[/bold green]", 
                        f"[bold green]{p['nombre']}[/bold green]", 
                        p["descripcion"] if p["descripcion"] else "N/A",
                        f"[magenta]{len(pres)}[/magenta]"
                    )
                console.print(table)

                producto_id_str = input_prompt("Ingrese el/los número(s) de producto a editar (ej: 1,3,5-7, 0 para volver)")
                if producto_id_str == "0":
                    break 
                
                selected_ids = self._parse_selection_input(producto_id_str)
                if not selected_ids:
                    mostrar_error("No se ingresaron números de producto válidos.")
                    input("Presione Enter...")
                    continue

                for numero_seleccionado in selected_ids:
                    if numero_seleccionado < 1 or numero_seleccionado > len(productos):
                        mostrar_advertencia(
                            f"El número {numero_seleccionado} no corresponde a la lista actual. Saltando..."
                        )
                        continue

                    # Resolver el número visible al ID interno del registro seleccionado.
                    producto = productos[numero_seleccionado - 1]
                    self._editar_detalles_producto_y_presentaciones(
                        producto["id"], proveedor_id=proveedor_id_filtro
                    )
                
                mostrar_info("Proceso de edición de la selección finalizado.")
                input("Presione Enter...")

    def _editar_detalles_producto_y_presentaciones(self, producto_id, proveedor_id=None):
        while True:
            try:
                clear()
                producto = self.productos_repo.obtener_por_id(producto_id)
                if not producto:
                    mostrar_error("Producto no encontrado.")
                    return

                console.print(f"\n[bold cyan]Editando Producto {producto['numero_producto']:04d}: {producto['nombre']}[/bold cyan]\n")
                console.print("[ 1 ] Editar detalles del producto (Nombre, Descripción)")
                console.print("[ 2 ] Gestionar Presentaciones del producto")
                opcion_salida()

                opcion = input_prompt("Seleccione una opción")

                if opcion == "1":
                    self._editar_solo_detalles_producto(producto)
                elif opcion == "2":
                    self._gestionar_solo_presentaciones_definicion(producto_id, proveedor_id=proveedor_id)
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")

            except BackException:
                return
            except MainMenuException:
                raise
            except Exception as e:
                mostrar_error(f"Error en edición de producto: {e}")
                input("Presione Enter...")

    def _editar_solo_detalles_producto(self, producto):
        clear()
        console.print(f"""
[bold cyan]Editando detalles de: {producto['nombre']}[/bold cyan]
""")
        
        nuevo_nombre = input_prompt("Nuevo Nombre", default=producto["nombre"])
        nueva_descripcion = input_prompt("Nueva Descripción", default=producto["descripcion"] if producto["descripcion"] else "")
        nuevo_rendimiento_str = input_prompt(f"Nuevo Factor de Rendimiento (Actual: {producto['rendimiento']})", default=str(producto["rendimiento"]))

        try:
            nuevo_rendimiento = float(nuevo_rendimiento_str)
            if not (0 < nuevo_rendimiento <= 1.0):
                mostrar_advertencia("El rendimiento debe estar entre 0.01 y 1.0. Se mantendrá el anterior.")
                nuevo_rendimiento = producto["rendimiento"]
        except ValueError:
            mostrar_advertencia("Entrada inválida. Se mantendrá el anterior.")
            nuevo_rendimiento = producto["rendimiento"]

        if nuevo_nombre != producto["nombre"] or nueva_descripcion != (producto["descripcion"] if producto["descripcion"] else "") or nuevo_rendimiento != producto["rendimiento"]:
            self.productos_repo.actualizar(producto["id"], nuevo_nombre, nueva_descripcion if nueva_descripcion else None, rendimiento=nuevo_rendimiento)
            mostrar_exito("Detalles del producto actualizados correctamente.")
        else:
            mostrar_advertencia("No se realizaron cambios en los detalles del producto.")
        input("Presione Enter...")

    def _gestionar_solo_presentaciones_definicion(self, producto_id, proveedor_id=None):
        while True:
            try:
                clear()
                producto = self.productos_repo.obtener_por_id(producto_id)
                if not producto:
                    mostrar_error("Producto no encontrado.")
                    return

                console.print(f"\n[bold cyan]Gestionar Presentaciones (Definición) para: {producto['nombre']}[/bold cyan]\n")
                
                presentaciones = self.presentaciones_repo.obtener_por_producto_id(producto_id)
                if not presentaciones:
                    mostrar_advertencia("No hay presentaciones registradas for este producto.")
                else:
                    table = Table(title="Presentaciones", box=box.ROUNDED, expand=True)
                    table.add_column("ID", justify="center", style="cyan", ratio=1)
                    table.add_column("Nombre", style="magenta", ratio=4)
                    table.add_column("Unidad", style="yellow", ratio=2)
                    table.add_column("Equiv.", justify="right", ratio=2)
                    table.add_column("Código", style="blue", ratio=3)
                    for p in presentaciones:
                        table.add_row(
                            str(p["id"]),
                            p["nombre_presentacion"],
                            p["unidad_medida"],
                            str(p["cantidad_equivalente"]),
                            p["codigo"] if p["codigo"] else "N/A"
                        )
                    console.print(table)
                
                console.print("""
[ 1 ] Agregar nueva presentación""")
                console.print("[ 2 ] Editar presentación existente")
                console.print("[ 3 ] Eliminar presentación")
                console.print("[ 4 ] Asignar proveedor / actualizar costo")
                opcion_salida()

                opcion = input_prompt("Seleccione una opción")

                if opcion == "1":
                    self._crear_presentacion_definicion(producto_id)
                elif opcion == "2":
                    self._editar_presentacion_definicion_existente(producto_id)
                elif opcion == "3":
                    self._eliminar_presentacion_definicion_existente(producto_id)
                elif opcion == "4":
                    self._establecer_precio_presentacion(producto_id, proveedor_id=proveedor_id)
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")

            except BackException:
                return
            except MainMenuException:
                raise
            except Exception as e:
                mostrar_error(f"Error en gestión de presentaciones: {e}")
                input("Presione Enter...")

    def _establecer_precio_presentacion(self, producto_id, proveedor_id=None):
        clear()
        producto = self.productos_repo.obtener_por_id(producto_id)
        if not producto:
            mostrar_error("Producto no encontrado.")
            input("Presione Enter...")
            return

        presentaciones = self.presentaciones_repo.obtener_por_producto_id(producto_id)
        if not presentaciones:
            mostrar_error("No hay presentaciones registradas para este producto.")
            input("Presione Enter...")
            return

        pres_sel = None
        if len(presentaciones) == 1:
            pres_sel = presentaciones[0]
            pres_id = pres_sel["id"]
            mostrar_info(f"Seleccionada automáticamente la única presentación: {pres_sel['nombre_presentacion']}")
        else:
            moneda = self.config.get_moneda()
            table = Table(title="Presentaciones y Precios Actuales", box=box.ROUNDED, expand=True)
            table.add_column("ID", justify="center", style="cyan")
            table.add_column("Nombre", style="magenta")
            table.add_column("Unidad", style="yellow")
            table.add_column("Último Precio", justify="right", style="green")
            
            for p in presentaciones:
                ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(p["id"])
                precio_display = f"{moneda} {ultimo_precio:.2f}" if ultimo_precio is not None else "N/D"
                table.add_row(
                    str(p["id"]),
                    p["nombre_presentacion"],
                    p["unidad_medida"],
                    precio_display
                )
            console.print(table)

            pres_id_str = input_prompt("Ingrese el ID de la presentación para establecer precio")
            if not pres_id_str.isdigit():
                mostrar_error("ID inválido.")
                input("Presione Enter...")
                return
            
            pres_id = int(pres_id_str)
            pres_sel = next((p for p in presentaciones if p["id"] == pres_id), None)
            if not pres_sel:
                mostrar_error("ID de presentación no válido para este producto.")
                input("Presione Enter...")
                return

        # Seleccionar Proveedor si no viene del filtro
        proveedor_sel_final = None
        if proveedor_id:
            proveedor_sel_final = self.proveedores_repo.obtener_por_id(proveedor_id)
            if proveedor_sel_final:
                mostrar_info(f"Usando proveedor del filtro: [bold green]{proveedor_sel_final['nombre']}[/bold green]")
        
        if not proveedor_sel_final:
            # Intentar ver si tiene un proveedor asignado único
            provs_asociados = self.rel_repo.obtener_proveedores(pres_id)
            if len(provs_asociados) == 1:
                p_dict = dict(provs_asociados[0])
                if input_prompt(f"¿Actualizar precio para '{p_dict['nombre']}'? (S/N)", default="S").upper() == "S":
                    proveedor_sel_final = p_dict
            
            if not proveedor_sel_final:
                proveedor_sel_final = ProveedoresModule.seleccionar_proveedor()
        
        if not proveedor_sel_final:
            return

        moneda = self.config.get_moneda()
        precio_str = input_prompt(f"Ingrese el nuevo precio para '{producto['nombre']} ({pres_sel['nombre_presentacion']})'")
        try:
            nuevo_precio = float(precio_str)
            if nuevo_precio <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Precio inválido. Debe ser un número positivo.")
            input("Presione Enter...")
            return

        try:
            # Registrar relación y precio
            self.rel_repo.asignar(pres_id, proveedor_sel_final["id"])
            self.precios_repo.registrar_precio(pres_id, proveedor_sel_final["id"], nuevo_precio)
            mostrar_exito(f"Precio {moneda} {nuevo_precio:.2f} registrado exitosamente para {proveedor_sel_final['nombre']}.")
        except Exception as e:
            mostrar_error(f"Error al registrar precio: {e}")
        
        input("Presione Enter...")

    def _editar_presentacion_definicion_existente(self, producto_id):
        clear()
        producto = self.productos_repo.obtener_por_id(producto_id)
        if not producto:
            mostrar_error("Producto no encontrado.")
            input("Presione Enter...")
            return

        presentaciones = self.presentaciones_repo.obtener_por_producto_id(producto_id)
        if not presentaciones:
            mostrar_error("No hay presentaciones para editar.")
            input("Presione Enter...")
            return

        presentacion = None
        if len(presentaciones) == 1:
            presentacion = presentaciones[0]
            presentacion_id = presentacion["id"]
            mostrar_info(f"Seleccionada automáticamente la única presentación: [bold magenta]{presentacion['nombre_presentacion']}[/bold magenta]")
        else:
            console.print(f"\n[bold cyan]Editando Presentación (Definición) para: {producto['nombre']}[/bold cyan]\n")
            table = Table(title="Presentaciones Disponibles", box=box.ROUNDED, expand=True)
            table.add_column("ID", justify="center", style="cyan", ratio=1)
            table.add_column("Nombre", style="magenta", ratio=4)
            table.add_column("Unidad", style="yellow", ratio=2)
            table.add_column("Equiv.", justify="right", ratio=2)
            table.add_column("Código", style="blue", ratio=3)
            for p in presentaciones:
                table.add_row(
                    str(p["id"]),
                    p["nombre_presentacion"],
                    p["unidad_medida"],
                    str(p["cantidad_equivalente"]),
                    p["codigo"] if p["codigo"] else "N/A"
                )
            console.print(table)

            presentacion_id_str = input_prompt("Ingrese el ID de la presentación a editar")
            if not presentacion_id_str.isdigit():
                mostrar_error("ID inválido.")
                input("Presione Enter...")
                return
            
            presentacion_id = int(presentacion_id_str)
            presentacion = self.presentaciones_repo.obtener_por_id(presentacion_id)

            if not presentacion or presentacion["producto_id"] != producto_id:
                mostrar_error("Presentación no encontrada o no pertenece a este producto.")
                input("Presione Enter...")
                return
        
        console.print(f"\n[bold green]Editando presentación: {presentacion['nombre_presentacion']}[/bold green]\n")
        
        nuevo_nombre = input_prompt("Nombre de la Presentación", default=presentacion["nombre_presentacion"])
        
        unidades = self.config.get_unidades()
        unidad_actual = presentacion["unidad_medida"]
        unidad_medida = unidad_actual

        console.print("""
[bold]Seleccione nueva unidad de medida (o presione Enter para mantener la actual):[/bold]
""")
        for i, u in enumerate(unidades, 1):
            if u == unidad_actual:
                console.print(f"[ {i} ] {u} [bold green](Actual)[/bold green]")
            else:
                console.print(f"[ {i} ] {u}")
        
        opcion_unidad = input_prompt(f"Seleccione número (Actual: {unidad_actual})")

        if opcion_unidad:
            if not opcion_unidad.isdigit() or int(opcion_unidad) < 1 or int(opcion_unidad) > len(unidades):
                mostrar_advertencia(f"Opción de unidad inválida. Se mantendrá la unidad actual: '{unidad_actual}'.")
            else:
                unidad_medida = unidades[int(opcion_unidad) - 1]
        
        cantidad_equivalente_str = input_prompt("Cantidad equivalente", default=str(presentacion["cantidad_equivalente"]))
        codigo_presentacion = input_prompt("Código de barras/SKU", default=presentacion["codigo"] if presentacion["codigo"] else "")

        try:
            cantidad_equivalente = float(cantidad_equivalente_str)
            if cantidad_equivalente <= 0:
                mostrar_error("La cantidad equivalente debe ser mayor que 0.")
                input("Presione Enter...")
                return
        except ValueError:
            mostrar_error("La cantidad equivalente debe ser un número.")
            input("Presione Enter...")
            return
        
        codigo_to_store = codigo_presentacion if codigo_presentacion else None

        self.presentaciones_repo.actualizar_definicion(
            presentacion_id,
            nuevo_nombre,
            unidad_medida,
            cantidad_equivalente,
            codigo_to_store
        )
        mostrar_exito("Presentación actualizada correctamente.")
        input("Presione Enter...")

    def _eliminar_presentacion_definicion_existente(self, producto_id):
        clear()
        producto = self.productos_repo.obtener_por_id(producto_id)
        if not producto:
            mostrar_error("Producto no encontrado.")
            input("Presione Enter...")
            return

        console.print(f"""
[bold red]Eliminar Presentación (Definición) para: {producto['nombre']}[/bold red]
""")
        
        presentaciones = self.presentaciones_repo.obtener_por_producto_id(producto_id)
        if not presentaciones:
            mostrar_error("No hay presentaciones para eliminar.")
            input("Presione Enter...")
            return

        if len(presentaciones) == 1:
            mostrar_error("No se puede eliminar la única presentación de un producto. Un producto debe tener al menos una presentación.")
            input("Presione Enter...")
            return

        table = Table(title="Presentaciones Disponibles", box=box.ROUNDED, expand=True)
        table.add_column("ID", justify="center", style="cyan", ratio=1)
        table.add_column("Nombre", style="magenta", ratio=4)
        table.add_column("Unidad", style="yellow", ratio=2)
        table.add_column("Código", style="blue", ratio=3)
        for p in presentaciones:
            table.add_row(
                str(p["id"]),
                p["nombre_presentacion"],
                p["unidad_medida"],
                p["codigo"] if p["codigo"] else "N/A"
            )
        console.print(table)

        presentacion_id_str = input_prompt("Ingrese el ID de la presentación a eliminar")
        if not presentacion_id_str.isdigit():
            mostrar_error("ID inválido.")
            input("Presione Enter...")
            return
        
        presentacion_id = int(presentacion_id_str)
        presentacion = self.presentaciones_repo.obtener_por_id(presentacion_id)

        if not presentacion or presentacion["producto_id"] != producto_id:
            mostrar_error("Presentación no encontrada o no pertenece a este producto.")
            input("Presione Enter...")
            return
        
        confirmacion = input_prompt(f"¿Está seguro de eliminar la presentación '{presentacion['nombre_presentacion']}' (Escriba 'SI' para confirmar)?")
        if confirmacion.upper() == "SI":
            # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
            import auth
            if auth.solicitar_confirmacion_password(self.current_user):
                self.presentaciones_repo.eliminar(presentacion_id)
                mostrar_exito("Presentación eliminada correctamente.")
            else:
                mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        else:
            mostrar_advertencia("Eliminación cancelada.")
        input("Presione Enter...")

    def eliminar_producto(self):
        try:
            clear()
            console.print("[bold red]Eliminar producto[/bold red]\n")
    
            productos = self.productos_repo.obtener_todos()
    
            if not productos:
                console.print("[yellow]No hay productos registrados[/yellow]")
                input("Presione Enter...")
                return
    
            table = Table(title="Productos para Eliminar", box=box.ROUNDED, expand=True)
            table.add_column("N.º", justify="center", style="cyan", ratio=1)
            table.add_column("Nombre", style="green", ratio=4)
            table.add_column("Descripción", ratio=5)
    
            for p in productos:
                table.add_row(f"{p['numero_producto']:04d}", p["nombre"], p["descripcion"] if p["descripcion"] else "N/A")
    
            console.print(table)
            console.print()
    
            producto_ids_input = input_prompt("Ingrese número(s) de producto a eliminar (ej: 1,3,5-7)")
            
            selected_ids = self._parse_selection_input(producto_ids_input)
            if not selected_ids:
                mostrar_error("No se ingresaron números de producto válidos.")
                input("Presione Enter...")
                return
            
            for producto_id in selected_ids:
                producto_to_delete = next(
                    (p for p in productos if p["numero_producto"] == producto_id), None
                )
                if not producto_to_delete:
                    mostrar_advertencia(f"Producto número {producto_id:04d} no encontrado. Saltando...")
                    continue
                producto_id_interno = producto_to_delete["id"]

                confirmacion = input_prompt(f"¿Está seguro de eliminar el producto '{producto_to_delete['nombre']}' (N.º {producto_id:04d}) y todas sus presentaciones? Escriba 'SI' para confirmar")
        
                if confirmacion.lower() == "si":
                    # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
                    import auth
                    if auth.solicitar_confirmacion_password(self.current_user):
                        self.productos_repo.eliminar(producto_id_interno)
                        mostrar_exito(f"Producto {producto_id:04d} eliminado correctamente.")
                    else:
                        mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
                else:
                    mostrar_info(f"Eliminación del producto {producto_id:04d} cancelada.")
            
            input("Presione Enter para finalizar...")
    
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            input("Presione Enter...")

    def buscar_por_codigo_barras(self):
        clear()
        show_logo()
        console.print(Panel.fit("[bold cyan]🔍 BUSCAR PRODUCTO POR CÓDIGO DE BARRAS", border_style="cyan"))
        
        barcode = scan_barcode()
        if not barcode:
            mostrar_advertencia("No se recibió ningún código.")
            input("\nPresione Enter para continuar...")
            return
            
        mostrar_info(f"Buscando código: {barcode}...")
        
        # Búsqueda local en presentaciones
        presentacion = self.presentaciones_repo.obtener_por_codigo(barcode)
        
        if presentacion:
            # Si se encuentra la presentación, obtener los detalles del producto
            producto = self.productos_repo.obtener_por_id(presentacion["producto_id"])
            
            clear()
            show_logo()
            console.print(Panel.fit(f"[bold green]✅ PRODUCTO ENCONTRADO (LOCAL)[/bold green]", border_style="green"))
            
            table = Table(box=box.ROUNDED, expand=True)
            table.add_column("Dato", style="cyan", ratio=1)
            table.add_column("Valor", style="white", ratio=3)
            
            table.add_row("Código", barcode)
            table.add_row("N.º de producto", f"{producto['numero_producto']:04d}")
            table.add_row("Producto", producto["nombre"])
            table.add_row("Presentación", presentacion["nombre_presentacion"])
            table.add_row("Unidad", presentacion["unidad_medida"])
            table.add_row("Cantidad/Equiv.", str(presentacion["cantidad_equivalente"]))
            table.add_row("Stock Actual", f"{presentacion['stock_actual']} (Inventario)")
            
            console.print(table)
        else:
            mostrar_error(f"El código '{barcode}' no está registrado en el sistema local.")
            
        input("\nPresione Enter para continuar...")

    def agregar_por_codigo_barras(self):
        clear()
        show_logo()
        console.print(Panel.fit("[bold green]➕ AGREGAR PRODUCTO POR CÓDIGO DE BARRAS (ONLINE)", border_style="green"))
        
        barcode = scan_barcode()
        if not barcode:
            mostrar_advertencia("No se recibió ningún código.")
            input("\nPresione Enter para continuar...")
            return
            
        mostrar_info(f"Buscando código '{barcode}' online...")
        
        # Primero verificar si ya existe localmente
        if self.presentaciones_repo.obtener_por_codigo(barcode):
            mostrar_advertencia(f"El código '{barcode}' ya existe en la base de datos local.")
            input("\nPresione Enter para continuar...")
            return

        # Consultar Open Food Facts API
        url = f"https://world.openfoodfacts.org/api/v0/product/{barcode}.json"
        try:
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("status") == 1:
                product_data = data["product"]
                
                # Extraer datos con mayor detalle
                nombre_base = product_data.get("product_name", "Producto Desconocido")
                marca = product_data.get("brands", "").split(",")[0].strip() # Tomar solo la marca principal
                cantidad = product_data.get("quantity", "").strip() # Ej: "400 ml", "1 kg"
                
                # Construir un nombre altamente descriptivo
                nombre_online = f"{nombre_base}"
                if marca:
                    nombre_online += f" - {marca}"
                if cantidad:
                    nombre_online += f" ({cantidad})"
                
                # Construir una descripción rica
                detalles = []
                if product_data.get("generic_name"):
                    detalles.append(product_data.get("generic_name"))
                if product_data.get("categories"):
                    # Tomar las primeras 2 categorías para no saturar
                    cats = [c.strip() for c in product_data.get("categories", "").split(",")[:2]]
                    detalles.append(" / ".join(cats))
                
                descripcion_online = " | ".join(detalles) if detalles else "Sin descripción detallada"
                
                mostrar_exito(f"\n¡Producto encontrado!")
                console.print(f"[bold cyan]Nombre sugerido:[/bold cyan] [green]{nombre_online}[/green]")
                console.print(f"[bold cyan]Detalles:[/bold cyan] [white]{descripcion_online}[/white]")
                
                # Confirmar creación
                confirm = input_prompt("¿Desea registrar este producto? (S/N)", default="S")
                if confirm.upper() != "S":
                    return

                # Registrar Producto
                nombre_final = input_prompt("Confirmar Nombre del Producto", default=nombre_online)
                
                # Validar duplicados antes de guardar
                if not self._validar_duplicados(nombre_final):
                    return

                desc_final = input_prompt("Confirmar Descripción", default=descripcion_online)
                
                producto_id = self.productos_repo.crear(nombre_final, desc_final)
                producto_creado = self.productos_repo.obtener_por_id(producto_id)
                mostrar_exito(f"Producto registrado con el número {producto_creado['numero_producto']:04d}.")
                
                # Crear Presentación inicial
                mostrar_info("\nAhora configure la presentación para este producto.")
                # Sugerir la cantidad detectada si es posible
                self._crear_presentacion_definicion(producto_id, initial_barcode=barcode)
                
            else:
                mostrar_error(f"No se encontró información para el código '{barcode}' online.")
                # Opción de agregar manualmente si no se encuentra
                if input_prompt("¿Desea agregarlo manualmente? (S/N)", default="N").upper() == "S":
                    self.agregar_producto_y_presentacion()
                    
        except Exception as e:
            mostrar_error(f"Error al conectar con la base de datos online: {e}")
            input("\nPresione Enter para continuar...")
