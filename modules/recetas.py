# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console
import json
import os
from datetime import datetime
from pathlib import Path

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, TableStyle, PageBreak, Image, Table as ReportLabTable
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors

from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito, scan_barcode
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.recetas_repo import RecetasRepository
from core.repositories.productos_repo import ProductosRepository
from core.repositories.precios_repo import PreciosRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.config_manager import ConfigManager
from core.privileges import admin_required, role_required

console = Console()

class RecetasModule:
    def __init__(self, current_user):
        self.recetas_repo = RecetasRepository()
        self.productos_repo = ProductosRepository()
        self.precios_repo = PreciosRepository()
        self.presentaciones_repo = PresentacionesRepository()
        self.proveedores_repo = ProveedoresRepository()
        self.config_manager = ConfigManager()
        self.current_user = current_user

    def menu(self):
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones permitidas:
        # 1: Crear, 2: Ver/Gest, 3: Exportar, 0: Volver
        ACCESOS = {
            'owner': ["1", "2", "3", "0"],
            'admin': ["1", "2", "3", "0"],
            'operativo': ["1", "2", "0"],
            'comun': ["2", "0"] # Solo consulta
        }
        
        mis_opciones = ACCESOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]📖 Gestión de Recetas[/bold cyan] - Rol: [bold white]{role.upper()}[/bold white]\n")

            if "1" in mis_opciones: opcion_menu([1], "Crear Nueva Receta")
            if "2" in mis_opciones: opcion_menu([2], "Ver y Consultar Recetas")
            if "3" in mis_opciones: opcion_menu([3], "Exportar Catálogo de Recetas")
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
                    self._crear_receta()
                elif opcion == "2":
                    self._ver_gestionar_recetas()
                elif opcion == "3":
                    self._exportar_recetas()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except (BackException, MainMenuException):
                continue

    # =============================
    # SISTEMA DE BÚSQUEDA DE INGREDIENTES
    # =============================

    def _seleccionar_presentacion_receta(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]🔍 Localizar Ingrediente para Receta[/bold cyan]\n")
            console.print("[ 1 ] Buscar por Nombre")
            console.print("[ 2 ] Buscar por Proveedor")
            console.print("[ 3 ] Escanear Código de Barras")
            opcion_salida()
            
            opcion = input_prompt("Seleccione una opción")
            
            selected = None
            if opcion == "1":
                selected = self._buscar_ingrediente_por_nombre()
            elif opcion == "2":
                selected = self._buscar_ingrediente_por_proveedor()
            elif opcion == "3":
                selected = self._buscar_ingrediente_por_barcode()
            elif opcion == "0":
                return None
            else:
                mostrar_error("Opción inválida")
                input("Presione Enter...")
                continue

            if selected:
                return selected

    def _buscar_ingrediente_por_nombre(self):
        busqueda = input_prompt("Ingrese nombre del producto o presentación")
        if not busqueda: return None
        
        productos = self.productos_repo.obtener_todos()
        coincidencias = []
        for p in productos:
            if busqueda.lower() in p["nombre"].lower():
                pres = self.presentaciones_repo.obtener_por_producto_id(p["id"])
                for pr in pres:
                    item = dict(pr)
                    item["producto_nombre"] = p["nombre"]
                    coincidencias.append(item)
        
        if not coincidencias:
            mostrar_advertencia(f"No se encontraron resultados para '{busqueda}'")
            input("Presione Enter...")
            return None
            
        return self._mostrar_tabla_seleccion_ingrediente(coincidencias, "Resultados de Búsqueda")

    def _buscar_ingrediente_por_proveedor(self):
        proveedores = self.proveedores_repo.obtener_todos()
        if not proveedores:
            mostrar_error("No hay proveedores registrados.")
            input("Presione Enter...")
            return None
            
        table = Table(title="Proveedores Disponibles", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan")
        table.add_column("Nombre", style="green")
        for p in proveedores:
            table.add_row(str(p["id"]), p["nombre"])
        console.print(table)
        
        id_str = input_prompt("ID del proveedor")
        if not id_str.isdigit(): return None
        
        from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
        rel_repo = PresentacionProveedorRepository()
        items = rel_repo.obtener_presentaciones_por_proveedor(int(id_str))
        
        if not items:
            mostrar_advertencia("Este proveedor no tiene productos asignados.")
            input("Presione Enter...")
            return None
            
        return self._mostrar_tabla_seleccion_ingrediente(items, "Productos del Proveedor")

    def _buscar_ingrediente_por_barcode(self):
        barcode = scan_barcode()
        if not barcode: return None
        
        pres = self.presentaciones_repo.obtener_por_codigo(barcode)
        if not pres:
            mostrar_error("Código no encontrado localmente.")
            input("Presione Enter...")
            return None
            
        producto = self.productos_repo.obtener_por_id(pres["producto_id"])
        item = dict(pres)
        item["producto_nombre"] = producto["nombre"]
        return item

    def _mostrar_tabla_seleccion_ingrediente(self, items, titulo):
        clear()
        table = Table(title=titulo, box=box.ROUNDED, expand=True)
        table.add_column("ID", justify="center", style="cyan", ratio=1)
        table.add_column("Producto", style="green", ratio=4)
        table.add_column("Presentación", style="magenta", ratio=3)
        table.add_column("Unidad", style="yellow", ratio=2)
        
        for i in items:
            table.add_row(str(i["id"]), i["producto_nombre"], i["nombre_presentacion"], i["unidad_medida"])
        console.print(table)
        
        sel_id = input_prompt("ID de la presentación (ENTER para cancelar)")
        if not sel_id.isdigit(): return None
        return next((x for x in items if x["id"] == int(sel_id)), None)

    # =============================
    # GESTIÓN DE RECETAS
    # =============================

    @role_required(['admin', 'operativo'])
    def _crear_receta(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]Crear Nueva Receta[/bold cyan]\n")

        nombre = input_prompt("Nombre de la receta")
        if not nombre:
            mostrar_error("El nombre de la receta no puede estar vacío.")
            input("Presione Enter...")
            return
        
        if self.recetas_repo.obtener_receta_por_nombre(nombre):
            mostrar_error(f"Ya existe una receta con el nombre '{nombre}'.")
            input("Presione Enter...")
            return

        descripcion = input_prompt("Descripción de la receta (opcional)", default="")
        categoria = input_prompt("Categoría", default="General")
        
        porciones_str = input_prompt("Número de porciones", default="1")
        try:
            porciones = float(porciones_str)
            if porciones <= 0: raise ValueError
        except ValueError:
            porciones = 1.0

        receta_id = self.recetas_repo.crear_receta(nombre, descripcion, categoria, porciones, 0.0, 0.0)
        if not receta_id:
            mostrar_error("Error al crear la receta.")
            input("Presione Enter...")
            return
        
        mostrar_exito(f"Receta '{nombre}' creada. Agregue ingredientes y pasos.")
        self._gestionar_ingredientes_receta(receta_id)
        self._gestionar_pasos_receta(receta_id)
        self._recalcular_costo_y_precio_receta(receta_id)

        mostrar_info("Receta configurada.")
        input("Presione Enter...")

    def _ver_gestionar_recetas(self):
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones internas permitidas:
        # 1: Ver Detalles, 2: Editar Gral, 3: Ingredientes, 4: Pasos, 5: Eliminar, 0: Volver
        ACCESOS_INTERNOS = {
            'owner': ["1", "2", "3", "4", "5", "0"],
            'admin': ["1", "2", "3", "4", "5", "0"],
            'operativo': ["1", "2", "3", "4", "0"],
            'comun': ["1", "0"] # Solo ver detalles
        }
        
        mis_opciones = ACCESOS_INTERNOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]Ver y Consultar Recetas[/bold cyan] - Rol: [bold white]{role.upper()}[/bold white]\n")

            recetas = self.recetas_repo.obtener_todas_recetas()
            if not recetas:
                mostrar_advertencia("No hay recetas registradas.")
                input("Presione Enter...")
                return
            
            table = Table(box=box.SIMPLE, title="Listado de Recetas", expand=True)
            table.add_column("ID", style="cyan", ratio=1)
            table.add_column("Nombre", style="green", ratio=4)
            table.add_column("Categoría", ratio=2)
            table.add_column("Porc.", justify="right", ratio=1)
            table.add_column("Costo Prod.", justify="right", ratio=2)
            table.add_column("P. Sugerido", justify="right", ratio=2)

            moneda = self.config_manager.get_moneda()

            for r in recetas:
                table.add_row(
                    str(r["id"]),
                    r["nombre"],
                    r["categoria"],
                    f"{r['porciones']:.1f}",
                    f"{moneda} {r['costo_produccion']:.2f}",
                    f"{moneda} {r['precio_venta_sugerido']:.2f}"
                )
            console.print(table)

            if "1" in mis_opciones: console.print("\n[ 1 ] Ver Ficha Técnica / Detalles")
            if "2" in mis_opciones: console.print("[ 2 ] Editar Datos Generales")
            if "3" in mis_opciones: console.print("[ 3 ] Gestionar Ingredientes (Escandallo)")
            if "4" in mis_opciones: console.print("[ 4 ] Gestionar Pasos de Elaboración")
            if "5" in mis_opciones: console.print("[ 5 ] Eliminar Receta")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            # Validar permisos de opción interna
            if opcion != "0" and opcion not in mis_opciones:
                mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no puede realizar ediciones en esta sección.")
                input("Presione Enter...")
                continue

            if opcion == "1":
                self._ver_detalles_receta()
            elif opcion == "2":
                self._editar_receta_datos_generales()
            elif opcion == "3":
                self._seleccionar_receta_para_ingredientes()
            elif opcion == "4":
                self._seleccionar_receta_para_pasos()
            elif opcion == "5":
                self._eliminar_receta()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    def _ver_detalles_receta(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔍 Detalles de Receta[/bold cyan]\n")

        receta_id_str = input_prompt("ID de la receta")
        if not receta_id_str.isdigit(): return
        receta_id = int(receta_id_str)

        receta = self.recetas_repo.obtener_receta_por_id(receta_id)
        if not receta:
            mostrar_error("Receta no encontrada.")
            input("Presione Enter...")
            return
        
        moneda = self.config_manager.get_moneda()

        console.print(f"[bold green]{receta['nombre']}[/bold green]")
        console.print(f"[dim]{receta['descripcion']}[/dim]")
        console.print(f"Categoría: {receta['categoria']} | Porciones: {receta['porciones']:.1f}")
        console.print(f"Costo: {moneda} {receta['costo_produccion']:.2f} | Sugerido: {moneda} {receta['precio_venta_sugerido']:.2f}\n")

        ingredientes = self.recetas_repo.obtener_ingredientes_receta(receta_id)
        if ingredientes:
            table_ing = Table(title="Ingredientes", box=box.SIMPLE, expand=True)
            table_ing.add_column("Producto (Presentación)", ratio=6)
            table_ing.add_column("Cantidad", justify="right", ratio=2)
            table_ing.add_column("Unidad", ratio=2)
            for ing in ingredientes:
                table_ing.add_row(
                    f"{ing['producto_nombre_parent']} ({ing['presentacion_nombre']})",
                    str(ing["cantidad"]),
                    ing["unidad_medida"]
                )
            console.print(table_ing)

        pasos = self.recetas_repo.obtener_pasos_receta(receta_id)
        if pasos:
            console.print("\n[bold]Preparación:[/bold]")
            for paso in pasos:
                console.print(f" [bold cyan]{paso['numero_paso']}.[/bold cyan] {paso['descripcion']}")

        input("\nPresione Enter para volver...")

    @role_required(['admin', 'operativo'])
    def _editar_receta_datos_generales(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Editar Receta[/bold cyan]\n")

        receta_id_str = input_prompt("ID de la receta")
        if not receta_id_str.isdigit(): return
        receta_id = int(receta_id_str)

        receta = self.recetas_repo.obtener_receta_por_id(receta_id)
        if not receta: return

        nombre = input_prompt("Nombre", default=receta["nombre"])
        descripcion = input_prompt("Descripción", default=receta["descripcion"])
        categoria = input_prompt("Categoría", default=receta["categoria"])
        porciones_str = input_prompt("Porciones", default=str(receta["porciones"]))
        
        try:
            porciones = float(porciones_str)
        except ValueError:
            porciones = receta["porciones"]

        if self.recetas_repo.actualizar_receta(receta_id, nombre, descripcion, categoria, porciones, receta["costo_produccion"], receta["precio_venta_sugerido"]):
            mostrar_exito("Receta actualizada.")
        else:
            mostrar_error("Error al actualizar.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _seleccionar_receta_para_ingredientes(self):
        receta_id_str = input_prompt("ID de la receta")
        if not receta_id_str.isdigit(): return
        receta = self.recetas_repo.obtener_receta_por_id(int(receta_id_str))
        if receta:
            self._gestionar_ingredientes_receta(receta["id"], receta["nombre"])

    def _gestionar_ingredientes_receta(self, receta_id, nombre_receta=""):
        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]Ingredientes: {nombre_receta or receta_id}[/bold cyan]\n")
            
            ingredientes = self.recetas_repo.obtener_ingredientes_receta(receta_id)
            if ingredientes:
                table_ing = Table(box=box.SIMPLE, expand=True)
                table_ing.add_column("ID", ratio=1)
                table_ing.add_column("Producto", ratio=5)
                table_ing.add_column("Cant.", ratio=2)
                table_ing.add_column("Unidad", ratio=2)
                for ing in ingredientes:
                    table_ing.add_row(
                        str(ing["id"]),
                        f"{ing['producto_nombre_parent']} ({ing['presentacion_nombre']})",
                        str(ing["cantidad"]),
                        ing["unidad_medida"]
                    )
                console.print(table_ing)

            console.print("\n[ 1 ] Agregar Ingrediente")
            console.print("[ 2 ] Editar Ingrediente")
            console.print("[ 3 ] Eliminar Ingrediente")
            opcion_salida()
            
            opcion = input_prompt("Opción")
            if opcion == "1":
                self._agregar_ingrediente_a_receta(receta_id)
            elif opcion == "2":
                self._editar_ingrediente_de_receta(receta_id)
            elif opcion == "3":
                self._eliminar_ingrediente_de_receta(receta_id)
            elif opcion == "0":
                self._recalcular_costo_y_precio_receta(receta_id)
                return

    @role_required(['admin', 'operativo'])
    def _agregar_ingrediente_a_receta(self, receta_id):
        selected_presentacion = self._seleccionar_presentacion_receta()
        if not selected_presentacion: return

        presentacion_id = selected_presentacion["id"]
        unidad_pres = selected_presentacion["unidad_medida"]
        equivalencia = selected_presentacion.get("cantidad_equivalente", 1.0) or 1.0
        
        console.print(f"\n[bold green]Ingrediente:[/bold green] {selected_presentacion['producto_nombre']} ({selected_presentacion['nombre_presentacion']})")
        
        if equivalencia > 1:
            console.print(f"[yellow]Nota:[/yellow] Esta presentación ({unidad_pres}) equivale a {equivalencia} unidades base.")
            console.print("1. Ingresar en Presentación (ej: 0.5 cajas)")
            console.print("2. Ingresar en Unidades Base (ej: 10 piezas)")
            modo = input_prompt("Seleccione modo (1/2)", default="1")
        else:
            modo = "1"

        cantidad_input = input_prompt(f"Cantidad a usar")
        try:
            cantidad_val = float(cantidad_input)
        except ValueError: return

        if modo == "2":
            # Guardamos la cantidad tal cual en unidades base (ej: 3.8 kg)
            cantidad = cantidad_val
            unidad_medida = input_prompt("Nombre de unidad base (ej: kg, gr, pza)", default=unidad_pres)
        else:
            # Si es modo 1 (Presentación), convertimos a unidades base para mantener consistencia
            # Ejemplo: 2 bolsas de 10kg = 20kg
            cantidad = cantidad_val * equivalencia
            unidad_medida = input_prompt(f"Unidad de medida", default=unidad_pres)

        if self.recetas_repo.agregar_ingrediente(receta_id, presentacion_id, cantidad, unidad_medida):
            mostrar_exito(f"Ingrediente añadido ({cantidad} {unidad_medida} registrados).")
        else:
            mostrar_error("Error al añadir (puede que ya exista).")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _editar_ingrediente_de_receta(self, receta_id):
        ingredientes = self.recetas_repo.obtener_ingredientes_receta(receta_id)
        if not ingredientes:
            mostrar_advertencia("No hay ingredientes para editar.")
            input("Presione Enter...")
            return

        ing_id_str = input_prompt("Ingrese el ID del ingrediente a editar")
        if not ing_id_str.isdigit(): return
        ing_id = int(ing_id_str)

        ing_to_edit = next((i for i in ingredientes if i["id"] == ing_id), None)
        if not ing_to_edit:
            mostrar_error("Ingrediente no encontrado.")
            input("Presione Enter...")
            return

        # Obtener equivalencia para mostrar info
        pres = self.presentaciones_repo.obtener_por_id(ing_to_edit["presentacion_id"])
        equivalencia = pres.get("cantidad_equivalente", 1.0) or 1.0

        console.print(f"\n[bold green]Editando:[/bold green] {ing_to_edit['producto_nombre_parent']} ({ing_to_edit['presentacion_nombre']})")
        console.print(f"Cantidad actual: {ing_to_edit['cantidad']} {ing_to_edit['unidad_medida']}")
        
        nueva_cantidad_str = input_prompt(f"Nueva cantidad", default=str(ing_to_edit["cantidad"]))
        try:
            nueva_cantidad = float(nueva_cantidad_str)
        except ValueError: return

        nueva_unidad = input_prompt(f"Nueva etiqueta de unidad", default=ing_to_edit["unidad_medida"])

        if self.recetas_repo.actualizar_ingrediente(ing_id, nueva_cantidad, nueva_unidad):
            mostrar_exito("Ingrediente actualizado correctamente.")
        else:
            mostrar_error("Error al actualizar el ingrediente.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _eliminar_ingrediente_de_receta(self, receta_id):
        ing_id = input_prompt("ID del ingrediente a eliminar")
        if not ing_id.isdigit(): return
        if self.recetas_repo.eliminar_ingrediente(int(ing_id)):
            mostrar_exito("Ingrediente eliminado.")
        else:
            mostrar_error("Error al eliminar.")
        input("Presione Enter...")

    def _recalcular_costo_y_precio_receta(self, receta_id):
        receta = self.recetas_repo.obtener_receta_por_id(receta_id)
        if not receta: return
        ingredientes = self.recetas_repo.obtener_ingredientes_receta(receta_id)
        costo_total = 0.0
        for ing in ingredientes:
            ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(ing["presentacion_id"])
            if ultimo_precio:
                # --- APLICACIÓN DE MERMA (RENDIMIENTO) PARA COSTEO ---
                # El costo real se basa en lo que se compra (Peso Bruto)
                rendimiento = ing["rendimiento"] if ing["rendimiento"] and ing["rendimiento"] > 0 else 1.0
                
                # Conversión: (Cantidad Receta / Rendimiento) / Cantidad Equivalente
                factor_conv = ing["cantidad_equivalente"] if ing["cantidad_equivalente"] and ing["cantidad_equivalente"] > 0 else 1.0
                cantidad_bruta_en_unidades_de_compra = (ing["cantidad"] / rendimiento) / factor_conv
                
                # El precio es por unidad de compra (ej: precio de la caja)
                costo_total += cantidad_bruta_en_unidades_de_compra * ultimo_precio
        
        # Obtener margen de configuración o usar default 2.5 (Food Cost 40%)
        precio_sugerido = costo_total * 2.5
        self.recetas_repo.actualizar_receta(receta_id, receta["nombre"], receta["descripcion"], receta["categoria"], receta["porciones"], costo_total, precio_sugerido)
        mostrar_info(f"Costos recalculados para '{receta['nombre']}'.")

    # =============================
    # EXPORTACIÓN DE RECETAS (PDF / JSON)
    # =============================

    @admin_required
    def _exportar_recetas(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📤 Exportar Recetas[/bold cyan]\n")
            console.print("[ 1 ] Exportar Catálogo Completo (PDF)")
            console.print("[ 2 ] Exportar una Receta Específica (PDF)")
            console.print("[ 3 ] Exportar Catálogo Completo (JSON)")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione formato de exportación")

            if opcion == "1":
                self._generar_pdf_recetas(todas=True)
            elif opcion == "2":
                self._generar_pdf_recetas(todas=False)
            elif opcion == "3":
                self._exportar_json_recetas()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    def _exportar_json_recetas(self):
        recetas = self.recetas_repo.obtener_todas_recetas()
        if not recetas:
            mostrar_advertencia("No hay recetas para exportar.")
            input("Presione Enter...")
            return
        
        export_data = []
        for r in recetas:
            rd = dict(r)
            rd["ingredientes"] = [dict(ing) for ing in self.recetas_repo.obtener_ingredientes_receta(r["id"])]
            rd["pasos"] = [dict(paso) for paso in self.recetas_repo.obtener_pasos_receta(r["id"])]
            export_data.append(rd)
        
        path = self.config_manager.get_ruta_exportaciones()
        os.makedirs(path, exist_ok=True)
        file = os.path.join(path, f"export_recetas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(file, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=4, ensure_ascii=False)
        mostrar_exito(f"Exportado correctamente a JSON: {file}")
        input("Presione Enter...")

    def _generar_pdf_recetas(self, todas=True):
        recetas_para_exportar = []
        
        if todas:
            recetas_para_exportar = self.recetas_repo.obtener_todas_recetas()
        else:
            recetas = self.recetas_repo.obtener_todas_recetas()
            if not recetas:
                mostrar_advertencia("No hay recetas disponibles.")
                input("Presione Enter...")
                return
            
            table = Table(title="Seleccione Receta", box=box.SIMPLE)
            table.add_column("ID", style="cyan")
            table.add_column("Nombre")
            for r in recetas: table.add_row(str(r["id"]), r["nombre"])
            console.print(table)
            
            id_str = input_prompt("ID de la receta a exportar")
            if not id_str.isdigit(): return
            receta = self.recetas_repo.obtener_receta_por_id(int(id_str))
            if receta: recetas_para_exportar = [receta]

        if not recetas_para_exportar:
            mostrar_error("No se seleccionaron recetas válidas.")
            input("Presione Enter...")
            return

        # Configuración de PDF
        export_path = self.config_manager.get_ruta_exportaciones()
        os.makedirs(export_path, exist_ok=True)
        filename = os.path.join(export_path, f"Recetas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
        
        doc = SimpleDocTemplate(filename, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2.5*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        
        # Estilos personalizados
        style_title = ParagraphStyle('Title', parent=styles['Heading1'], alignment=TA_CENTER, fontSize=18, spaceAfter=12)
        style_header = ParagraphStyle('Header', parent=styles['Normal'], fontSize=10, leading=12)
        style_subtitle = ParagraphStyle('Subtitle', parent=styles['Heading2'], fontSize=14, spaceBefore=10, spaceAfter=6, color=colors.HexColor('#2E5A88'))

        empresa = self.config_manager.get_empresa()
        logo_path = self.config_manager.get_logo_path()
        story = []

        def header_footer(canvas, doc):
            canvas.saveState()
            # Logo y Datos de Empresa
            if logo_path and os.path.exists(logo_path):
                try:
                    canvas.drawImage(logo_path, 2*cm, A4[1]-2.2*cm, width=1.5*cm, height=1.5*cm, preserveAspectRatio=True, mask='auto')
                except: pass
            
            canvas.setFont('Helvetica-Bold', 12)
            canvas.drawString(4*cm, A4[1]-1.2*cm, empresa.get('nombre', 'RESmil - Sistema de Gestión'))
            canvas.setFont('Helvetica', 9)
            canvas.drawString(4*cm, A4[1]-1.6*cm, f"{empresa.get('direccion', '')}")
            canvas.drawString(4*cm, A4[1]-2.0*cm, f"Tel: {empresa.get('telefono', '')} | RFC: {empresa.get('rfc', '')}")
            
            # Pie de página
            canvas.setFont('Helvetica', 8)
            canvas.drawString(2*cm, 1*cm, f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M')} | RESmil v1.0")
            canvas.drawRightString(A4[0]-2*cm, 1*cm, f"Página {doc.page}")
            canvas.restoreState()

        for idx, r in enumerate(recetas_para_exportar):
            if idx > 0: story.append(PageBreak())
            
            story.append(Paragraph(r["nombre"], style_title))
            story.append(Paragraph(f"<b>Categoría:</b> {r['categoria']} | <b>Porciones:</b> {r['porciones']:.1f}", styles['Normal']))
            if r["descripcion"]:
                story.append(Spacer(1, 0.2*cm))
                story.append(Paragraph(f"<i>{r['descripcion']}</i>", styles['Normal']))
            
            story.append(Spacer(1, 0.5*cm))
            
            # Ingredientes
            story.append(Paragraph("Ingredientes", style_subtitle))
            ingredientes = self.recetas_repo.obtener_ingredientes_receta(r["id"])
            if ingredientes:
                data_ing = [["Producto", "Cantidad", "Unidad"]]
                for ing in ingredientes:
                    data_ing.append([
                        f"{ing['producto_nombre_parent']} ({ing['presentacion_nombre']})",
                        str(ing["cantidad"]),
                        ing["unidad_medida"]
                    ])
                
                t = ReportLabTable(data_ing, colWidths=[10*cm, 3*cm, 3*cm])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.grey),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                    ('BOTTOMPADDING', (0,0), (-1,0), 8),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.grey)
                ]))
                story.append(t)
            
            story.append(Spacer(1, 0.5*cm))
            
            # Pasos
            story.append(Paragraph("Preparación", style_subtitle))
            pasos = self.recetas_repo.obtener_pasos_receta(r["id"])
            if pasos:
                for p in pasos:
                    story.append(Paragraph(f"<b>{p['numero_paso']}.</b> {p['descripcion']}", styles['Normal']))
                    story.append(Spacer(1, 0.2*cm))

        try:
            doc.build(story, onFirstPage=header_footer, onLaterPages=header_footer)
            mostrar_exito(f"PDF generado exitosamente en: {filename}")
        except Exception as e:
            mostrar_error(f"Error al generar PDF: {e}")
        
        input("Presione Enter para continuar...")

    @role_required(['admin', 'operativo'])
    def _gestionar_pasos_receta(self, receta_id, nombre_receta=""):
        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]Pasos: {nombre_receta or receta_id}[/bold cyan]\n")
            
            pasos = self.recetas_repo.obtener_pasos_receta(receta_id)
            if pasos:
                table_pasos = Table(box=box.SIMPLE, expand=True)
                table_pasos.add_column("ID", ratio=1)
                table_pasos.add_column("No.", ratio=1)
                table_pasos.add_column("Descripción", ratio=8)
                for paso in pasos:
                    table_pasos.add_row(str(paso["id"]), str(paso["numero_paso"]), paso["descripcion"])
                console.print(table_pasos)

            console.print("\n[ 1 ] Agregar Paso")
            console.print("[ 2 ] Editar Paso")
            console.print("[ 3 ] Eliminar Paso")
            opcion_salida()
            
            opcion = input_prompt("Opción")
            if opcion == "1":
                self._agregar_paso_a_receta(receta_id)
            elif opcion == "2":
                self._editar_paso_de_receta(receta_id)
            elif opcion == "3":
                self._eliminar_paso_de_receta(receta_id)
            elif opcion == "0":
                return

    @role_required(['admin', 'operativo'])
    def _agregar_paso_a_receta(self, receta_id):
        pasos = self.recetas_repo.obtener_pasos_receta(receta_id)
        siguiente = (max([p["numero_paso"] for p in pasos]) + 1) if pasos else 1
        desc = input_prompt(f"Descripción paso {siguiente}")
        if desc:
            self.recetas_repo.agregar_paso(receta_id, siguiente, desc)
            mostrar_exito("Paso añadido.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _editar_paso_de_receta(self, receta_id):
        paso_id = input_prompt("ID del paso a editar")
        if not paso_id.isdigit(): return
        desc = input_prompt("Nueva descripción")
        if desc:
            self.recetas_repo.actualizar_paso(int(paso_id), desc)
            mostrar_exito("Paso actualizado.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _eliminar_paso_de_receta(self, receta_id):
        paso_id = input_prompt("ID del paso a eliminar")
        if not paso_id.isdigit(): return
        if self.recetas_repo.eliminar_paso(int(paso_id)):
            mostrar_exito("Paso eliminado.")
        input("Presione Enter...")

    @admin_required
    def _eliminar_receta(self):
        rec_id = input_prompt("ID de la receta a eliminar")
        if not rec_id.isdigit(): return
        receta = self.recetas_repo.obtener_receta_por_id(int(rec_id))
        if receta:
            confirm = input_prompt(f"¿Eliminar '{receta['nombre']}'? (s/n)")
            if confirm.lower() == 's':
                # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
                import auth
                if auth.solicitar_confirmacion_password(self.current_user):
                    self.recetas_repo.eliminar_receta(rec_id)
                    mostrar_exito("Receta eliminada.")
                else:
                    mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        input("Presione Enter...")
