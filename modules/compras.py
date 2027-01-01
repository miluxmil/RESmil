# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from core.ui import clear, console, show_logo, mostrar_info, mostrar_error, mostrar_advertencia, opcion_menu, opcion_salida, scan_barcode, mostrar_exito
from core.navigation import input_prompt, BackException
from core.repositories.compras_repo import ComprasRepository
from core.repositories.listas_pedidos_repo import ListasPedidosRepository
from core.repositories.productos_repo import ProductosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.repositories.presentaciones_repo import PresentacionesRepository # Added import
from core.repositories.precios_repo import PreciosRepository # Added import
from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository # Added import
from core.config_manager import ConfigManager # Added import
from core.privileges import admin_required, role_required # Import decorators
from datetime import datetime
import json # Added import
import unicodedata # Added for string normalization

# ReportLab imports for PDF generation
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, TableStyle, PageBreak, Image, Table as ReportLabTable, KeepTogether
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch, cm, mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
import os # Added for path manipulation

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        """Añade info de página a cada página (página x/y)"""
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setStrokeColorRGB(0.5, 0.5, 0.5)
        # Línea divisoria opcional para el pie de página
        # self.line(30, 25, self._pagesize[0] - 30, 25)
        
        # Texto izquierda
        self.drawString(30, 15, "RESmil - Gestión de Cocina Inteligente")
        # Número de página a la derecha (formato x/y)
        self.drawRightString(self._pagesize[0] - 30, 15, f"{self._pageNumber}/{page_count}")
        self.restoreState()

