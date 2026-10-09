# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console
from datetime import datetime, timedelta

from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.eventos_repo import EventosRepository
from core.repositories.recetas_repo import RecetasRepository
from core.repositories.presentaciones_repo import PresentacionesRepository
from core.config_manager import ConfigManager
import json
import os
from reportlab.lib.pagesizes import LETTER
from reportlab.platypus import SimpleDocTemplate, Table as RLTable, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from core.privileges import admin_required, role_required

console = Console()

class EventosModule:
    def __init__(self, current_user):
        self.eventos_repo = EventosRepository()
        self.recetas_repo = RecetasRepository()
        self.presentaciones_repo = PresentacionesRepository()
        self.config_manager = ConfigManager()
        self.current_user = current_user

    def menu(self):
        role = self.current_user.get('role', 'comun').lower()
        
        # Mapeo de opciones permitidas:
        # 1: Ver, 2: Reg, 3: Edit, 4: Elim, 5: Gest Menú, 6: Próximos, 7: WhatsApp, 8: Insumos, 0: Volver
        ACCESOS = {
            'owner': ["1", "2", "3", "4", "5", "6", "7", "8", "0"],
            'admin': ["1", "2", "3", "4", "5", "6", "7", "8", "0"],
            'operativo': ["1", "2", "3", "5", "6", "7", "8", "0"],
            'comun': ["1", "6", "7", "0"] # Solo consulta y compartir
        }
        
        mis_opciones = ACCESOS.get(role, ["0"])

        while True:
            clear()
            show_logo()
            console.print(f"\n[bold green]🗓️ Gestión de Eventos[/bold green] - Rol: [bold white]{role.upper()}[/bold white]\n")

            if "1" in mis_opciones: opcion_menu([1], "Ver Listado de Eventos")
            if "2" in mis_opciones: opcion_menu([2], "Registrar Nuevo Evento")
            if "3" in mis_opciones: opcion_menu([3], "Editar Evento Existente")
            if "4" in mis_opciones: opcion_menu([4], "Eliminar Evento")
            if "5" in mis_opciones: opcion_menu([5], "Gestionar Menú de Eventos")
            if "6" in mis_opciones: opcion_menu([6], "Eventos Próximos (1 Semana)")
            if "7" in mis_opciones: opcion_menu([7], "Compartir Evento por WhatsApp")
            if "8" in mis_opciones: opcion_menu([8], "Calcular Insumos de Evento")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            try:
                # Validar si la opción elegida está permitida para el rol actual
                if opcion != "0" and opcion not in mis_opciones:
                    mostrar_error(f"Acceso restringido: El rol '{role.upper()}' no tiene permisos para esta sección.")
                    input("Presione Enter...")
                    continue

                if opcion == "1":
                    self._ver_eventos()
                elif opcion == "2":
                    self._registrar_evento()
                elif opcion == "3":
                    self._editar_evento()
                elif opcion == "4":
                    self._eliminar_evento()
                elif opcion == "5":
                    self._gestionar_menu_eventos()
                elif opcion == "6":
                    self._ver_eventos_proximos()
                elif opcion == "7":
                    self._compartir_evento_whatsapp()
                elif opcion == "8":
                    self._calcular_insumos_evento()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Go back to main eventos menu

    def _ver_eventos(self):
        clear()
        show_logo()
        console.print("""
[bold green]📋 Ver Eventos[/bold green]
""")
        events = self.eventos_repo.get_all_events()
        if not events:
            mostrar_advertencia("No hay eventos registrados.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)
        input("Presione Enter para volver...")

    @admin_required
    def _registrar_evento(self):
        clear()
        show_logo()
        console.print("""
[bold green]➕ Registrar Nuevo Evento[/bold green]
""")
        mostrar_info("Seleccione el tipo de evento:")
        opcion_menu([1], "Grupo")
        opcion_menu([2], "General")
        opcion_salida()

        tipo_evento_general = input_prompt("Tipo de evento")
        if tipo_evento_general == "1":
            event_type = "grupo"
        elif tipo_evento_general == "2":
            event_type = "general"
        elif tipo_evento_general == "0":
            return
        else:
            mostrar_error("Opción inválida.")
            input("Presione Enter...")
            return

        fecha_str = input_prompt("Fecha del evento (YYYY-MM-DD)")
        try:
            datetime.strptime(fecha_str, "%Y-%m-%d")
        except ValueError:
            mostrar_error("Formato de fecha inválido. Use YYYY-MM-DD.")
            input("Presione Enter...")
            return

        lugar = input_prompt("Lugar del evento")
        if not lugar:
            mostrar_error("El lugar del evento no puede estar vacío.")
            input("Presione Enter...")
            return

        num_personas_str = input_prompt("Número de personas")
        try:
            numero_personas = int(num_personas_str)
            if numero_personas <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Número de personas inválido. Debe ser un número entero positivo.")
            input("Presione Enter...")
            return

        details = {}
        if event_type == "grupo":
            mostrar_info("Tipo de Grupo:")
            opcion_menu([1], "Coffee Break")
            opcion_menu([2], "Reunión")
            opcion_menu([3], "Privado")
            tipo_grupo_choice = input_prompt("Seleccione tipo de grupo")
            if tipo_grupo_choice == "1":
                details["tipo_grupo"] = "coffee break"
            elif tipo_grupo_choice == "2":
                details["tipo_grupo"] = "reunion"
            elif tipo_grupo_choice == "3":
                details["tipo_grupo"] = "privado"
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")
                return

            details["lleva_galletas"] = 1 if input_prompt("¿Lleva galletas? (s/n)").lower() == "s" else 0
            details["lleva_cafe"] = 1 if input_prompt("¿Lleva café? (s/n)").lower() == "s" else 0
            details["lleva_platillo"] = 1 if input_prompt("¿Lleva platillo? (s/n)").lower() == "s" else 0

            details["platillo_id"] = None
            details["complementos_ids"] = None

            if details["lleva_platillo"]:
                platillos = self.eventos_repo.get_event_menu_items(tipo="platillo")
                if platillos:
                    table_plat = Table(box=box.SIMPLE, title="Platillos Disponibles")
                    table_plat.add_column("ID", style="cyan")
                    table_plat.add_column("Nombre")
                    for p in platillos:
                        table_plat.add_row(str(p["id"]), p["nombre"])
                    console.print(table_plat)
                    platillo_id_str = input_prompt("Seleccione el ID del platillo")
                    if platillo_id_str.isdigit():
                        platillo_id = int(platillo_id_str)
                        if self.eventos_repo.get_event_menu_item_by_id(platillo_id) and \
                           self.eventos_repo.get_event_menu_item_by_id(platillo_id)["tipo"] == "platillo":
                            details["platillo_id"] = platillo_id
                        else:
                            mostrar_error("ID de platillo inválido.")
                            input("Presione Enter...")
                            return
                    else:
                        mostrar_error("ID de platillo inválido.")
                        input("Presione Enter...")
                        return
                else:
                    mostrar_advertencia("No hay platillos registrados. Registre platillos desde 'Gestionar Menú de Eventos'.")
                    input("Presione Enter...")
            
                complementos = self.eventos_repo.get_event_menu_items(tipo="complemento")
                if complementos:
                    table_comp = Table(box=box.SIMPLE, title="Complementos Disponibles")
                    table_comp.add_column("ID", style="cyan")
                    table_comp.add_column("Nombre")
                    for c in complementos:
                        table_comp.add_row(str(c["id"]), c["nombre"])
                    console.print(table_comp)
                    complementos_ids_str = input_prompt("Seleccione los IDs de los complementos (separados por coma)")
                    if complementos_ids_str:
                        comp_ids = [int(i.strip()) for i in complementos_ids_str.split(',') if i.strip().isdigit()]
                        valid_comp_ids = []
                        for comp_id in comp_ids:
                            if self.eventos_repo.get_event_menu_item_by_id(comp_id) and \
                               self.eventos_repo.get_event_menu_item_by_id(comp_id)["tipo"] == "complemento":
                                valid_comp_ids.append(str(comp_id))
                            else:
                                mostrar_advertencia(f"ID de complemento '{comp_id}' inválido. Será ignorado.")
                        details["complementos_ids"] = ",".join(valid_comp_ids)
                else:
                    mostrar_advertencia("No hay complementos registrados. Registre complementos desde 'Gestionar Menú de Eventos'.")
                    input("Presione Enter...")

        elif event_type == "general":
            details["tipo_evento_especifico"] = input_prompt("Tipo de evento (ej. Boda, Cumpleaños, Conferencia)")
            if not details["tipo_evento_especifico"]:
                mostrar_error("El tipo de evento específico no puede estar vacío.")
                input("Presione Enter...")
                return

            details["entrada_id"] = None
            details["platillo_id"] = None
            details["postre_id"] = None

            entradas = self.eventos_repo.get_event_menu_items(tipo="entrada")
            if entradas:
                table_entr = Table(box=box.SIMPLE, title="Entradas Disponibles")
                table_entr.add_column("ID", style="cyan")
                table_entr.add_column("Nombre")
                for e in entradas:
                    table_entr.add_row(str(e["id"]), e["nombre"])
                console.print(table_entr)
                entrada_id_str = input_prompt("Seleccione el ID de la entrada (0 para omitir)")
                if entrada_id_str.isdigit() and int(entrada_id_str) != 0:
                    entrada_id = int(entrada_id_str)
                    if self.eventos_repo.get_event_menu_item_by_id(entrada_id) and \
                       self.eventos_repo.get_event_menu_item_by_id(entrada_id)["tipo"] == "entrada":
                        details["entrada_id"] = entrada_id
                    else:
                        mostrar_error("ID de entrada inválido.")
                        input("Presione Enter...")
                        return
                elif int(entrada_id_str) != 0:
                    mostrar_error("ID de entrada inválido.")
                    input("Presione Enter...")
                    return
            
            platillos = self.eventos_repo.get_event_menu_items(tipo="platillo")
            if platillos:
                table_plat = Table(box=box.SIMPLE, title="Platillos Disponibles")
                table_plat.add_column("ID", style="cyan")
                table_plat.add_column("Nombre")
                for p in platillos:
                    table_plat.add_row(str(p["id"]), p["nombre"])
                console.print(table_plat)
                platillo_id_str = input_prompt("Seleccione el ID del platillo (0 para omitir)")
                if platillo_id_str.isdigit() and int(platillo_id_str) != 0:
                    platillo_id = int(platillo_id_str)
                    if self.eventos_repo.get_event_menu_item_by_id(platillo_id) and \
                       self.eventos_repo.get_event_menu_item_by_id(platillo_id)["tipo"] == "platillo":
                        details["platillo_id"] = platillo_id
                    else:
                        mostrar_error("ID de platillo inválido.")
                        input("Presione Enter...")
                        return
                elif int(platillo_id_str) != 0:
                    mostrar_error("ID de platillo inválido.")
                    input("Presione Enter...")
                    return

            postres = self.eventos_repo.get_event_menu_items(tipo="postre")
            if postres:
                table_post = Table(box=box.SIMPLE, title="Postres Disponibles")
                table_post.add_column("ID", style="cyan")
                table_post.add_column("Nombre")
                for d in postres:
                    table_post.add_row(str(d["id"]), d["nombre"])
                console.print(table_post)
                postre_id_str = input_prompt("Seleccione el ID del postre (0 para omitir)")
                if postre_id_str.isdigit() and int(postre_id_str) != 0:
                    postre_id = int(postre_id_str)
                    if self.eventos_repo.get_event_menu_item_by_id(postre_id) and \
                       self.eventos_repo.get_event_menu_item_by_id(postre_id)["tipo"] == "postre":
                        details["postre_id"] = postre_id
                    else:
                        mostrar_error("ID de postre inválido.")
                        input("Presione Enter...")
                        return
                elif int(postre_id_str) != 0:
                    mostrar_error("ID de postre inválido.")
                    input("Presione Enter...")
                    return
            
            details["lleva_pastel"] = 1 if input_prompt("¿Lleva pastel? (s/n)").lower() == "s" else 0

        try:
            event_id = self.eventos_repo.add_event(event_type, fecha_str, lugar, numero_personas, details)
            if event_id:
                mostrar_exito(f"Evento registrado exitosamente con ID: {event_id}")
            else:
                mostrar_error("Error al registrar el evento.")
        except Exception as e:
            mostrar_error(f"Error al registrar el evento: {e}")
        input("Presione Enter...")

    @admin_required
    def _editar_evento(self):
        clear()
        show_logo()
        console.print("""
[bold green]✏️ Editar Evento[/bold green]
""")
        events = self.eventos_repo.get_all_events()
        if not events:
            mostrar_advertencia("No hay eventos registrados para editar.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)

        event_id_str = input_prompt("Ingrese el ID del evento a editar")
        if not event_id_str.isdigit():
            mostrar_error("ID de evento inválido.")
            input("Presione Enter...")
            return
        event_id = int(event_id_str)

        event = self.eventos_repo.get_event_by_id(event_id)
        if not event:
            mostrar_error("Evento no encontrado.")
            input("Presione Enter...")
            return

        mostrar_info(f"Editando evento ID: {event_id} (Tipo: {event['tipo_evento_general']})")
        
        # General Event details
        fecha_str = input_prompt(f"Fecha del evento (YYYY-MM-DD, actual: {event['fecha']})", default=event['fecha'])
        try:
            datetime.strptime(fecha_str, "%Y-%m-%d")
        except ValueError:
            mostrar_error("Formato de fecha inválido. Se mantendrá la fecha actual.")
            fecha_str = event['fecha']

        lugar = input_prompt(f"Lugar del evento (actual: {event['lugar']})", default=event['lugar'])
        if not lugar:
            mostrar_error("El lugar del evento no puede estar vacío. Se mantendrá el actual.")
            lugar = event['lugar']

        num_personas_str = input_prompt(f"Número de personas (actual: {event['numero_personas']})", default=str(event['numero_personas']))
        try:
            numero_personas = int(num_personas_str)
            if numero_personas <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Número de personas inválido. Se mantendrá el actual.")
            numero_personas = event['numero_personas']

        updated_details = {}
        event_type = event['tipo_evento_general']

        if event_type == "grupo":
            mostrar_info(f"Tipo de Grupo (actual: {event['tipo_grupo']}):")
            opcion_menu([1], "Coffee Break")
            opcion_menu([2], "Reunión")
            opcion_menu([3], "Privado")
            tipo_grupo_choice = input_prompt("Seleccione nuevo tipo de grupo (dejar vacío para mantener)")
            if tipo_grupo_choice == "1":
                updated_details["tipo_grupo"] = "coffee break"
            elif tipo_grupo_choice == "2":
                updated_details["tipo_grupo"] = "reunion"
            elif tipo_grupo_choice == "3":
                updated_details["tipo_grupo"] = "privado"
            else:
                updated_details["tipo_grupo"] = event['tipo_grupo'] # Keep current

            updated_details["lleva_galletas"] = 1 if input_prompt(f"¿Lleva galletas? (s/n, actual: {'sí' if event['lleva_galletas'] else 'no'})").lower() == "s" else 0 if input_prompt(f"¿Lleva galletas? (s/n, actual: {'sí' if event['lleva_galletas'] else 'no'})").lower() == "n" else event['lleva_galletas']
            updated_details["lleva_cafe"] = 1 if input_prompt(f"¿Lleva café? (s/n, actual: {'sí' if event['lleva_cafe'] else 'no'})").lower() == "s" else 0 if input_prompt(f"¿Lleva café? (s/n, actual: {'sí' if event['lleva_cafe'] else 'no'})").lower() == "n" else event['lleva_cafe']
            updated_details["lleva_platillo"] = 1 if input_prompt(f"¿Lleva platillo? (s/n, actual: {'sí' if event['lleva_platillo'] else 'no'})").lower() == "s" else 0 if input_prompt(f"¿Lleva platillo? (s/n, actual: {'sí' if event['lleva_platillo'] else 'no'})").lower() == "n" else event['lleva_platillo']

            updated_details["platillo_id"] = event["platillo_id"]
            updated_details["complementos_ids"] = event["complementos_ids"]

            if updated_details["lleva_platillo"]:
                platillos = self.eventos_repo.get_event_menu_items(tipo="platillo")
                if platillos:
                    table_plat = Table(box=box.SIMPLE, title="Platillos Disponibles")
                    table_plat.add_column("ID", style="cyan")
                    table_plat.add_column("Nombre")
                    for p in platillos:
                        table_plat.add_row(str(p["id"]), p["nombre"])
                    console.print(table_plat)
                    platillo_id_str = input_prompt(f"Seleccione el ID del platillo (actual: {event['platillo_nombre_grupo'] or 'Ninguno'}, 0 para omitir/mantener)")
                    if platillo_id_str.isdigit():
                        platillo_id = int(platillo_id_str)
                        if platillo_id == 0:
                            updated_details["platillo_id"] = None
                        elif self.eventos_repo.get_event_menu_item_by_id(platillo_id) and \
                             self.eventos_repo.get_event_menu_item_by_id(platillo_id)["tipo"] == "platillo":
                            updated_details["platillo_id"] = platillo_id
                        else:
                            mostrar_error("ID de platillo inválido. Se mantendrá el actual.")
                    else:
                        mostrar_error("ID de platillo inválido. Se mantendrá el actual.")
                else:
                    mostrar_advertencia("No hay platillos registrados.")

                complementos = self.eventos_repo.get_event_menu_items(tipo="complemento")
                if complementos:
                    table_comp = Table(box=box.SIMPLE, title="Complementos Disponibles")
                    table_comp.add_column("ID", style="cyan")
                    table_comp.add_column("Nombre")
                    for c in complementos:
                        table_comp.add_row(str(c["id"]), c["nombre"])
                    console.print(table_comp)
                    current_complement_names = ", ".join([self.eventos_repo.get_event_menu_item_by_id(int(c_id))["nombre"] for c_id in event['complementos_ids'].split(',') if c_id.strip().isdigit()]) if event['complementos_ids'] else "Ninguno"
                    complementos_ids_str = input_prompt(f"Seleccione los IDs de los complementos (separados por coma, actual: {current_complement_names}, 0 para omitir/mantener)")
                    if complementos_ids_str:
                        if complementos_ids_str == "0":
                            updated_details["complementos_ids"] = None
                        else:
                            comp_ids = [int(i.strip()) for i in complementos_ids_str.split(',') if i.strip().isdigit()]
                            valid_comp_ids = []
                            for comp_id in comp_ids:
                                if self.eventos_repo.get_event_menu_item_by_id(comp_id) and \
                                   self.eventos_repo.get_event_menu_item_by_id(comp_id)["tipo"] == "complemento":
                                    valid_comp_ids.append(str(comp_id))
                                else:
                                    mostrar_advertencia(f"ID de complemento '{comp_id}' inválido. Será ignorado.")
                            updated_details["complementos_ids"] = ",".join(valid_comp_ids)
                    
                else:
                    mostrar_advertencia("No hay complementos registrados.")


        elif event_type == "general":
            updated_details["tipo_evento_especifico"] = input_prompt(f"Tipo de evento (ej. Boda, Cumpleaños, Conferencia, actual: {event['tipo_evento_especifico']})", default=event['tipo_evento_especifico'])
            if not updated_details["tipo_evento_especifico"]:
                mostrar_error("El tipo de evento específico no puede estar vacío. Se mantendrá el actual.")
                updated_details["tipo_evento_especifico"] = event['tipo_evento_especifico']

            updated_details["entrada_id"] = event["entrada_id"]
            updated_details["platillo_id"] = event["platillo_id_general"]
            updated_details["postre_id"] = event["postre_id"]

            entradas = self.eventos_repo.get_event_menu_items(tipo="entrada")
            if entradas:
                table_entr = Table(box=box.SIMPLE, title="Entradas Disponibles")
                table_entr.add_column("ID", style="cyan")
                table_entr.add_column("Nombre")
                for e in entradas:
                    table_entr.add_row(str(e["id"]), e["nombre"])
                console.print(table_entr)
                entrada_id_str = input_prompt(f"Seleccione el ID de la entrada (actual: {event['entrada_nombre_general'] or 'Ninguno'}, 0 para omitir/mantener)")
                if entrada_id_str.isdigit():
                    entrada_id = int(entrada_id_str)
                    if entrada_id == 0:
                        updated_details["entrada_id"] = None
                    elif self.eventos_repo.get_event_menu_item_by_id(entrada_id) and \
                         self.eventos_repo.get_event_menu_item_by_id(entrada_id)["tipo"] == "entrada":
                        updated_details["entrada_id"] = entrada_id
                    else:
                        mostrar_error("ID de entrada inválido. Se mantendrá el actual.")
                else:
                    mostrar_error("ID de entrada inválido. Se mantendrá el actual.")
            
            platillos = self.eventos_repo.get_event_menu_items(tipo="platillo")
            if platillos:
                table_plat = Table(box=box.SIMPLE, title="Platillos Disponibles")
                table_plat.add_column("ID", style="cyan")
                table_plat.add_column("Nombre")
                for p in platillos:
                    table_plat.add_row(str(p["id"]), p["nombre"])
                console.print(table_plat)
                platillo_id_str = input_prompt(f"Seleccione el ID del platillo (actual: {event['platillo_nombre_general'] or 'Ninguno'}, 0 para omitir/mantener)")
                if platillo_id_str.isdigit():
                    platillo_id = int(platillo_id_str)
                    if platillo_id == 0:
                        updated_details["platillo_id"] = None
                    elif self.eventos_repo.get_event_menu_item_by_id(platillo_id) and \
                         self.eventos_repo.get_event_menu_item_by_id(platillo_id)["tipo"] == "platillo":
                        updated_details["platillo_id"] = platillo_id
                    else:
                        mostrar_error("ID de platillo inválido. Se mantendrá el actual.")
                else:
                    mostrar_error("ID de platillo inválido. Se mantendrá el actual.")

            postres = self.eventos_repo.get_event_menu_items(tipo="postre")
            if postres:
                table_post = Table(box=box.SIMPLE, title="Postres Disponibles")
                table_post.add_column("ID", style="cyan")
                table_post.add_column("Nombre")
                for d in postres:
                    table_post.add_row(str(d["id"]), d["nombre"])
                console.print(table_post)
                postre_id_str = input_prompt(f"Seleccione el ID del postre (actual: {event['postre_nombre_general'] or 'Ninguno'}, 0 para omitir/mantener)")
                if postre_id_str.isdigit():
                    postre_id = int(postre_id_str)
                    if postre_id == 0:
                        updated_details["postre_id"] = None
                    elif self.eventos_repo.get_event_menu_item_by_id(postre_id) and \
                         self.eventos_repo.get_event_menu_item_by_id(postre_id)["tipo"] == "postre":
                        updated_details["postre_id"] = postre_id
                    else:
                        mostrar_error("ID de postre inválido. Se mantendrá el actual.")
                else:
                    mostrar_error("ID de postre inválido. Se mantendrá el actual.")
            
            updated_details["lleva_pastel"] = 1 if input_prompt(f"¿Lleva pastel? (s/n, actual: {'sí' if event['lleva_pastel'] else 'no'})").lower() == "s" else 0 if input_prompt(f"¿Lleva pastel? (s/n, actual: {'sí' if event['lleva_pastel'] else 'no'})").lower() == "n" else event['lleva_pastel']

        try:
            if self.eventos_repo.update_event(event_id, event_type, fecha_str, lugar, numero_personas, updated_details):
                mostrar_exito(f"Evento ID {event_id} actualizado exitosamente.")
            else:
                mostrar_error("Error al actualizar el evento.")
        except Exception as e:
            mostrar_error(f"Error al actualizar el evento: {e}")
        input("Presione Enter...")


    @admin_required
    def _eliminar_evento(self):
        clear()
        show_logo()
        console.print("""
[bold green]❌ Eliminar Evento[/bold green]
""")
        events = self.eventos_repo.get_all_events()
        if not events:
            mostrar_advertencia("No hay eventos registrados para eliminar.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)

        event_id_str = input_prompt("Ingrese el ID del evento a eliminar")
        if not event_id_str.isdigit():
            mostrar_error("ID de evento inválido.")
            input("Presione Enter...")
            return
        event_id = int(event_id_str)

        event = self.eventos_repo.get_event_by_id(event_id)
        if not event:
            mostrar_error("Evento no encontrado.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar el evento ID {event_id} ({event['tipo_evento_general']} - {event['fecha']})? (s/n)").lower()
        if confirm == "s":
            # NUEVA CAPA DE SEGURIDAD: Confirmación por contraseña
            import auth
            if auth.solicitar_confirmacion_password(self.current_user):
                try:
                    if self.eventos_repo.delete_event(event_id):
                        mostrar_exito(f"Evento ID {event_id} eliminado exitosamente.")
                    else:
                        mostrar_error("Error al eliminar el evento.")
                except Exception as e:
                    mostrar_error(f"Error al eliminar el evento: {e}")
            else:
                mostrar_advertencia("Eliminación cancelada: Verificación de identidad fallida.")
        else:
            mostrar_advertencia("Eliminación cancelada.")

        input("Presione Enter...")

    def _gestionar_menu_eventos(self):
        while True:
            clear()
            show_logo()
            console.print("""
[bold green]🍽️ Gestión de Menú de Eventos[/bold green]
""")
            items = self.eventos_repo.get_event_menu_items()
            if items:
                table_menu = Table(box=box.SIMPLE, title="Items de Menú de Eventos")
                table_menu.add_column("ID", style="cyan")
                table_menu.add_column("Nombre")
                table_menu.add_column("Tipo")
                table_menu.add_column("Descripción")
                for item in items:
                    table_menu.add_row(str(item["id"]), item["nombre"], item["tipo"], item["descripcion"] or "")
                console.print(table_menu)
            else:
                mostrar_advertencia("No hay items de menú de eventos registrados.")

            console.print("""
1. ➕ Agregar Item al Menú
2. ✏️ Editar Item del Menú
3. ❌ Eliminar Item del Menú
0. 🚪 Volver
""")
            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._add_menu_item()
            elif opcion == "2":
                self._edit_menu_item()
            elif opcion == "3":
                self._delete_menu_item()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")

    @admin_required
    def _add_menu_item(self):
        clear()
        show_logo()
        console.print("""
[bold green]➕ Agregar Item al Menú de Eventos[/bold green]
""")
        nombre = input_prompt("Nombre del item")
        if not nombre:
            mostrar_error("El nombre no puede estar vacío.")
            input("Presione Enter...")
            return

        mostrar_info("Tipo de Item:")
        opcion_menu([1], "Platillo")
        opcion_menu([2], "Entrada")
        opcion_menu([3], "Postre")
        opcion_menu([4], "Complemento")
        tipo_choice = input_prompt("Seleccione el tipo")
        
        tipo_map = {"1": "platillo", "2": "entrada", "3": "postre", "4": "complemento"}
        tipo = tipo_map.get(tipo_choice)

        if not tipo:
            mostrar_error("Tipo de item inválido.")
            input("Presione Enter...")
            return
        
        if self.eventos_repo.get_event_menu_item_by_name_and_type(nombre, tipo):
            mostrar_error(f"Ya existe un item '{nombre}' de tipo '{tipo}'.")
            input("Presione Enter...")
            return

        descripcion = input_prompt("Descripción (opcional)", default="")
        
        # Selección de receta
        receta_id = None
        if input_prompt("¿Desea asociar una receta a este item? (s/n)").lower() == "s":
            recetas = self.recetas_repo.obtener_todas_recetas()
            if recetas:
                table_recetas = Table(box=box.SIMPLE, title="Recetas Disponibles")
                table_recetas.add_column("ID", style="cyan")
                table_recetas.add_column("Nombre")
                for r in recetas:
                    table_recetas.add_row(str(r["id"]), r["nombre"])
                console.print(table_recetas)
                receta_id_str = input_prompt("Ingrese el ID de la receta")
                if receta_id_str.isdigit() and self.recetas_repo.obtener_receta_por_id(int(receta_id_str)):
                    receta_id = int(receta_id_str)
                else:
                    mostrar_advertencia("ID de receta inválido. No se asociará ninguna receta.")
            else:
                mostrar_advertencia("No hay recetas registradas para asociar.")

        try:
            item_id = self.eventos_repo.add_event_menu_item(nombre, tipo, descripcion, receta_id)
            if item_id:
                mostrar_exito(f"Item '{nombre}' ({tipo}) agregado exitosamente.")
            else:
                mostrar_error("Error al agregar el item.")
        except Exception as e:
            mostrar_error(f"Error al agregar el item: {e}")
        input("Presione Enter...")

    @admin_required
    def _edit_menu_item(self):
        clear()
        show_logo()
        console.print("""
[bold green]✏️ Editar Item del Menú de Eventos[/bold green]
""")
        items = self.eventos_repo.get_event_menu_items()
        if not items:
            mostrar_advertencia("No hay items de menú para editar.")
            input("Presione Enter...")
            return
        
        table_menu = Table(box=box.SIMPLE, title="Items de Menú de Eventos")
        table_menu.add_column("ID", style="cyan")
        table_menu.add_column("Nombre")
        table_menu.add_column("Tipo")
        table_menu.add_column("Receta Asociada")
        for item in items:
            receta = self.recetas_repo.obtener_receta_por_id(item["receta_id"]) if item["receta_id"] else None
            receta_nombre = receta["nombre"] if receta else "Ninguna"
            table_menu.add_row(str(item["id"]), item["nombre"], item["tipo"], receta_nombre)
        console.print(table_menu)

        item_id_str = input_prompt("Ingrese el ID del item a editar")
        if not item_id_str.isdigit():
            mostrar_error("ID de item inválido.")
            input("Presione Enter...")
            return
        item_id = int(item_id_str)

        item = self.eventos_repo.get_event_menu_item_by_id(item_id)
        if not item:
            mostrar_error("Item no encontrado.")
            input("Presione Enter...")
            return
        
        nombre = input_prompt(f"Nombre (actual: {item['nombre']})", default=item['nombre'])
        if not nombre:
            nombre = item['nombre']

        mostrar_info(f"Tipo de Item (actual: {item['tipo']}):")
        opcion_menu([1], "Platillo")
        opcion_menu([2], "Entrada")
        opcion_menu([3], "Postre")
        opcion_menu([4], "Complemento")
        tipo_choice = input_prompt("Seleccione el nuevo tipo (vacio para mantener)")
        
        tipo_map = {"1": "platillo", "2": "entrada", "3": "postre", "4": "complemento"}
        tipo = tipo_map.get(tipo_choice, item['tipo'])

        descripcion = input_prompt(f"Descripción (actual: {item['descripcion'] or 'Ninguna'})", default=item['descripcion'] or "")
        
        # Selección de receta
        receta_id = item["receta_id"]
        if input_prompt(f"¿Desea cambiar la receta asociada? (s/n)").lower() == "s":
            recetas = self.recetas_repo.obtener_todas_recetas()
            if recetas:
                table_recetas = Table(box=box.SIMPLE, title="Recetas Disponibles")
                table_recetas.add_column("ID", style="cyan")
                table_recetas.add_column("Nombre")
                for r in recetas:
                    table_recetas.add_row(str(r["id"]), r["nombre"])
                console.print(table_recetas)
                receta_id_str = input_prompt("Ingrese el ID de la receta (0 para quitar asociación)")
                if receta_id_str.isdigit():
                    rid = int(receta_id_str)
                    if rid == 0:
                        receta_id = None
                    elif self.recetas_repo.obtener_receta_por_id(rid):
                        receta_id = rid
                    else:
                        mostrar_advertencia("ID de receta inválido. Se mantendrá la actual.")
                else:
                    mostrar_advertencia("Entrada inválida. Se mantendrá la actual.")
            else:
                mostrar_advertencia("No hay recetas registradas.")

        try:
            if self.eventos_repo.update_event_menu_item(item_id, nombre, tipo, descripcion, receta_id):
                mostrar_exito(f"Item ID {item_id} actualizado exitosamente.")
            else:
                mostrar_error("Error al actualizar el item.")
        except Exception as e:
            mostrar_error(f"Error al actualizar el item: {e}")
        input("Presione Enter...")

    @admin_required
    def _delete_menu_item(self):
        clear()
        show_logo()
        console.print("""
[bold green]❌ Eliminar Item del Menú de Eventos[/bold green]
""")
        items = self.eventos_repo.get_event_menu_items()
        if not items:
            mostrar_advertencia("No hay items de menú para eliminar.")
            input("Presione Enter...")
            return
        
        table_menu = Table(box=box.SIMPLE, title="Items de Menú de Eventos")
        table_menu.add_column("ID", style="cyan")
        table_menu.add_column("Nombre")
        table_menu.add_column("Tipo")
        table_menu.add_column("Descripción")
        for item in items:
            table_menu.add_row(str(item["id"]), item["nombre"], item["tipo"], item["descripcion"] or "")
        console.print(table_menu)

        item_id_str = input_prompt("Ingrese el ID del item a eliminar")
        if not item_id_str.isdigit():
            mostrar_error("ID de item inválido.")
            input("Presione Enter...")
            return
        item_id = int(item_id_str)

        item = self.eventos_repo.get_event_menu_item_by_id(item_id)
        if not item:
            mostrar_error("Item no encontrado.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar el item '{item['nombre']}' ({item['tipo']})? (s/n)").lower()
        if confirm == "s":
            try:
                if self.eventos_repo.delete_event_menu_item(item_id):
                    mostrar_exito(f"Item '{item['nombre']}' eliminado exitosamente.")
                else:
                    mostrar_error("Error al eliminar el item.")
            except Exception as e:
                mostrar_error(f"Error al eliminar el item: {e}")
        else:
            mostrar_advertencia("Eliminación de item cancelada.")
        input("Presione Enter...")

    def _ver_eventos_proximos(self):
        clear()
        show_logo()
        console.print("""
[bold green]📆 Eventos Próximos (1 Semana)[/bold green]
""")
        today = datetime.now()
        one_week_from_now = today + timedelta(days=7)
        
        events = self.eventos_repo.get_upcoming_events(today.strftime("%Y-%m-%d"), one_week_from_now.strftime("%Y-%m-%d"))

        if not events:
            mostrar_advertencia("No hay eventos próximos en la próxima semana.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)
        input("Presione Enter para volver...")

    def _compartir_evento_whatsapp(self):
        clear()
        show_logo()
        console.print("""
[bold green]📲 Compartir Evento por WhatsApp[/bold green]
""")
        events = self.eventos_repo.get_all_events()
        if not events:
            mostrar_advertencia("No hay eventos registrados para compartir.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)

        event_id_str = input_prompt("Ingrese el ID del evento a compartir")
        if not event_id_str.isdigit():
            mostrar_error("ID de evento inválido.")
            input("Presione Enter...")
            return
        event_id = int(event_id_str)

        event = self.eventos_repo.get_event_by_id(event_id)
        if not event:
            mostrar_error("Evento no encontrado.")
            input("Presione Enter...")
            return

        message = self._format_event_details_for_whatsapp(event)

        mostrar_info("Información del evento para compartir por WhatsApp:")
        console.print(f"[green]{message}[/green]")
        mostrar_info("\nPor favor, copie el texto anterior y péguelo en su chat de WhatsApp.")
        input("Presione Enter para volver...")
    
    def _format_event_details_for_whatsapp(self, event):
        details = [f"📅 *Evento ID {event['id']}*"]
        details.append(f"  Tipo General: {event['tipo_evento_general'].capitalize()}")
        details.append(f"  Fecha: {event['fecha']}")
        details.append(f"  Lugar: {event['lugar']}")
        details.append(f"  Personas: {event['numero_personas']}")

        if event['tipo_evento_general'] == "grupo":
            details.append(f"  Tipo Grupo: {event['tipo_grupo'].capitalize()}")
            details.append(f"  Galletas: {'Sí' if event['lleva_galletas'] else 'No'}")
            details.append(f"  Café: {'Sí' if event['lleva_cafe'] else 'No'}")
            details.append(f"  Platillo: {'Sí' if event['lleva_platillo'] else 'No'}")
            if event['lleva_platillo'] and event['platillo_nombre_grupo']:
                details.append(f"    Platillo: {event['platillo_nombre_grupo']}")
            if event['complementos_ids']:
                complementos_nombres = []
                for comp_id_str in event['complementos_ids'].split(','):
                    comp_id = int(comp_id_str.strip())
                    comp_item = self.eventos_repo.get_event_menu_item_by_id(comp_id)
                    if comp_item:
                        complementos_nombres.append(comp_item["nombre"])
                if complementos_nombres:
                    details.append(f"    Complementos: {', '.join(complementos_nombres)}")
        elif event['tipo_evento_general'] == "general":
            details.append(f"  Tipo Específico: {event['tipo_evento_especifico']}")
            if event['entrada_nombre_general']:
                details.append(f"    Entrada: {event['entrada_nombre_general']}")
            if event['platillo_nombre_general']:
                details.append(f"    Platillo: {event['platillo_nombre_general']}")
            if event['postre_nombre_general']:
                details.append(f"    Postre: {event['postre_nombre_general']}")
            details.append(f"  Pastel: {'Sí' if event['lleva_pastel'] else 'No'}")
        
        return "\n".join(details)

    def _display_events_table(self, events):
        table = Table(box=box.SIMPLE, title="Eventos Registrados")
        table.add_column("ID", style="cyan")
        table.add_column("Fecha", style="magenta")
        table.add_column("Tipo General")
        table.add_column("Lugar")
        table.add_column("Personas", justify="right")
        table.add_column("Detalles Específicos")

        for event in events:
            details_str = ""
            if event['tipo_evento_general'] == "grupo":
                details_str = f"Grupo: {event['tipo_grupo']}"
                if event['lleva_platillo']:
                    details_str += f", Platillo: {event['platillo_nombre_grupo'] or 'N/A'}"
                    if event['complementos_ids']:
                        complementos_nombres = []
                        for comp_id_str in event['complementos_ids'].split(','):
                            comp_id = int(comp_id_str.strip())
                            comp_item = self.eventos_repo.get_event_menu_item_by_id(comp_id)
                            if comp_item:
                                complementos_nombres.append(comp_item["nombre"])
                        if complementos_nombres:
                            details_str += f", Comps: {', '.join(complementos_nombres)}"
                else:
                    details_str += f", Café: {'Sí' if event['lleva_cafe'] else 'No'}, Galletas: {'Sí' if event['lleva_galletas'] else 'No'}"
            elif event['tipo_evento_general'] == "general":
                details_str = f"Tipo: {event['tipo_evento_especifico']}"
                if event['entrada_nombre_general']:
                    details_str += f", Entrada: {event['entrada_nombre_general']}"
                if event['platillo_nombre_general']:
                    details_str += f", Platillo: {event['platillo_nombre_general']}"
                if event['postre_nombre_general']:
                    details_str += f", Postre: {event['postre_nombre_general']}"
                details_str += f", Pastel: {'Sí' if event['lleva_pastel'] else 'No'}"
            
            table.add_row(
                str(event["id"]),
                event["fecha"],
                event["tipo_evento_general"].capitalize(),
                event["lugar"],
                str(event["numero_personas"]),
                details_str
            )
        console.print(table)

    def _calcular_insumos_evento(self):
        clear()
        show_logo()
        console.print("""
[bold green]🧮 Calcular Insumos de Evento[/bold green]
""")
        events = self.eventos_repo.get_all_events()
        if not events:
            mostrar_advertencia("No hay eventos registrados.")
            input("Presione Enter...")
            return
        
        self._display_events_table(events)
        event_id_str = input_prompt("Ingrese el ID del evento para calcular insumos")
        if not event_id_str.isdigit():
            mostrar_error("ID inválido.")
            input("Presione Enter...")
            return
        
        event = self.eventos_repo.get_event_by_id(int(event_id_str))
        if not event:
            mostrar_error("Evento no encontrado.")
            input("Presione Enter...")
            return

        numero_personas = event["numero_personas"]
        items_a_procesar = []

        # Recolectar IDs de items de menú según el tipo de evento
        if event["tipo_evento_general"] == "grupo":
            if event["platillo_id"]: items_a_procesar.append(event["platillo_id"])
            if event["complementos_ids"]:
                for cid in event["complementos_ids"].split(','):
                    if cid.strip().isdigit(): items_a_procesar.append(int(cid))
        else: # general
            if event["entrada_id"]: items_a_procesar.append(event["entrada_id"])
            if event["platillo_id_general"]: items_a_procesar.append(event["platillo_id_general"])
            if event["postre_id"]: items_a_procesar.append(event["postre_id"])

        if not items_a_procesar:
            mostrar_advertencia("Este evento no tiene platos asociados en el menú.")
            input("Presione Enter...")
            return

        insumos_totales = {} # {presentacion_id: {'nombre': str, 'cantidad': float, 'unidad': str}}

        console.print(f"\n[bold cyan]Procesando {len(items_a_procesar)} platos para {numero_personas} personas...[/bold cyan]")

        for item_id in items_a_procesar:
            item = self.eventos_repo.get_event_menu_item_by_id(item_id)
            if not item or not item["receta_id"]:
                mostrar_advertencia(f"El plato '{item['nombre'] if item else item_id}' no tiene una receta vinculada. Saltando...")
                continue
            
            receta = self.recetas_repo.obtener_receta_por_id(item["receta_id"])
            ingredientes = self.recetas_repo.obtener_ingredientes_receta(item["receta_id"])
            
            porciones_base = receta["porciones"] or 1
            factor_escala = numero_personas / porciones_base

            console.print(f" • [yellow]{item['nombre']}[/yellow] (Receta: {receta['nombre']}, Escala: x{factor_escala:.2f})")

            for ing in ingredientes:
                pres_id = ing["presentacion_id"]
                nombre = f"{ing['producto_nombre_parent']} ({ing['presentacion_nombre']})"
                
                # --- APLICACIÓN DE MERMA (RENDIMIENTO) ---
                # PN = Peso Neto (en receta), PB = Peso Bruto (a comprar)
                # PB = PN / Rendimiento
                rendimiento = ing["rendimiento"] if ing["rendimiento"] and ing["rendimiento"] > 0 else 1.0
                
                # Conversión: Cantidad Receta / Cantidad Equivalente (Factor de conversión de la presentación)
                # Si la receta pide 400g y la caja trae 5000g, el factor es 5000. 400/5000 = 0.08 cajas.
                factor_conv = ing["cantidad_equivalente"] if ing["cantidad_equivalente"] and ing["cantidad_equivalente"] > 0 else 1.0
                
                # Calculamos cantidad neta escalada y luego aplicamos rendimiento para obtener cantidad bruta
                cantidad_neta_escalada = (ing["cantidad"] * factor_escala)
                cantidad_bruta_escalada = (cantidad_neta_escalada / rendimiento) / factor_conv
                
                # Usamos la unidad de la presentación (unidad de compra) para el pedido
                unidad = ing["presentacion_unidad"]

                if pres_id in insumos_totales:
                    insumos_totales[pres_id]["cantidad"] += cantidad_bruta_escalada
                else:
                    insumos_totales[pres_id] = {
                        "nombre": nombre,
                        "cantidad": cantidad_bruta_escalada,
                        "unidad": unidad
                    }

        if not insumos_totales:
            mostrar_error("\nNo se pudieron calcular insumos (no hay recetas vinculadas o no tienen ingredientes).")
            input("Presione Enter...")
            return

        # Mostrar resultados
        table_res = Table(box=box.DOUBLE, title=f"Insumos Totales para {event['lugar']} ({numero_personas} personas)")
        table_res.add_column("Ingrediente / Presentación", style="white")
        table_res.add_column("Cantidad Total", justify="right", style="bold green")
        table_res.add_column("Unidad", style="cyan")

        for pid, data in sorted(insumos_totales.items(), key=lambda x: x[1]['nombre']):
            table_res.add_row(
                data["nombre"],
                f"{data['cantidad']:.2f}",
                data["unidad"]
            )
        
        console.print("\n", table_res)
        
        opcion = input_prompt("\n1. Exportar a PDF\n2. Verificar Inventario y Generar Pedido\n0. Volver\nSeleccione una opción")
        
        if opcion == "1":
            self._generar_pdf_insumos(event, insumos_totales)
        elif opcion == "2":
            self._verificar_inventario_y_pedir(event, insumos_totales)
        else:
            return

    def _verificar_inventario_y_pedir(self, event, insumos):
        """Compara los insumos necesarios con el stock actual y genera una lista de pedidos."""
        clear()
        show_logo()
        console.print(f"\n[bold cyan]🔍 Verificación de Inventario para: {event['lugar']}[/bold cyan]\n")
        
        faltantes = [] # List of {pres_id, nombre, unidad, necesario, stock, faltante}
        
        table = Table(title="Comparativa Insumos vs Stock", box=box.ROUNDED)
        table.add_column("Ingrediente", style="white")
        table.add_column("Necesario", justify="right", style="yellow")
        table.add_column("Stock Actual", justify="right", style="cyan")
        table.add_column("Faltante", justify="right", style="bold red")
        table.add_column("Unidad", style="magenta")

        for pid, data in sorted(insumos.items(), key=lambda x: x[1]['nombre']):
            pres = self.presentaciones_repo.obtener_por_id(pid)
            if not pres: continue
            
            stock_actual = pres["stock_actual"] or 0.0
            necesario = data["cantidad"]
            faltante = max(0, necesario - stock_actual)
            
            color_faltante = "green" if faltante == 0 else "red"
            table.add_row(
                data["nombre"],
                f"{necesario:.2f}",
                f"{stock_actual:.2f}",
                f"[{color_faltante}]{faltante:.2f}[/{color_faltante}]",
                data["unidad"]
            )
            
            if faltante > 0:
                faltantes.append({
                    "presentacion_id": pid,
                    "nombre": data["nombre"],
                    "unidad": data["unidad"],
                    "faltante": faltante
                })
        
        console.print(table)
        
        if not faltantes:
            mostrar_exito("\n✅ Tienes stock suficiente para todos los ingredientes de este evento.")
            input("Presione Enter...")
            return

        if input_prompt(f"\n¿Desea generar una Lista de Pedidos por los {len(faltantes)} ítems faltantes? (s/n)").lower() == 's':
            # Intentar importar ListasPedidosRepository si no está
            from core.repositories.listas_pedidos_repo import ListasPedidosRepository
            from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
            lp_repo = ListasPedidosRepository()
            pp_repo = PresentacionProveedorRepository()
            
            codigo_lista = f"EVT-{event['id']}-{datetime.now().strftime('%H%M%S')}"
            lista_id = lp_repo.crear_lista(
                codigo_lista,
                datetime.now().isoformat(),
                self.current_user['username'],
                "GENERADA"
            )
            
            if lista_id:
                for f in faltantes:
                    # Intentar obtener el primer proveedor activo para esta presentación
                    proveedores = pp_repo.obtener_proveedores(f["presentacion_id"])
                    proveedor_id = proveedores[0]["id"] if proveedores else None
                    
                    lp_repo.agregar_item_lista(
                        lista_id,
                        f["presentacion_id"],
                        f["faltante"],
                        proveedor_id=proveedor_id
                    )
                
                mostrar_exito(f"\nLista de pedidos '{codigo_lista}' generada exitosamente.")
                mostrar_info("Puede gestionarla en el módulo de Compras -> Gestionar Listas.")
            else:
                mostrar_error("Error al crear la lista de pedidos.")
        
        input("\nPresione Enter para continuar...")

    def _generar_pdf_insumos(self, event, insumos):
        """Genera un reporte PDF con logo y datos de la empresa."""
        try:
            # Obtener configuraciones
            empresa = self.config_manager.get_empresa()
            logo_path = self.config_manager.get_logo_path()
            export_path = self.config_manager.get_ruta_exportaciones() or "/sdcard/"
            
            # Nombre del archivo
            fecha_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"insumos_evento_{event['id']}_{fecha_str}.pdf"
            full_path = os.path.join(export_path, filename)

            doc = SimpleDocTemplate(full_path, pagesize=LETTER, 
                                     rightMargin=50, leftMargin=50, 
                                     topMargin=50, bottomMargin=50)
            elements = []
            styles = getSampleStyleSheet()

            # --- ENCABEZADO: LOGO Y DATOS EMPRESA ---
            # Datos Empresa
            empresa_info = [
                Paragraph(f"<b>{empresa.get('nombre', 'RESmil - Gestión Cocina')}</b>", styles["Title"]),
                Paragraph(f"Dirección: {empresa.get('direccion', 'N/A')}", styles["Normal"]),
                Paragraph(f"Teléfono: {empresa.get('telefono', 'N/A')}", styles["Normal"]),
                Paragraph(f"Email: {empresa.get('email', 'N/A')}", styles["Normal"]),
                Paragraph(f"RFC: {empresa.get('rfc', 'N/A')}", styles["Normal"])
            ]
            
            # Logo (si existe)
            logo_img = None
            if logo_path and os.path.exists(logo_path):
                try:
                    logo_img = Image(logo_path, width=1.2*inch, height=1.2*inch)
                except:
                    logo_img = Paragraph("LOGO", styles["Normal"])
            else:
                logo_img = Paragraph("[Sin Logo]", styles["Normal"])

            # Usar tabla para alinear logo e info
            header_table = RLTable([[logo_img, empresa_info]], colWidths=[1.5*inch, 4.5*inch])
            header_table.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN', (0,0), (0,0), 'LEFT'),
                ('ALIGN', (1,0), (1,0), 'LEFT'),
            ]))
            elements.append(header_table)
            elements.append(Spacer(1, 20))

            # --- DATOS DEL EVENTO ---
            elements.append(Paragraph(f"<u>REPORTE DE INSUMOS PARA EVENTO</u>", styles["Heading2"]))
            elements.append(Spacer(1, 10))
            
            evento_data = [
                [Paragraph(f"<b>Evento ID:</b> {event['id']}", styles["Normal"]), Paragraph(f"<b>Fecha:</b> {event['fecha']}", styles["Normal"])],
                [Paragraph(f"<b>Lugar:</b> {event['lugar']}", styles["Normal"]), Paragraph(f"<b>Personas:</b> {event['numero_personas']}", styles["Normal"])]
            ]
            ev_table = RLTable(evento_data, colWidths=[3*inch, 3*inch])
            ev_table.setStyle(TableStyle([
                ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
                ('FONTSIZE', (0,0), (-1,-1), 10),
            ]))
            elements.append(ev_table)
            elements.append(Spacer(1, 20))

            # --- TABLA DE INSUMOS ---
            table_data = [["Ingrediente / Presentación", "Cantidad", "Unidad"]]
            for pid, data in sorted(insumos.items(), key=lambda x: x[1]['nombre']):
                table_data.append([data["nombre"], f"{data['cantidad']:.2f}", data["unidad"]])

            table = RLTable(table_data, colWidths=[3.5*inch, 1.25*inch, 1.25*inch], repeatRows=1)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(table)

            # Pie de página
            elements.append(Spacer(1, 30))
            
            # Obtener datos del usuario actual para el pie de página
            import auth
            display_name = self.current_user['username']
            user_info = auth.get_user_by_username(self.current_user['username'])
            if user_info and user_info.get("nombre_personal"):
                cargo_prefix = f"{user_info.get('cargo')} " if user_info.get('cargo') else ""
                display_name = f"{cargo_prefix}{user_info.get('nombre_personal')}"
            
            elements.append(Paragraph(f"<i>Reporte generado por: {display_name}</i>", styles["Italic"]))
            elements.append(Paragraph(f"<i>Fecha y hora: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</i>", styles["Italic"]))

            doc.build(elements)
            mostrar_exito(f"\nPDF generado exitosamente en:\n{full_path}")
            
        except Exception as e:
            mostrar_error(f"Error al generar el PDF: {e}")
        
        input("\nPresione Enter para continuar...")
        return