class ComprasModule:
    def __init__(self, current_user):
        self.compras_repo = ComprasRepository()
        self.listas_pedidos_repo = ListasPedidosRepository()
        self.productos_repo = ProductosRepository()
        self.proveedores_repo = ProveedoresRepository()
        self.presentaciones_repo = PresentacionesRepository() # Instantiated
        self.precios_repo = PreciosRepository() # Instantiated
        self.rel_repo = PresentacionProveedorRepository() # Instantiated
        self.config = ConfigManager() # Instantiated
        self.current_user = current_user # Store current user
        # --- MEMORIA TEMPORAL PARA LISTA DE PEDIDOS ---
        self.lista_pedidos_temporal = []
        self.total_estimado_temporal = 0.0

    def _normalize_string(self, text):
        """Normalizes a string by removing accents and converting to ASCII equivalent."""
        if not isinstance(text, str):
            return text
        
        # Normalize to NFD (canonical decomposition) and remove combining characters
        normalized_text = unicodedata.normalize('NFD', text)
        # Encode to ASCII, ignoring unrepresentable characters (removes accents, etc.)
        # Then decode back to UTF-8
        ascii_text = normalized_text.encode('ascii', 'ignore').decode('utf-8')
        return ascii_text

    def _normalize_json_data(self, data):
        """Recursively normalizes string values in a JSON-like structure."""
        if isinstance(data, dict):
            return {key: self._normalize_json_data(value) for key, value in data.items()}
        elif isinstance(data, list):
            return [self._normalize_json_data(element) for element in data]
        elif isinstance(data, str):
            return self._normalize_string(data)
        else:
            return data

    def _parse_selection_input(self, input_str):
        selected_ids = set()
        # Reemplazar espacios por comas para soportar ambos separadores
        normalized_input = input_str.replace(" ", ",")
        parts = normalized_input.split(',')
        for part in parts:
            if not part.strip():
                continue
            if '-' in part:
                try:
                    start, end = map(int, part.split('-'))
                    selected_ids.update(range(start, end + 1))
                except ValueError:
                    continue # Ignore invalid range parts
            else:
                try:
                    selected_ids.add(int(part))
                except ValueError:
                    continue # Ignore invalid single IDs
        return sorted(list(selected_ids))

    def _generate_order_list_pdf(self, list_data, output_filename="lista_de_pedidos.pdf", title="Lista de Pedidos", user_gen=None, list_code=None):
        doc = SimpleDocTemplate(output_filename, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
        story = []
        styles = getSampleStyleSheet()
        
        # Estilos Minimalistas
        centered_style = ParagraphStyle(name='Centered', alignment=TA_CENTER, fontSize=16, fontName='Helvetica-Bold', spaceAfter=15)
        right_align_style = ParagraphStyle(name='RightAlign', alignment=TA_RIGHT, fontSize=10, fontName='Helvetica')
        info_style = ParagraphStyle(name='InfoStyle', alignment=TA_LEFT, fontSize=9, fontName='Helvetica', textColor=colors.HexColor('#5D6D7E'))
        provider_title_style = ParagraphStyle(
            name='ProviderTitle',
            fontSize=11,
            leading=13,
            alignment=TA_LEFT,
            spaceBefore=15,
            spaceAfter=8,
            fontName='Helvetica-Bold',
            textColor=colors.HexColor('#2C3E50')
        )
        company_name_style = ParagraphStyle(name='CompanyName', fontSize=12, fontName='Helvetica-Bold', leading=14)
        company_sub_style = ParagraphStyle(name='CompanySub', fontSize=8, fontName='Helvetica', textColor=colors.grey, leading=10)
        table_cell_style = ParagraphStyle(name='TableCell', fontSize=8, fontName='Helvetica', leading=10)
        
        styles.add(centered_style)
        styles.add(right_align_style)
        styles.add(info_style)
        styles.add(provider_title_style)
        styles.add(company_name_style)
        styles.add(company_sub_style)
        styles.add(table_cell_style)

        # --- Cabecera Minimalista ---
        header_table_data = []
        logo_flowable = None
        logo_path = self.config.get_logo_path()
        if logo_path and os.path.exists(logo_path):
            try:
                img = Image(logo_path, width=1.2*inch, height=1.2*inch) 
                logo_flowable = img
            except: pass

        company_info = []
        company_data = self.config.get_empresa()
        
        if company_data.get("nombre"):
            company_info.append(Paragraph(company_data["nombre"].upper(), styles['CompanyName']))
        
        sub_info = []
        if company_data.get("direccion"): sub_info.append(company_data["direccion"])
        if company_data.get("telefono"): sub_info.append(f"Tel: {company_data['telefono']}")
        if company_data.get("rfc"): sub_info.append(f"RFC: {company_data['rfc']}")
        
        if sub_info:
            company_info.append(Paragraph(" | ".join(sub_info), styles['CompanySub']))

        # Metadata (User and Code)
        meta_info = []
        if list_code:
            meta_info.append(Paragraph(f"<b>CÓDIGO:</b> {list_code}", styles['InfoStyle']))
        if user_gen:
            import auth
            user_info = auth.get_user_by_username(user_gen)
            if user_info and user_info.get("nombre_personal"):
                # Formato: Cargo Nombre (o solo nombre si no hay cargo)
                cargo_prefix = f"{user_info.get('cargo')} " if user_info.get('cargo') else ""
                display_name = f"{cargo_prefix}{user_info.get('nombre_personal')}"
                meta_info.append(Paragraph(f"<b>GENERADO POR:</b> {display_name}", styles['InfoStyle']))
            else:
                meta_info.append(Paragraph(f"<b>GENERADO POR:</b> {user_gen}", styles['InfoStyle']))
        
        if meta_info:
            company_info.extend([Spacer(1, 5)] + meta_info)

        if logo_flowable:
            header_table_data.append([logo_flowable, company_info])
            col_widths = [1.4*inch, A4[0] - 1.4*inch - 60]
        else:
            header_table_data.append([company_info])
            col_widths = [A4[0] - 60]

        header_table = ReportLabTable(header_table_data, colWidths=col_widths)
        header_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('ALIGN', (0,0), (0,0), 'LEFT'),
            ('LEFTPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(header_table)
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(title, styles['Centered']))
        story.append(Paragraph(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}", styles['RightAlign']))
        story.append(Spacer(1, 0.2*inch))

        # --- Agrupación por Proveedor con Tablas Ajustables ---
        grouped_by_provider = {}
        for item in list_data:
            prov = item.get('proveedor', 'Sin Proveedor')
            if prov not in grouped_by_provider: grouped_by_provider[prov] = []
            grouped_by_provider[prov].append(item)

        total_general = 0.0
        moneda = self.config.get_moneda()

        for provider_name, items in grouped_by_provider.items():
            # Obtener objeto proveedor para tener su ID y teléfono
            prov_obj = self.proveedores_repo.obtener_por_nombre(provider_name)
            proveedor_id = prov_obj["id"] if prov_obj else None
            tel_prov = ""
            if prov_obj:
                prov_dict = dict(prov_obj)
                if prov_dict.get('telefono'):
                    tel_prov = f" | Tel: {prov_dict['telefono']}"
            
            story.append(Paragraph(f"PROVEEDOR: {provider_name}{tel_prov}", styles['ProviderTitle']))
            
            data = [['PRODUCTO / PRESENTACIÓN', 'CANT.', 'UNIDAD', 'PRECIO UNIT.', 'SUBTOTAL']]
            total_proveedor = 0.0

            for item in items:
                # Usar el ID de la presentación si está en los datos de la lista (más preciso)
                pres_id = item.get('presentacion_id')
                precio_unit = 0.0
                
                if pres_id:
                    # Intentar obtener precio específico para este proveedor
                    if proveedor_id:
                        precio_unit = self.precios_repo.obtener_precio_actual(pres_id, proveedor_id) or 0.0
                    
                    # Si no hay precio para este proveedor, intentar el último global
                    if precio_unit == 0.0:
                        precio_unit = self.precios_repo.obtener_ultimo_precio_presentacion(pres_id) or 0.0
                else:
                    # Fallback por nombre (menos preciso)
                    product_found = self.productos_repo.obtener_por_nombre(item['producto'])
                    if product_found:
                        presentations = self.presentaciones_repo.obtener_por_producto_id(product_found['id'])
                        matching = next((p for p in presentations if p['unidad_medida'].strip().lower() == item['unidad'].strip().lower()), None)
                        if not matching and presentations: matching = presentations[0]
                        
                        if matching:
                            if proveedor_id:
                                precio_unit = self.precios_repo.obtener_precio_actual(matching['id'], proveedor_id) or 0.0
                            if precio_unit == 0.0:
                                precio_unit = self.precios_repo.obtener_ultimo_precio_presentacion(matching['id']) or 0.0

                subtotal = item['cantidad'] * precio_unit
                total_proveedor += subtotal
                
                desc = f"{item['producto']}"
                nombre_pres = item.get('nombre_presentacion', '')
                if nombre_pres and nombre_pres.strip().lower() != "unidad base":
                    desc += f" ({nombre_pres})"
                
                data.append([
                    Paragraph(desc, table_cell_style),
                    f"{item['cantidad']:.2f}",
                    item['unidad'],
                    f"{moneda} {precio_unit:.2f}",
                    f"{moneda} {subtotal:.2f}"
                ])

            total_general += total_proveedor

            # Anchos dinámicos ajustados para 5 columnas
            table_width = A4[0] - 60
            col_widths_table = [table_width * 0.45, table_width * 0.10, table_width * 0.15, table_width * 0.15, table_width * 0.15]

            t = ReportLabTable(data, colWidths=col_widths_table, repeatRows=1)
            t.setStyle(TableStyle([
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,0), 8),
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F2F4F4')),
                ('ALIGN', (1,1), (-1,-1), 'RIGHT'),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#D5DBDB')),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('LEFTPADDING', (0,0), (-1,-1), 4),
                ('RIGHTPADDING', (0,0), (-1,-1), 4),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9F9F9')])
            ]))
            story.append(t)
            story.append(Paragraph(f"Subtotal Proveedor: {moneda} {total_proveedor:.2f}", styles['RightAlign']))
            story.append(Spacer(1, 0.1*inch))

        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(f"<font size=12><b>COSTO TOTAL ESTIMADO: {moneda} {total_general:.2f}</b></font>", styles['RightAlign']))

        try:
            # Construir PDF usando la clase NumberedCanvas para el pie de página automático
            doc.build(story, canvasmaker=NumberedCanvas)
            return True
        except Exception as e:
            mostrar_error(f"Error PDF: {e}")
            return False

    def menu(self):
        # Definir privilegios de acceso al menú de Compras
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones permitidas:
        # 1: Reg. Compra, 2: Reg. Lista, 3: Ver Compras, 4: Lista Stock, 5: Lista Pers, 6: Gest. Listas, 7: Importar, 0: Volver
        ACCESOS = {
            'owner': ["1", "2", "3", "4", "5", "6", "7", "0"],
            'admin': ["1", "2", "3", "4", "5", "6", "7", "0"],
            'financiero': ["1", "2", "3", "7", "0"],
            'operativo': ["3", "4", "5", "6", "0"],
            'comun': ["3", "4", "5", "6", "0"] # Solo ver compras y gestionar pedidos
        }
        
        mis_opciones = ACCESOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]🛒 Gestión de Compras[/bold cyan] - Rol: [bold white]{role.upper()}[/bold white]\n")

            if "1" in mis_opciones: opcion_menu([1], "Registrar Nueva Compra (Manual)")
            if "2" in mis_opciones: opcion_menu([2], "Registrar Compra por Código de Lista")
            if "3" in mis_opciones: opcion_menu([3], "Ver/Gestionar Compras Realizadas")
            if "4" in mis_opciones: opcion_menu([4], "Generar Lista de Pedidos (Stock Mínimo)")
            if "5" in mis_opciones: opcion_menu([5], "Generar Lista de Pedidos (Personalizada)")
            if "6" in mis_opciones: opcion_menu([6], "Gestionar Listas de Pedidos (Surtido)")
            if "7" in mis_opciones: opcion_menu([7], "Importar y Imprimir Lista (JSON a PDF)")
            opcion_menu([0], "Volver")

            opcion = input_prompt("Seleccione una opción")

            try:
                # Validar si la opción elegida está permitida para el rol actual
                if opcion != "0" and opcion not in mis_opciones:
                    mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no tiene permisos para esta acción.")
                    input("Presione Enter...")
                    continue

                if opcion == "1":
                    self._registrar_nueva_compra()
                elif opcion == "2":
                    self._registrar_compra_por_codigo_lista()
                elif opcion == "3":
                    self._ver_gestionar_compras()
                elif opcion == "4":
                    self._generar_lista_pedidos_por_stock_minimo()
                elif opcion == "5":
                    self._generar_lista_pedidos_personalizada()
                elif opcion == "6":
                    self._gestionar_listas_pedidos()
                elif opcion == "7":
                    self._importar_e_imprimir_lista_json_a_pdf()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Simply return to the menu

    @role_required(['admin', 'financiero'])
    def _importar_e_imprimir_lista_json_a_pdf(self):
        clear()
        show_logo()
        console.print("\n[bold green]📥 IMPORTAR Y IMPRIMIR LISTA (JSON a PDF)[/bold green]\n")

        json_file_path = input_prompt("Ingrese la ruta al archivo JSON de la lista de pedidos")
        
        if not json_file_path:
            mostrar_advertencia("Ruta de archivo JSON vacía. Operación cancelada.")
            input("Presione Enter...")
            return

        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                imported_list_data = json.load(f)
        except FileNotFoundError:
            mostrar_error(f"Error: Archivo no encontrado en la ruta '{json_file_path}'.")
            input("Presione Enter...")
            return
        except json.JSONDecodeError:
            mostrar_error(f"Error: El archivo '{json_file_path}' no es un JSON válido.")
            input("Presione Enter...")
            return
        except Exception as e:
            mostrar_error(f"Error inesperado al leer el archivo JSON: {e}")
            input("Presione Enter...")
            return

        # --- Validate JSON structure ---
        if not isinstance(imported_list_data, list):
            mostrar_error("Error: El contenido del archivo JSON debe ser una lista de ítems de pedido.")
            input("Presione Enter...")
            return

        # Basic validation for each item in the list
        required_keys = ["proveedor", "producto", "cantidad", "unidad", "precio_estimado"]
        for i, item in enumerate(imported_list_data):
            if not isinstance(item, dict):
                mostrar_error(f"Error de validación: El ítem {i+1} no es un objeto JSON (diccionario).")
                input("Presione Enter...")
                return
            for key in required_keys:
                if key not in item:
                    mostrar_error(f"Error de validación: El ítem {i+1} no contiene la clave requerida '{key}'.")
                    input("Presione Enter...")
                    return
            try:
                float(item["cantidad"])
                float(item["precio_estimado"])
            except ValueError:
                mostrar_error(f"Error de validación: 'cantidad' o 'precio_estimado' del ítem {i+1} no son números válidos.")
                input("Presione Enter...")
                return

        mostrar_info(f"Lista de {len(imported_list_data)} ítems importada exitosamente desde '{json_file_path}'.")
        
        # --- PDF Generation ---
        export_path = self.config.get_ruta_exportaciones()
        if not os.path.exists(export_path):
            try:
                os.makedirs(export_path)
            except OSError as e:
                mostrar_error(f"Error al crear el directorio de exportación '{export_path}': {e}")
                input("Presione Enter para continuar...")
                return

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_pdf_filename = os.path.join(export_path, f"lista_de_pedidos_{timestamp}.pdf")
        
        self._generate_order_list_pdf(imported_list_data, output_pdf_filename, title="Lista de Pedidos Importada", user_gen=self.current_user['username'])

        input("Presione Enter para continuar...")

    def _seleccionar_presentacion(self):
        clear()

        console.print("[bold cyan]Seleccionar Presentación[/bold cyan]\n")

        all_products = self.productos_repo.obtener_todos()
        if not all_products:
            mostrar_error("No hay productos registrados en el inventario.")
            input("Presione Enter...")
            return None

        all_presentations_with_product_info = []
        for prod in all_products:
            prod_presentations = self.presentaciones_repo.obtener_por_producto_id(prod["id"])
            for pres_row in prod_presentations:
                pres = dict(pres_row)
                pres["producto_nombre"] = prod["nombre"]
                pres["producto_id"] = prod["id"]
                all_presentations_with_product_info.append(pres)
        
        if not all_presentations_with_product_info:
            mostrar_error("No hay presentaciones registradas.")
            input("Presione Enter...")
            return None

        table = Table(title="Presentaciones Disponibles", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan", width=5)
        table.add_column("Producto", style="green", width=30)
        table.add_column("Presentación", style="magenta")

        for p in all_presentations_with_product_info:
            table.add_row(
                str(p["id"]),
                p["producto_nombre"],
                p["nombre_presentacion"],
            )
        console.print(table)

        selected_ids_input = input_prompt("Ingrese los IDs (primera columna) de las presentaciones a seleccionar (separados por comas o rangos, ej: '1,3,5-7'). Presione Enter para volver")
        if not selected_ids_input:
            return [] # Return an empty list if user presses Enter without input

        parsed_ids = self._parse_selection_input(selected_ids_input)
        
        if not parsed_ids:
            mostrar_error("No se ingresaron IDs válidos.")
            input("Presione Enter...")
            return []

        selected_presentations = []
        # found_ids = set() # This variable is not used and can be removed
        for pres_id in parsed_ids:
            found_pres = next((p for p in all_presentations_with_product_info if p["id"] == pres_id), None)
            if found_pres:
                selected_presentations.append(found_pres)
                # found_ids.add(pres_id) # This line can be removed as found_ids is not used
            else:
                mostrar_advertencia(f"ID {pres_id} no encontrado y será ignorado.")

        if not selected_presentations:
            mostrar_error("Ninguna de las presentaciones seleccionadas fue encontrada.")
            input("Presione Enter...")
            return []
        
        return selected_presentations

    def _seleccionar_presentacion_por_proveedor(self, proveedor_id):
        clear()
        console.print("[bold cyan]Seleccionar Presentación por Proveedor[/bold cyan]\n")

        proveedor_obj = self.proveedores_repo.obtener_por_id(proveedor_id)
        if not proveedor_obj:
            mostrar_error("Proveedor no encontrado.")
            input("Presione Enter...")
            return []

        all_presentations_with_product_info = self.rel_repo.obtener_presentaciones_por_proveedor(proveedor_obj['id'])
        
        if not all_presentations_with_product_info:
            mostrar_advertencia(f"No hay presentaciones registradas para el proveedor '{proveedor_obj['nombre']}'.")
            input("Presione Enter...")
            return []

        table = Table(title=f"Presentaciones Disponibles para {proveedor_obj['nombre']}", box=box.ROUNDED)
        table.add_column("ID", justify="center", style="cyan", width=5)
        table.add_column("Producto", style="green", width=30)
        table.add_column("Presentación", style="magenta")

        for p in all_presentations_with_product_info:
            table.add_row(
                str(p["id"]),
                p["producto_nombre"],
                p["nombre_presentacion"],
            )
        console.print(table)

        selected_ids_input = input_prompt("Ingrese los IDs (primera columna) de las presentaciones a seleccionar (separados por comas o rangos, ej: '1,3,5-7'). Presione Enter para volver")
        if not selected_ids_input:
            return [] # Return an empty list if user presses Enter without input

        parsed_ids = self._parse_selection_input(selected_ids_input)
        
        if not parsed_ids:
            mostrar_error("No se ingresaron IDs válidos.")
            input("Presione Enter...")
            return []

        selected_presentations = []
        for pres_id in parsed_ids:
            found_pres = next((p for p in all_presentations_with_product_info if p["id"] == pres_id), None)
            if found_pres:
                selected_presentations.append(found_pres)
            else:
                mostrar_advertencia(f"ID {pres_id} no encontrado y será ignorado.")

        if not selected_presentations:
            mostrar_error("Ninguna de las presentaciones seleccionadas fue encontrada.")
            input("Presione Enter...")
            return []
        
        return selected_presentations

    @role_required(['admin', 'financiero'])
    def _registrar_nueva_compra(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]📝 Registrar Nueva Compra[/bold cyan]\n")

        proveedores = self.proveedores_repo.obtener_todos()
        if not proveedores:
            mostrar_advertencia("No hay proveedores registrados. Registre uno antes de continuar.")
            input("Presione Enter...")
            return

        table = Table(box=box.SIMPLE, title="Proveedores Disponibles")
        table.add_column("ID", style="cyan")
        table.add_column("Nombre")
        for p in proveedores:
            table.add_row(str(p["id"]), p["nombre"])
        console.print(table)

        proveedor_id = input_prompt("Ingrese el ID del proveedor")
        if not proveedor_id.isdigit():
            mostrar_error("ID de proveedor inválido.")
            input("Presione Enter...")
            return
        proveedor_id = int(proveedor_id)
        proveedor_existente = self.proveedores_repo.obtener_por_id(proveedor_id)
        if not proveedor_existente:
            mostrar_error("Proveedor no encontrado.")
            input("Presione Enter...")
            return

        items_compra = []
        total_compra = 0.0

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold cyan]Registrando Compra con Proveedor: {proveedor_existente['nombre']}[/bold cyan]\n")
            if items_compra:
                table_items = Table(box=box.SIMPLE, title="Items de la Compra")
                table_items.add_column("Producto (Presentación)")
                table_items.add_column("Cantidad")
                table_items.add_column("Precio Unitario")
                table_items.add_column("Subtotal")
                for item in items_compra:
                    table_items.add_row(
                        f"{item['producto_nombre']} ({item['presentacion_nombre']})",
                        str(item["cantidad"]),
                        f"{item['precio_unitario']:.2f}",
                        f"{(item['cantidad'] * item['precio_unitario']):.2f}"
                    )
                console.print(table_items)
                mostrar_info(f"Total actual de la compra: {total_compra:.2f}")

            console.print("\nAgregar presentaciones a la compra:")
            selected_presentations = self._seleccionar_presentacion_por_proveedor(proveedor_existente['id'])
            
            if not selected_presentations: # If the list is empty
                if not items_compra:
                    return # Exit if no items have been added and no new ones were selected
                else:
                    # If there are already items, and user didn't select new ones,
                    # ask if they want to finalize or continue, allowing them to exit this loop
                    confirm_continue = input_prompt("No se seleccionaron nuevas presentaciones. ¿Desea finalizar la compra actual (s/n)?").lower()
                    if confirm_continue == 's':
                        break # Exit the loop to finalize the purchase
                    else:
                        continue # Continue to prompt for more selections
            
            for selected_presentacion in selected_presentations: # Loop through selected presentations
                presentacion_id = selected_presentacion["id"]
                presentacion_nombre = selected_presentacion["nombre_presentacion"]
                producto_nombre = selected_presentacion["producto_nombre"]

                # Prompt for quantity and price for each selected presentation
                while True:
                    cantidad = input_prompt(f"Ingrese la cantidad para {producto_nombre} ({presentacion_nombre})")
                    try:
                        cantidad = float(cantidad)
                        if cantidad <= 0:
                            raise ValueError
                        break
                    except ValueError:
                        mostrar_error("Cantidad inválida. Intente de nuevo.")

                while True:
                    precio_unitario = input_prompt(f"Ingrese el precio unitario para {producto_nombre} ({presentacion_nombre})")
                    try:
                        precio_unitario = float(precio_unitario)
                        if precio_unitario <= 0:
                            raise ValueError
                        break
                    except ValueError:
                        mostrar_error("Precio unitario inválido. Intente de nuevo.")
                
                items_compra.append({
                    "presentacion_id": presentacion_id,
                    "presentacion_nombre": presentacion_nombre,
                    "producto_nombre": producto_nombre,
                    "cantidad": cantidad,
                    "precio_unitario": precio_unitario
                })
                total_compra += (cantidad * precio_unitario)
                mostrar_info(f"Presentación {producto_nombre} ({presentacion_nombre}) añadida a la compra.")
            input("Presione Enter para continuar...") # Moved input to after processing all selected presentations

        if not items_compra:
            mostrar_advertencia("Compra cancelada. No se añadieron productos.")
            input("Presione Enter...")
            return

        confirm = input_prompt(f"¿Desea registrar la compra por un total de {total_compra:.2f}? (s/n)").lower()
        if confirm == "s":
            compra_id = self.compras_repo.crear_compra(
                proveedor_id,
                datetime.now().isoformat(),
                total_compra,
                "REGISTRADA"
            )
            for item in items_compra:
                self.compras_repo.agregar_item_compra(
                    compra_id,
                    item["presentacion_id"],
                    item["cantidad"],
                    item["precio_unitario"]
                )
                self.presentaciones_repo.actualizar_stock(item["presentacion_id"], item["cantidad"])

            mostrar_info(f"Compra #{compra_id} registrada exitosamente.")
        else:
            mostrar_advertencia("Registro de compra cancelado.")
        input("Presione Enter...")

    @role_required(['admin', 'financiero'])
    def _registrar_compra_por_codigo_lista(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]📦 Registrar Compra por Código de Lista[/bold cyan]\n")

        codigo_lista = input_prompt("Ingrese el código de la lista de pedidos")
        lista = self.listas_pedidos_repo.obtener_lista_con_items(codigo_lista)

        if not lista:
            mostrar_error("Lista de pedidos no encontrada o no tiene items.")
            input("Presione Enter...")
            return
        
        if not lista["items"]:
            mostrar_advertencia("La lista de pedidos no contiene items para comprar.")
            input("Presione Enter...")
            return

        console.print(f"\n[bold]Detalles de la Lista de Pedidos: {lista['codigo_lista']}[/bold]")
        table_items = Table(box=box.SIMPLE)
        table_items.add_column("Presentación")
        table_items.add_column("Unidad")
        table_items.add_column("Cantidad Sugerida")
        for item in lista["items"]:
            table_items.add_row(item["presentacion_nombre"], item["presentacion_unidad_medida"], str(item["cantidad_sugerida"]))
        console.print(table_items)

        proveedores = self.proveedores_repo.obtener_todos()
        if not proveedores:
            mostrar_advertencia("No hay proveedores registrados. Registre uno antes de continuar.")
            input("Presione Enter...")
            return

        table_prov = Table(box=box.SIMPLE, title="Proveedores Disponibles")
        table_prov.add_column("ID", style="cyan")
        table_prov.add_column("Nombre")
        for p in proveedores:
            table_prov.add_row(str(p["id"]), p["nombre"])
        console.print(table_prov)

        proveedor_id = input_prompt("Ingrese el ID del proveedor para esta compra")
        if not proveedor_id.isdigit():
            mostrar_error("ID de proveedor inválido.")
            input("Presione Enter...")
            return
        proveedor_id = int(proveedor_id)
        proveedor_existente = self.proveedores_repo.obtener_por_id(proveedor_id)
        if not proveedor_existente:
            mostrar_error("Proveedor no encontrado.")
            input("Presione Enter...")
            return

        productos_recibidos = []
        total_recibido = 0.0
        
        for item_lista in lista["items"]:
            presentacion_details = self.presentaciones_repo.obtener_por_id(item_lista["presentacion_id"])
            producto_nombre = presentacion_details['producto_nombre'] if presentacion_details else "Producto Desconocido"

            console.print(f"\\n[bold]Procesando Item: [magenta]{producto_nombre} ({item_lista['presentacion_nombre']})[/magenta][/bold]")
            console.print(f"Cantidad sugerida: [yellow]{item_lista['cantidad_sugerida']} {item_lista['presentacion_unidad_medida']}[/yellow]")

            while True:
                cantidad_recibida_str = input_prompt(f"Cantidad recibida (0 si no se recibió) para '{item_lista['presentacion_nombre']}'")
                try:
                    cantidad_recibida = float(cantidad_recibida_str)
                    if cantidad_recibida < 0:
                        raise ValueError
                    break
                except ValueError:
                    mostrar_error("Cantidad inválida. Debe ser un número no negativo.")
            
            if cantidad_recibida > 0:
                while True:
                    precio_unitario_real_str = input_prompt(f"Precio unitario real para '{item_lista['presentacion_nombre']}'")
                    try:
                        precio_unitario_real = float(precio_unitario_real_str)
                        if precio_unitario_real <= 0:
                            raise ValueError
                        break
                    except ValueError:
                        mostrar_error("Precio unitario inválido. Debe ser un número positivo.")
                
                subtotal_recibido = cantidad_recibida * precio_unitario_real
                total_recibido += subtotal_recibido

                productos_recibidos.append({
                    "presentacion_id": item_lista["presentacion_id"],
                    "presentacion_nombre": item_lista["presentacion_nombre"],
                    "cantidad": cantidad_recibida,
                    "precio_unitario": precio_unitario_real
                })
                mostrar_info(f"'{item_lista['presentacion_nombre']}' recibido: {cantidad_recibida} a {self.config.get_moneda()} {precio_unitario_real:.2f} c/u.")
            else:
                mostrar_advertencia(f"'{item_lista['presentacion_nombre']}' no recibido.")
        
        if not productos_recibidos:
            if input_prompt("[yellow]No se recibieron productos. ¿Marcar lista como 'CANCELADA'? (s/n)[/yellow]").lower() == 's':
                self.listas_pedidos_repo.actualizar_estado_lista(lista["id"], "CANCELADA")
                mostrar_info("Lista de pedido marcada como CANCELADA.")
            else:
                mostrar_advertencia("Operación cancelada. La lista no se procesó.")
            input("Presione Enter...")
            return

        confirm = input_prompt(f"\\n[bold green]¿Confirmar recepción de productos por un total de [yellow]{self.config.get_moneda()} {total_recibido:.2f}[/yellow]?[/bold green] (s/n)").lower()
        if confirm == "s":
            compra_id = self.compras_repo.crear_compra(
                proveedor_id, # Assumes purchase is for one provider, same as the one selected initially
                datetime.now().isoformat(),
                total_recibido,
                "REGISTRADA_DESDE_LISTA"
            )
            for item in productos_recibidos:
                self.compras_repo.agregar_item_compra(
                    compra_id,
                    item["presentacion_id"],
                    item["cantidad"],
                    item["precio_unitario"]
                )
                self.presentaciones_repo.actualizar_stock(item["presentacion_id"], item["cantidad"])
            
            # Determine final status of the order list
            if len(productos_recibidos) == len(lista["items"]):
                new_list_status = "COMPLETADA"
            else:
                new_list_status = "PARCIALMENTE_COMPLETADA"
            
            self.listas_pedidos_repo.actualizar_estado_lista(lista["id"], new_list_status)
            mostrar_info(f"Compra #{compra_id} registrada exitosamente desde la lista {lista['codigo_lista']}. Estado de lista: {new_list_status}.")
        else:
            mostrar_advertencia("Recepción de productos cancelada.")
        input("Presione Enter...")

    def _ver_gestionar_compras(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]👁️ Ver/Gestionar Compras[/bold cyan]\n")

            compras = self.compras_repo.obtener_todas_las_compras()
            if not compras:
                mostrar_advertencia("No hay compras registradas.")
                input("Presione Enter...")
                return

            table = Table(box=box.SIMPLE, title="Lista de Compras")
            table.add_column("ID", style="cyan")
            table.add_column("Proveedor")
            table.add_column("Fecha")
            table.add_column("Total")
            table.add_column("Estado")
            for c in compras:
                table.add_row(
                    str(c["id"]),
                    c["proveedor_nombre"] if c["proveedor_nombre"] else "N/A",
                    c["fecha_compra"].split('T')[0],
                    f"{c['total_compra']:.2f}",
                    c["estado"]
                )
            console.print(table)

            opcion_menu([1], "Ver Detalles de Compra")


            opcion_menu([2], "Cambiar Estado de Compra")


            opcion_menu([3], "Eliminar Compra")


            opcion_menu([0], "Volver")


            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._ver_detalles_compra()
            elif opcion == "2":
                self._cambiar_estado_compra()
            elif opcion == "3":
                self._eliminar_compra()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    def _ver_detalles_compra(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔍 Detalles de Compra[/bold cyan]\n")
        
        compra_id_str = input_prompt("Ingrese el ID de la compra para ver detalles")
        if not compra_id_str.isdigit():
            mostrar_error("ID de compra inválido.")
            input("Presione Enter...")
            return
        compra_id = int(compra_id_str)

        compra = self.compras_repo.obtener_compra_por_id(compra_id)
        if not compra:
            mostrar_error("Compra no encontrada.")
            input("Presione Enter...")
            return
        
        console.print(f"[bold]ID de Compra:[/bold] {compra['id']}")
        console.print(f"[bold]Proveedor:[/bold] {compra['proveedor_nombre'] if compra['proveedor_nombre'] else 'N/A'}")
        console.print(f"[bold]Fecha:[/bold] {compra['fecha_compra'].split('T')[0]}")
        console.print(f"[bold]Estado:[/bold] {compra['estado']}")
        console.print(f"[bold]Total:[/bold] {compra['total_compra']:.2f}\n")

        items = self.compras_repo.obtener_items_compra(compra_id)
        if items:
            table_items = Table(box=box.SIMPLE, title="Items de la Compra")
            table_items.add_column("Presentación")
            table_items.add_column("Unidad")
            table_items.add_column("Cantidad")
            table_items.add_column("Precio Unitario")
            table_items.add_column("Subtotal")
            for item in items:
                table_items.add_row(
                    item["presentacion_nombre"],
                    item["unidad_medida"],
                    str(item["cantidad"]),
                    f"{item['precio_unitario']:.2f}",
                    f"{(item['cantidad'] * item['precio_unitario']):.2f}"
                )
            console.print(table_items)
        else:
            mostrar_advertencia("Esta compra no tiene items registrados.")
        
        input("Presione Enter...")

    @role_required(['admin', 'financiero'])
    def _cambiar_estado_compra(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Cambiar Estado de Compra[/bold cyan]\n")
        
        compra_id_str = input_prompt("Ingrese el ID de la compra a modificar")
        if not compra_id_str.isdigit():
            mostrar_error("ID de compra inválido.")
            input("Presione Enter...")
            return
        compra_id = int(compra_id_str)

        compra = self.compras_repo.obtener_compra_por_id(compra_id)
        if not compra:
            mostrar_error("Compra no encontrada.")
            input("Presione Enter...")
            return
        
        console.print(f"Compra ID: {compra['id']}, Estado actual: {compra['estado']}")
        nuevo_estado = input_prompt("Ingrese el nuevo estado (EJEMPLO: 'EN PROCESO', 'RECIBIDA', 'CANCELADA')").upper()

        if nuevo_estado:
            self.compras_repo.actualizar_estado_compra(compra_id, nuevo_estado)
            mostrar_info(f"Estado de la compra {compra_id} actualizado a '{nuevo_estado}'.")
        else:
            mostrar_advertencia("Estado no modificado.")
        input("Presione Enter...")

    @admin_required
    def _eliminar_compra(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]❌ Eliminar Compra[/bold cyan]\n")
        
        compra_id_str = input_prompt("Ingrese el ID de la compra a eliminar")
        if not compra_id_str.isdigit():
            mostrar_error("ID de compra inválido.")
            input("Presione Enter...")
            return
        compra_id = int(compra_id_str)

        compra = self.compras_repo.obtener_compra_por_id(compra_id)
        if not compra:
            mostrar_error("Compra no encontrada.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar la compra #{compra_id}? Esta acción es irreversible (s/n)").lower()
        if confirm == "s":
            # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
            import auth
            if auth.solicitar_confirmacion_password(self.current_user):
                self.compras_repo.eliminar_compra(compra_id)
                mostrar_info(f"Compra #{compra_id} eliminada exitosamente.")
            else:
                mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        else:
            mostrar_advertencia("Eliminación cancelada.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _generar_lista_pedidos_por_stock_minimo(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]📋 Generar Lista de Pedidos (por Stock Mínimo)[/bold cyan]\n")

        all_products = self.productos_repo.obtener_todos()
        if not all_products:
            mostrar_advertencia("No hay productos registrados en el inventario.")
            input("Presione Enter...")
            return

        presentaciones_bajo_stock = []
        for prod in all_products:
            prod_presentations = self.presentaciones_repo.obtener_por_producto_id(prod["id"])
            for pres_row in prod_presentations:
                pres = dict(pres_row)
                if pres["stock_actual"] < pres["stock_minimo"]:
                    pres["producto_nombre"] = prod["nombre"]
                    presentaciones_bajo_stock.append(pres)
        
        if not presentaciones_bajo_stock:
            mostrar_info("Todas las presentaciones están por encima de su stock mínimo.")
            input("Presione Enter...")
            return
        
        console.print("[bold]Presentaciones que requieren pedido:[/bold]")
        table = Table(box=box.SIMPLE)
        table.add_column("ID Presentación", style="cyan")
        table.add_column("Producto", style="green")
        table.add_column("Presentación", style="magenta")
        table.add_column("Stock Actual")
        table.add_column("Stock Mínimo")
        table.add_column("Cantidad a Pedir")
        
        items_para_lista = []
        for pres in presentaciones_bajo_stock:
            cantidad_a_pedir = pres["stock_minimo"] - pres["stock_actual"]
            if cantidad_a_pedir > 0:
                table.add_row(
                    str(pres["id"]),
                    pres["producto_nombre"],
                    pres["nombre_presentacion"],
                    str(pres["stock_actual"]),
                    str(pres["stock_minimo"]),
                    str(cantidad_a_pedir)
                )
                items_para_lista.append({
                    "presentacion_id": pres["id"],
                    "cantidad_sugerida": cantidad_a_pedir
                })
        
        if not items_para_lista:
            mostrar_info("No se necesita pedir ninguna presentación en este momento.")
            input("Presione Enter...")
            return

        console.print(table)

        confirm = input_prompt("¿Desea generar una lista de pedidos con estas presentaciones? (s/n)").lower()
        if confirm == "s":
            codigo_lista = input_prompt("Ingrese un código para la nueva lista de pedidos (ej: PEDIDO_001)")
            if not codigo_lista:
                mostrar_error("Código de lista no puede estar vacío. Generación cancelada.")
                input("Presione Enter...")
                return
            
            try:
                lista_id = self.listas_pedidos_repo.crear_lista_con_items(
                    codigo_lista,
                    datetime.now().isoformat(),
                    self.current_user['username'],
                    [
                        {
                            "presentacion_id": item["presentacion_id"],
                            "cantidad_sugerida": item["cantidad_sugerida"]
                        }
                        for item in items_para_lista
                    ],
                    "GENERADA"
                )
                mostrar_info(f"Lista de pedidos '{codigo_lista}' (ID: {lista_id}) generada exitosamente.")
            except Exception as e:
                mostrar_error(f"Error al generar la lista de pedidos: {e}")
        else:
            mostrar_advertencia("Generación de lista de pedidos cancelada.")
        input("Presione Enter...")

    @role_required(['admin', 'operativo'])
    def _generar_lista_pedidos_personalizada(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold green]📝 GENERAR LISTA DE PEDIDOS PERSONALIZADA[/bold green]\n")
            console.print(f"\n[bold]Productos en lista: [cyan]{len(self.lista_pedidos_temporal)}[/cyan]\n"
                          f"Total estimado: [green]{self.config.get_moneda()} {self.total_estimado_temporal:.2f}[/green][/bold]\n")

            table = Table(title="Items en Lista de Pedidos", box=box.SIMPLE)
            table.add_column("#", style="cyan", justify="center")
            table.add_column("Proveedor", style="blue")
            table.add_column("Producto (Presentación)", style="magenta")
            table.add_column("Cantidad", style="yellow")
            table.add_column("Unidad", style="cyan")
            table.add_column("Precio Estimado", style="green")
            for idx, item in enumerate(self.lista_pedidos_temporal, 1):
                table.add_row(
                    str(idx),
                    item["proveedor"],
                    f"{item['producto']} ({item['nombre_presentacion']})",
                    str(item["cantidad"]),
                    item["unidad"],
                    f"{self.config.get_moneda()} {item['precio_estimado']:.2f}"
                )
            console.print(table)
            console.print("\n1. ➕ Añadir producto al pedido (Manual)")
            console.print("2. 🔍 Añadir producto al pedido (Código de Barras)")
            console.print("3. ❌ Eliminar ítem de la lista")
            console.print("4. 💾 Exportar a PDF y Finalizar")
            console.print("5. 🗑️  Vaciar toda la lista actual")
            console.print("0. 🚪 Volver al Menú de Compras\n")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                # ... (resto de la lógica de selección de proveedor y producto)
                # NOTA: Se actualizó para usar self.lista_pedidos_temporal y self.total_estimado_temporal
                # Select Provider
                proveedores = self.proveedores_repo.obtener_todos()
                if not proveedores:
                    mostrar_error("No hay proveedores registrados. Por favor, registre uno primero.")
                    input("Presione Enter...")
                    return
                
                table_prov = Table(title="Proveedores Disponibles", box=box.SIMPLE)
                table_prov.add_column("ID", style="cyan")
                table_prov.add_column("Nombre", style="green")
                for p in proveedores:
                    table_prov.add_row(str(p["id"]), p["nombre"])
                console.print(table_prov)

                proveedor_id_str = input_prompt("Ingrese el ID del proveedor")
                if not proveedor_id_str.isdigit():
                    mostrar_error("ID de proveedor inválido.")
                    input("Presione Enter...")
                    return
                proveedor_id = int(proveedor_id_str)
                proveedor_obj = self.proveedores_repo.obtener_por_id(proveedor_id)
                
                if not proveedor_obj:
                    mostrar_error("Proveedor no encontrado.")
                    input("Presione Enter...")
                    return

                # Select Presentations for the Provider
                # SEARCH STEP
                search_term = input_prompt(f"Buscar producto de '{proveedor_obj['nombre']}' (Vacio para ver todos)").strip()
                
                presentaciones_proveedor = self.rel_repo.obtener_presentaciones_por_proveedor(proveedor_obj['id'])
                if not presentaciones_proveedor:
                    mostrar_advertencia(f"No hay presentaciones asignadas al proveedor '{proveedor_obj['nombre']}'.")
                    input("Presione Enter...")
                    continue

                if search_term:
                    # Normalizamos para una búsqueda más flexible (sin acentos)
                    search_norm = self._normalize_string(search_term.lower())
                    presentaciones_proveedor = [
                        p for p in presentaciones_proveedor 
                        if search_norm in self._normalize_string(p['producto_nombre'].lower()) 
                        or search_norm in self._normalize_string(p['nombre_presentacion'].lower())
                    ]

                if not presentaciones_proveedor:
                    mostrar_advertencia(f"No se encontraron productos que coincidan con '{search_term}'.")
                    input("Presione Enter...")
                    continue

                # --- ORDENAR ALFABÉTICAMENTE Y CREAR MAPEO SECUENCIAL ---
                # Ordenar por nombre de producto y luego por nombre de presentación
                presentaciones_proveedor = sorted(
                    presentaciones_proveedor, 
                    key=lambda x: (x['producto_nombre'].lower(), x['nombre_presentacion'].lower())
                )

                # Mapeo de número secuencial -> Objeto presentación
                mapeo_secuencial = {i+1: p for i, p in enumerate(presentaciones_proveedor)}

                table_pres = Table(title=f"Presentaciones de {proveedor_obj['nombre']} (Filtro: '{search_term or 'Todos'}')", box=box.SIMPLE)
                table_pres.add_column("#", justify="center", style="cyan", width=4)
                table_pres.add_column("Producto", style="green")
                table_pres.add_column("Presentación", style="magenta")
                table_pres.add_column("Unidad", style="yellow")
                table_pres.add_column("Stock Actual", justify="right")
                table_pres.add_column("Último Precio", justify="right")
                
                moneda = self.config.get_moneda()

                # Agrupación visual por Producto para la tabla de presentaciones
                current_product_name = ""
                first_product = True
                for idx, pres in enumerate(presentaciones_proveedor, 1):
                    ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(pres['id'])
                    
                    if pres['producto_nombre'] != current_product_name:
                        if not first_product:
                            table_pres.add_section()
                        first_product = False
                        current_product_name = pres['producto_nombre']
                        
                        table_pres.add_row(
                            f"[bold cyan]{idx}[/bold cyan]",
                            f"[bold green]{pres['producto_nombre']}[/bold green]",
                            pres['nombre_presentacion'],
                            pres['unidad_medida'],
                            str(pres['stock_actual']),
                            f"{moneda} {ultimo_precio:.2f}" if ultimo_precio is not None else "N/A"
                        )
                    else:
                        table_pres.add_row(
                            str(idx),
                            "", # Nombre del producto vacío para agrupaciones
                            pres['nombre_presentacion'],
                            pres['unidad_medida'],
                            str(pres['stock_actual']),
                            f"{moneda} {ultimo_precio:.2f}" if ultimo_precio is not None else "N/A"
                        )
                console.print(table_pres)

                selected_indices_input = input_prompt("Ingrese los números (#) de la lista para añadir (ej: 1,3,5-7)")
                parsed_indices = self._parse_selection_input(selected_indices_input)
                
                if not parsed_indices:
                    mostrar_advertencia("No se seleccionaron números válidos.")
                    input("Presione Enter...")
                    continue

                for idx in parsed_indices:
                    selected_pres = mapeo_secuencial.get(idx)
                    if not selected_pres:
                        mostrar_advertencia(f"El número {idx} no está en la lista actual y será ignorado.")
                        continue
                    
                    while True:
                        cantidad_str = input_prompt(f"Ingrese la cantidad para '{selected_pres['producto_nombre']} ({selected_pres['nombre_presentacion']})' en {selected_pres['unidad_medida']}")
                        try:
                            cantidad = float(cantidad_str)
                            if cantidad <= 0:
                                raise ValueError
                            break
                        except ValueError:
                            mostrar_error("Cantidad inválida. Debe ser un número positivo.")
                    
                    ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(selected_pres['id'])
                    if ultimo_precio is None:
                        mostrar_advertencia(f"No se encontró un precio registrado para '{selected_pres['nombre_presentacion']}'. Se usará 0.0 para el cálculo estimado.")
                        precio_unit = 0.0
                    else:
                        precio_unit = ultimo_precio

                    precio_estimado_item = cantidad * precio_unit

                    self.lista_pedidos_temporal.append({
                        "proveedor_id": proveedor_obj['id'],
                        "proveedor": proveedor_obj['nombre'],
                        "producto": selected_pres['producto_nombre'],
                        "presentacion_id": selected_pres['id'],
                        "nombre_presentacion": selected_pres['nombre_presentacion'],
                        "cantidad": cantidad,
                        "unidad": selected_pres['unidad_medida'],
                        "precio_estimado": precio_estimado_item
                    })
                    self.total_estimado_temporal += precio_estimado_item
                    mostrar_info(f"'{selected_pres['producto_nombre']} ({selected_pres['nombre_presentacion']})' añadido a la lista.")
                input("Presione Enter para continuar...")

            elif opcion == "2":
                res = self._añadir_producto_pedido_por_barcode(self.lista_pedidos_temporal, self.total_estimado_temporal)
                if res:
                    self.lista_pedidos_temporal, self.total_estimado_temporal = res

            elif opcion == "3":
                if not self.lista_pedidos_temporal:
                    mostrar_advertencia("La lista está vacía.")
                    input("Presione Enter...")
                    continue
                
                idx_del = input_prompt("Ingrese el número (#) del ítem a eliminar")
                if idx_del.isdigit():
                    idx_del = int(idx_del)
                    if 1 <= idx_del <= len(self.lista_pedidos_temporal):
                        removed = self.lista_pedidos_temporal.pop(idx_del - 1)
                        self.total_estimado_temporal -= removed["precio_estimado"]
                        mostrar_exito(f"Eliminado: {removed['producto']}")
                    else:
                        mostrar_error("Número fuera de rango.")
                else:
                    mostrar_error("Entrada inválida.")
                input("Presione Enter...")

            elif opcion == "4":
                if not self.lista_pedidos_temporal:
                    mostrar_advertencia("La lista de pedidos está vacía. Añada productos primero.")
                    input("Presione Enter...")
                    continue
                
                confirm_save = input_prompt(f"¿Desea guardar y exportar esta lista de pedidos personalizada por un total de {self.config.get_moneda()} {self.total_estimado_temporal:.2f}? (s/n)").lower()
                if confirm_save == 's':
                    # Generación automática del código de lista
                    codigo_lista = f"PED-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                    
                    # Check if code already exists (unlikely with this timestamp format, but good for safety)
                    if self.listas_pedidos_repo.obtener_lista_por_codigo(codigo_lista):
                        mostrar_error(f"Ya existe una lista con el código '{codigo_lista}'. Por favor, intente de nuevo en un momento.")
                        input("Presione Enter...")
                        continue

                    try:
                        lista_id = self.listas_pedidos_repo.crear_lista_con_items(
                            codigo_lista,
                            datetime.now().isoformat(),
                            self.current_user['username'],
                            [
                                {
                                    "presentacion_id": item["presentacion_id"],
                                    "cantidad_sugerida": item["cantidad"],
                                    "proveedor_id": item.get("proveedor_id")
                                }
                                for item in self.lista_pedidos_temporal
                            ],
                            "GENERADA"
                        )
                        mostrar_exito(f"Lista de pedidos '{codigo_lista}' guardada exitosamente.")
                    except Exception as e:
                        mostrar_error(f"Error al guardar la lista de pedidos: {e}")
                        input("Presione Enter...")
                        continue
                        
                        # --- PDF Export Implementation ---
                        export_path = self.config.get_ruta_exportaciones()
                        if not os.path.exists(export_path):
                            try:
                                os.makedirs(export_path)
                            except OSError as e:
                                mostrar_error(f"Error al crear el directorio de exportación '{export_path}': {e}")
                                input("Presione Enter para continuar...")
                                break

                        output_pdf_filename = os.path.join(export_path, f"lista_pedidos_{codigo_lista}.pdf")
                        
                        # Preparar datos para _generate_order_list_pdf
                        if self._generate_order_list_pdf(self.lista_pedidos_temporal, output_pdf_filename, user_gen=self.current_user['username'], list_code=codigo_lista):
                            mostrar_exito(f"Exportación a PDF completada: {output_pdf_filename}")
                            # --- VACIAR LISTA TRAS ÉXITO ---
                            self.lista_pedidos_temporal = []
                            self.total_estimado_temporal = 0.0
                        else:
                            mostrar_error("No se pudo completar la exportación a PDF.")

                    else:
                        mostrar_error("Error al guardar la lista de pedidos.")
                else:
                    mostrar_advertencia("Operación cancelada.")
                input("Presione Enter...")
                break # Exit after saving or canceling save

            elif opcion == "5":
                if not self.lista_pedidos_temporal:
                    mostrar_advertencia("La lista ya está vacía.")
                else:
                    confirm_clear = input_prompt("¿Está seguro de vaciar TODA la lista actual? (s/n)").lower()
                    if confirm_clear == 's':
                        self.lista_pedidos_temporal = []
                        self.total_estimado_temporal = 0.0
                        mostrar_exito("Lista vaciada correctamente.")
                input("Presione Enter...")

            elif opcion == "0":
                break
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    def _añadir_producto_pedido_por_barcode(self, lista_pedidos, total_estimado):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔍 Añadir producto al pedido por Código de Barras[/bold cyan]\n")
        
        barcode = scan_barcode()
        if not barcode:
            mostrar_advertencia("No se recibió ningún código.")
            input("Presione Enter para continuar...")
            return None
            
        # 1. Buscar presentación por código
        presentacion = self.presentaciones_repo.obtener_por_codigo(barcode)
        if not presentacion:
            mostrar_error(f"El código '{barcode}' no está registrado en el sistema local.")
            input("Presione Enter para continuar...")
            return None
            
        # 2. Obtener información del producto
        producto = self.productos_repo.obtener_por_id(presentacion["producto_id"])
        if not producto:
            mostrar_error("Producto asociado a la presentación no encontrado.")
            input("Presione Enter para continuar...")
            return None
            
        # 3. Obtener proveedores asociados a esta presentación
        proveedores_asociados = self.rel_repo.obtener_proveedores(presentacion["id"])
        
        if not proveedores_asociados:
            mostrar_advertencia(f"La presentación '{presentacion['nombre_presentacion']}' no tiene proveedores asignados.")
            input("Presione Enter para continuar...")
            return None
            
        # 4. Seleccionar proveedor si hay varios
        proveedor_seleccionado = None
        if len(proveedores_asociados) == 1:
            proveedor_seleccionado = dict(proveedores_asociados[0]) if not isinstance(proveedores_asociados[0], dict) else proveedores_asociados[0]
            mostrar_info(f"Proveedor automático: {proveedor_seleccionado['nombre']}")
        else:
            table_prov = Table(title="Seleccione un Proveedor para este producto", box=box.SIMPLE)
            table_prov.add_column("ID", style="cyan")
            table_prov.add_column("Nombre", style="green")
            for i, p in enumerate(proveedores_asociados, 1):
                table_prov.add_row(str(i), p["nombre"])
            console.print(table_prov)
            
            idx_str = input_prompt("Seleccione el número de proveedor")
            if not idx_str.isdigit() or not (1 <= int(idx_str) <= len(proveedores_asociados)):
                mostrar_error("Selección inválida.")
                input("Presione Enter para continuar...")
                return None
            idx = int(idx_str) - 1
            proveedor_seleccionado = dict(proveedores_asociados[idx]) if not isinstance(proveedores_asociados[idx], dict) else proveedores_asociados[idx]

        # 5. Pedir cantidad
        while True:
            cantidad_str = input_prompt(f"Ingrese la cantidad para '{producto['nombre']} ({presentacion['nombre_presentacion']})' en {presentacion['unidad_medida']}")
            try:
                cantidad = float(cantidad_str)
                if cantidad <= 0:
                    raise ValueError
                break
            except ValueError:
                mostrar_error("Cantidad inválida. Debe ser un número positivo.")
        
        # 6. Calcular precio estimado
        ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(presentacion['id'])
        precio_unit = ultimo_precio if ultimo_precio is not None else 0.0
        precio_estimado_item = cantidad * precio_unit
        
        # 7. Añadir a la lista
        lista_pedidos.append({
            "proveedor_id": proveedor_seleccionado['id'],
            "proveedor": proveedor_seleccionado['nombre'],
            "producto": producto['nombre'],
            "presentacion_id": presentacion['id'],
            "nombre_presentacion": presentacion['nombre_presentacion'],
            "cantidad": cantidad,
            "unidad": presentacion['unidad_medida'],
            "precio_estimado": precio_estimado_item
        })
        
        total_estimado += precio_estimado_item
        mostrar_exito(f"'{producto['nombre']} ({presentacion['nombre_presentacion']})' añadido exitosamente.")
        input("Presione Enter para continuar...")
        
        return lista_pedidos, total_estimado

    def _gestionar_listas_pedidos(self):
        while True:
            clear()
            show_logo()
            console.print("\n[bold cyan]📋 Gestionar Listas de Pedidos[/bold cyan]\n")

            listas = self.listas_pedidos_repo.obtener_todas_las_listas()
            if not listas:
                mostrar_advertencia("No hay listas de pedidos generadas.")
                input("Presione Enter...")
                return

            table = Table(title="Listas de Pedidos", box=box.SIMPLE)
            table.add_column("ID", style="cyan")
            table.add_column("Código", style="green")
            table.add_column("Fecha", style="magenta")
            table.add_column("Estado", style="yellow")
            table.add_column("Generado por", style="blue")
            table.add_column("Procesado por", style="blue")

            for l in listas:
                table.add_row(
                    str(l["id"]),
                    l["codigo_lista"],
                    l["fecha_creacion"].split('T')[0],
                    l["estado"],
                    l["usuario_genero"] if l["usuario_genero"] else "N/A",
                    l["usuario_proceso"] if l["usuario_proceso"] else "Pte."
                )
            console.print(table)

            opcion_menu([1], "Ver Detalles / Surtir / Exportar PDF")
            opcion_menu([2], "Cancelar Lista")
            opcion_menu([3], "Eliminar Lista")
            opcion_menu([4], "Editar Lista (Solo Pendientes)")
            opcion_menu([0], "Volver")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._ver_detalles_lista()
            elif opcion == "2":
                self._cancelar_lista_pedido()
            elif opcion == "3":
                self._eliminar_lista_pedido()
            elif opcion == "4":
                self._editar_lista_pedido()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    def _ver_detalles_lista(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🔍 Detalles de Lista de Pedidos[/bold cyan]\n")
        
        lista_id_str = input_prompt("Ingrese el ID de la lista para gestionar")
        if not lista_id_str.isdigit():
            mostrar_error("ID de lista inválido.")
            input("Presione Enter...")
            return
        lista_id = int(lista_id_str)

        todas = self.listas_pedidos_repo.obtener_todas_las_listas()
        lista_obj = next((l for l in todas if l["id"] == lista_id), None)
        
        if not lista_obj:
            mostrar_error("Lista no encontrada.")
            input("Presione Enter...")
            return

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold green]GESTIONANDO LISTA: {lista_obj['codigo_lista']}[/bold green]")
            console.print(f"Estado: [yellow]{lista_obj['estado']}[/yellow] | Generado por: [blue]{lista_obj['usuario_genero']}[/blue]")
            if lista_obj['usuario_proceso']:
                console.print(f"Procesado por: [blue]{lista_obj['usuario_proceso']}[/blue]")
            console.print("-" * 40)

            items = self.listas_pedidos_repo.obtener_items_lista(lista_id)
            if not items:
                mostrar_advertencia("Esta lista no tiene items.")
                input("Presione Enter...")
                return

            table = Table(box=box.SIMPLE)
            table.add_column("#", style="cyan", justify="center")
            table.add_column("Proveedor", style="blue")
            table.add_column("Producto (Presentación)", style="magenta")
            table.add_column("Cant. Sugerida", justify="right")
            table.add_column("Estado Surtido", justify="center")

            for idx, item in enumerate(items, 1):
                estado_surtido = "[bold green]SI[/bold green]" if item["surtido"] else "[bold red]NO[/bold red]"
                table.add_row(
                    str(idx),
                    item["proveedor_nombre"] if item["proveedor_nombre"] else "N/A",
                    f"{item['producto_nombre']} ({item['presentacion_nombre']})",
                    f"{item['cantidad_sugerida']} {item['unidad_medida']}",
                    estado_surtido
                )
            console.print(table)

            if lista_obj['estado'] in ['CANCELADA', 'SURTIDA']:
                console.print(f"\n[bold yellow]Nota:[/bold yellow] Esta lista ya está {lista_obj['estado']} y no se puede modificar el surtido.")
                opcion_menu([1], "Exportar a PDF")
                opcion_menu([0], "Volver")
            else:
                opcion_menu([1], "Marcar Item como Surtido/No Surtido")
                opcion_menu([2], "Finalizar Proceso de Surtido")
                opcion_menu([3], "Exportar a PDF")
                opcion_menu([0], "Volver")

            opc = input_prompt("Seleccione una opción")
            
            if opc == "1" and lista_obj['estado'] not in ['CANCELADA', 'SURTIDA']:
                selection_input = input_prompt("Ingrese los números (#) de los productos a cambiar (ej: 1,3,5-7)")
                parsed_indices = self._parse_selection_input(selection_input)
                
                if not parsed_indices:
                    mostrar_advertencia("No se ingresaron números válidos.")
                else:
                    count_updated = 0
                    for idx_sel in parsed_indices:
                        if 1 <= idx_sel <= len(items):
                            item_found = items[idx_sel - 1]
                            nuevo_estado = 0 if item_found["surtido"] else 1
                            self.listas_pedidos_repo.actualizar_surtido_item(item_found["id"], nuevo_estado)
                            count_updated += 1
                        else:
                            mostrar_advertencia(f"Número {idx_sel} fuera de rango. Ignorado.")
                    
                    if count_updated > 0:
                        mostrar_exito(f"Se actualizaron {count_updated} productos.")
                input("Presione Enter...")

            elif opc == "2" and lista_obj['estado'] not in ['CANCELADA', 'SURTIDA']:
                # Finalizar proceso
                total_items = len(items)
                surtidos = sum(1 for i in items if i["surtido"])
                pendientes = [i for i in items if not i["surtido"]]

                if surtidos == total_items:
                    nuevo_estado = "SURTIDA"
                elif surtidos == 0:
                    mostrar_advertencia("No has surtido ningún producto. Si deseas cancelar, usa la opción correspondiente en el menú anterior.")
                    input("Presione Enter...")
                    continue
                else:
                    nuevo_estado = "SURTIDA PARCIALMENTE"

                confirm = input_prompt(f"¿Finalizar proceso como '{nuevo_estado}'? (s/n)").lower()
                if confirm == 's':
                    self.listas_pedidos_repo.actualizar_estado_lista(lista_id, nuevo_estado, self.current_user['username'])
                    mostrar_exito(f"Lista marcada como {nuevo_estado} por {self.current_user['username']}.")
                    
                    if pendientes:
                        gen_pendiente = input_prompt(f"Hay {len(pendientes)} productos no surtidos. ¿Generar una nueva lista con ellos? (s/n)").lower()
                        if gen_pendiente == 's':
                            nuevo_codigo = f"PEND-{lista_obj['codigo_lista']}-{datetime.now().strftime('%H%M%S')}"
                            try:
                                nueva_lista_id = self.listas_pedidos_repo.crear_lista_con_items(
                                    nuevo_codigo,
                                    datetime.now().isoformat(),
                                    self.current_user['username'],
                                    [
                                        {
                                            "presentacion_id": dict(p)["presentacion_id"],
                                            "cantidad_sugerida": dict(p)["cantidad_sugerida"],
                                            "proveedor_id": dict(p).get("proveedor_id")
                                        }
                                        for p in pendientes
                                    ],
                                    "GENERADA"
                                )
                                mostrar_exito(f"Nueva lista generada: {nuevo_codigo} (ID: {nueva_lista_id})")
                            except Exception as e:
                                mostrar_error(f"No se pudo generar la lista pendiente: {e}")
                    
                    input("Presione Enter...")
                    break
                
            elif opc == "3" or (opc == "1" and lista_obj['estado'] in ['CANCELADA', 'SURTIDA']):
                export_path = self.config.get_ruta_exportaciones()
                if not os.path.exists(export_path): os.makedirs(export_path)
                output_pdf = os.path.join(export_path, f"lista_pedidos_{lista_obj['codigo_lista']}.pdf")
                
                pdf_data = []
                for item in items:
                    pdf_data.append({
                        "proveedor": item["proveedor_nombre"] if item["proveedor_nombre"] else "N/A",
                        "producto": item["producto_nombre"],
                        "presentacion_id": item["presentacion_id"],
                        "nombre_presentacion": item["presentacion_nombre"],
                        "cantidad": item["cantidad_sugerida"],
                        "unidad": item["unidad_medida"],
                        "surtido": "SI" if item["surtido"] else "NO"
                    })
                
                # Ajustar _generate_order_list_pdf para mostrar estado si es necesario (opcional)
                if self._generate_order_list_pdf(pdf_data, output_pdf, title=f"Lista: {lista_obj['codigo_lista']} ({lista_obj['estado']})", user_gen=lista_obj['usuario_genero'], list_code=lista_obj['codigo_lista']):
                    mostrar_exito(f"PDF generado: {output_pdf}")
                input("Presione Enter...")

            elif opc == "0":
                break

    @role_required(['admin', 'financiero'])
    def _cancelar_lista_pedido(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]🚫 Cancelar Lista de Pedidos[/bold cyan]\n")
        
        lista_id_str = input_prompt("Ingrese el ID de la lista a cancelar")
        if not lista_id_str.isdigit():
            mostrar_error("ID de lista inválido.")
            input("Presione Enter...")
            return
        lista_id = int(lista_id_str)

        confirm = input_prompt(f"¿Desea CANCELAR la lista #{lista_id}? Esta acción quedará registrada con su usuario. (s/n)").lower()
        if confirm == "s":
            self.listas_pedidos_repo.actualizar_estado_lista(lista_id, "CANCELADA", self.current_user['username'])
            mostrar_exito(f"Lista #{lista_id} marcada como CANCELADA por {self.current_user['username']}.")
        else:
            mostrar_advertencia("Acción cancelada.")
        input("Presione Enter...")

    @admin_required
    def _eliminar_lista_pedido(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]❌ Eliminar Lista de Pedidos[/bold cyan]\n")
        
        lista_id_str = input_prompt("Ingrese el ID de la lista a eliminar")
        if not lista_id_str.isdigit():
            mostrar_error("ID de lista inválido.")
            input("Presione Enter...")
            return
        lista_id = int(lista_id_str)

        confirm = input_prompt(f"¿Está seguro de eliminar la lista #{lista_id}? (s/n)").lower()
        if confirm == "s":
            # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
            import auth
            if auth.solicitar_confirmacion_password(self.current_user):
                if self.listas_pedidos_repo.eliminar_lista(lista_id):
                    mostrar_exito(f"Lista #{lista_id} eliminada.")
                else:
                    mostrar_error("No se pudo eliminar la lista.")
            else:
                mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        else:
            mostrar_advertencia("Eliminación cancelada.")
        input("Presione Enter...")

    def _editar_lista_pedido(self):
        clear()
        show_logo()
        console.print("\n[bold cyan]✏️ Editar Lista de Pedidos[/bold cyan]\n")
        
        lista_id_str = input_prompt("Ingrese el ID de la lista a editar")
        if not lista_id_str.isdigit():
            mostrar_error("ID de lista inválido.")
            input("Presione Enter...")
            return
        lista_id = int(lista_id_str)

        todas = self.listas_pedidos_repo.obtener_todas_las_listas()
        lista_obj = next((l for l in todas if l["id"] == lista_id), None)
        
        if not lista_obj:
            mostrar_error("Lista no encontrada.")
            input("Presione Enter...")
            return

        if lista_obj['estado'] not in ('GENERADA', 'PROCESADA'):
            mostrar_error(f"No se puede editar una lista con estado '{lista_obj['estado']}'. Solo listas pendientes.")
            input("Presione Enter...")
            return

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold green]EDITANDO LISTA: {lista_obj['codigo_lista']}[/bold green]")
            
            items = self.listas_pedidos_repo.obtener_items_lista(lista_id)
            if not items:
                mostrar_advertencia("Esta lista no tiene items.")
                input("Presione Enter...")
                return

            table = Table(title="Items de la Lista", box=box.ROUNDED)
            table.add_column("#", style="cyan", justify="center")
            table.add_column("Producto (Presentación)", style="magenta")
            table.add_column("Cantidad Actual", justify="right")
            table.add_column("Unidad", style="yellow")

            for idx, item in enumerate(items, 1):
                table.add_row(
                    str(idx),
                    f"{item['producto_nombre']} ({item['presentacion_nombre']})",
                    str(item["cantidad_sugerida"]),
                    item["unidad_medida"]
                )
            console.print(table)

            console.print("\n[ 1 ] Cambiar Cantidad de un ítem")
            console.print("[ 2 ] Eliminar ítem de la lista")
            console.print("[ 3 ] Agregar nuevo ítem a la lista")
            console.print("[ 0 ] Finalizar edición")

            opc = input_prompt("Seleccione una opción")

            if opc == "1":
                num_item = input_prompt("Número (#) del ítem a modificar")
                if num_item.isdigit():
                    num_item = int(num_item)
                    if 1 <= num_item <= len(items):
                        item_sel = items[num_item - 1]
                        nueva_cant_str = input_prompt(f"Nueva cantidad para {item_sel['presentacion_nombre']}")
                        try:
                            nueva_cant = float(nueva_cant_str)
                            if nueva_cant <= 0: raise ValueError
                            self.listas_pedidos_repo.actualizar_cantidad_item_lista(item_sel["id"], nueva_cant)
                            mostrar_exito("Cantidad actualizada.")
                        except ValueError:
                            mostrar_error("Cantidad inválida.")
                    else:
                        mostrar_error("Número fuera de rango.")
                input("Presione Enter...")

            elif opc == "2":
                num_item = input_prompt("Número (#) del ítem a eliminar")
                if num_item.isdigit():
                    num_item = int(num_item)
                    if 1 <= num_item <= len(items):
                        item_sel = items[num_item - 1]
                        if input_prompt(f"¿Eliminar '{item_sel['presentacion_nombre']}' de la lista? (s/n)").lower() == 's':
                            self.listas_pedidos_repo.eliminar_item_lista_por_id(item_sel["id"])
                            mostrar_exito("Ítem eliminado.")
                    else:
                        mostrar_error("Número fuera de rango.")
                input("Presione Enter...")

            elif opc == "3":
                # Selección de Proveedor
                proveedores = self.proveedores_repo.obtener_todos()
                if not proveedores:
                    mostrar_error("No hay proveedores registrados.")
                    input("Presione Enter...")
                    continue
                
                table_prov = Table(title="Proveedores Disponibles", box=box.ROUNDED)
                table_prov.add_column("ID", style="cyan", width=8)
                table_prov.add_column("Nombre", style="green")
                for p in proveedores:
                    table_prov.add_row(str(p["id"]), p["nombre"])
                console.print(table_prov)

                prov_id_str = input_prompt("ID del proveedor")
                if not prov_id_str.isdigit():
                    mostrar_error("ID inválido.")
                    input("Presione Enter...")
                    continue
                
                prov_id = int(prov_id_str)
                prov_obj = self.proveedores_repo.obtener_por_id(prov_id)
                if not prov_obj:
                    mostrar_error("Proveedor no encontrado.")
                    input("Presione Enter...")
                    continue

                # Búsqueda y Selección de Presentación
                search_term = input_prompt(f"Buscar producto de '{prov_obj['nombre']}' (Vacío para todos)").strip()
                presentaciones_prov = self.rel_repo.obtener_presentaciones_por_proveedor(prov_id)
                
                if not presentaciones_prov:
                    mostrar_advertencia("Este proveedor no tiene productos asignados.")
                    input("Presione Enter...")
                    continue

                if search_term:
                    search_norm = self._normalize_string(search_term.lower())
                    presentaciones_prov = [
                        p for p in presentaciones_prov 
                        if search_norm in self._normalize_string(p['producto_nombre'].lower()) 
                        or search_norm in self._normalize_string(p['nombre_presentacion'].lower())
                    ]

                if not presentaciones_prov:
                    mostrar_advertencia(f"No se encontraron productos que coincidan con '{search_term}'.")
                    input("Presione Enter...")
                    continue

                table_pres = Table(title=f"Presentaciones de {prov_obj['nombre']} (Filtro: '{search_term or 'Todos'}')", box=box.ROUNDED)
                table_pres.add_column("ID", justify="center", style="cyan", width=8)
                table_pres.add_column("Producto", style="green bold", ratio=3)
                table_pres.add_column("Presentación", style="magenta", ratio=3)
                table_pres.add_column("Unidad", style="yellow", ratio=1)
                table_pres.add_column("Último Precio", justify="right")
                
                moneda = self.config.get_moneda()
                for pres in presentaciones_prov:
                    ultimo_precio = self.precios_repo.obtener_ultimo_precio_presentacion(pres['id'])
                    table_pres.add_row(
                        str(pres['id']),
                        pres['producto_nombre'],
                        pres['nombre_presentacion'],
                        pres['unidad_medida'],
                        f"{moneda} {ultimo_precio:.2f}" if ultimo_precio is not None else "N/A"
                    )
                console.print(table_pres)

                pres_id_str = input_prompt("ID de la presentación a añadir")
                if not pres_id_str.isdigit():
                    mostrar_error("ID inválido.")
                    input("Presione Enter...")
                    continue
                
                pres_id = int(pres_id_str)
                selected_pres = next((p for p in presentaciones_prov if p["id"] == pres_id), None)
                if not selected_pres:
                    mostrar_error("ID no encontrado en los resultados.")
                    input("Presione Enter...")
                    continue
                
                cant_str = input_prompt(f"Ingrese la cantidad para '{selected_pres['producto_nombre']} ({selected_pres['nombre_presentacion']})'")
                try:
                    cantidad = float(cant_str)
                    if cantidad <= 0: raise ValueError
                    self.listas_pedidos_repo.agregar_item_lista(lista_id, pres_id, cantidad, proveedor_id=prov_id)
                    mostrar_exito("Producto añadido exitosamente a la lista.")
                except ValueError:
                    mostrar_error("Cantidad inválida.")
                
                input("Presione Enter...")

            elif opc == "0":
                break
        
        mostrar_info("Edición finalizada.")
        input("Presione Enter...")