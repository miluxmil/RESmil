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
from core.repositories.personal_repo import PersonalRepository
from core.config_manager import ConfigManager # Add this import
from core.privileges import admin_required, role_required # Import decorators

console = Console()

class HorariosModule:
    def __init__(self, current_user):
        self.personal_repo = PersonalRepository()
        self.config_manager = ConfigManager() # Add this line
        self.current_user = current_user # Store current user

    def menu(self):
        while True:
            clear()
            show_logo()
            console.print("""
[bold cyan]📅 Gestión de Horarios y Descansos[/bold cyan]
""")

            opcion_menu([1], "Asignar Horario/Descanso a Trabajador")
            opcion_menu([2], "Ver Horarios de Trabajador")

            opcion_menu([3], "Compartir Horarios (WhatsApp)")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            try:
                if opcion == "1":
                    self._asignar_horario_descanso()
                elif opcion == "2":
                    self._ver_horarios_trabajador()
                elif opcion == "3":
                    self._compartir_horarios_whatsapp()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Go back to main horarios menu

    @role_required(['admin', 'operativo'])
    def _asignar_horario_descanso(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]✏️ Asignar Horario/Descanso a Trabajador[/bold cyan]
""")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados.")
            input("Presione Enter...")
            return
        
        table_trab = Table(box=box.SIMPLE, title="Trabajadores Disponibles")
        table_trab.add_column("ID", style="cyan")
        table_trab.add_column("Nombre")
        table_trab.add_column("Cargo")
        for t in trabajadores:
            table_trab.add_row(str(t["id"]), t["nombre"], t["cargo"])
        console.print(table_trab)

        trabajador_id_str = input_prompt("""
Ingrese el ID del trabajador para asignar horario""")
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
        
        # --- Seleccionar Periodo ---
        # Move this section AFTER defining the weekly pattern
        
        # --- Seleccionar Días de Descanso ---
        dias_semana_map = {
            1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves",
            5: "Viernes", 6: "Sábado", 7: "Domingo"
        }
        console.print("""
Días de la semana:""")
        for num, dia in dias_semana_map.items():
            console.print(f"[{num}] {dia}")
        
        dias_descanso_str = input_prompt("Ingrese los números de los días no laborables separados por coma (e.g., '6,7' para Sábado y Domingo)", default="")

        dias_semana_map = {
            1: "Lunes", 2: "Martes", 3: "Miércoles", 4: "Jueves",
            5: "Viernes", 6: "Sábado", 7: "Domingo"
        }
        # Moved map definition here for earlier availability
        tipo_no_laborable_map = {
            1: ("descanso", "Día de descanso semanal"),
            2: ("vacaciones", "Vacaciones"),
            3: ("incapacidad", "Incapacidad"),
            4: ("permiso", "Permiso")
        }

        dias_descanso_nums = []
        if dias_descanso_str:
            try:
                dias_descanso_nums = [int(d.strip()) for d in dias_descanso_str.split(',') if d.strip().isdigit()]
                dias_descanso_nums = [num for num in dias_descanso_nums if 1 <= num <= 7] # Filter valid numbers
            except ValueError:
                pass # Ignore invalid input, leave dias_descanso_nums empty or partially filled

        dias_descanso_nombres_lista = [dias_semana_map[num] for num in dias_descanso_nums if num in dias_semana_map]
        dias_no_laborables_dict = {}  # {dia_num: (tipo, descripcion)}
        
        if dias_descanso_nums:
            mostrar_info(f"Ha seleccionado los siguientes días no laborables: {', '.join(dias_descanso_nombres_lista)}")
            for dia_num in dias_descanso_nums:
                console.print(f"\nTipo para {dias_semana_map[dia_num]}:")
                console.print("""
                [1] Descanso semanal
                [2] Vacaciones
                [3] Incapacidad
                [4] Permiso
                """)
            
                tipo_str = input_prompt("Seleccione el tipo (1-4)", default="1")
            
                if not tipo_str.isdigit() or int(tipo_str) not in tipo_no_laborable_map:
                    mostrar_advertencia("Tipo inválido. Se usará 'Descanso semanal'.")
                    dias_no_laborables_dict[dia_num] = tipo_no_laborable_map[1]
                else:
                    dias_no_laborables_dict[dia_num] = tipo_no_laborable_map[int(tipo_str)]
        else:
            mostrar_advertencia("No se seleccionaron días no laborables. Todos los días serán laborables por defecto.")

        # --- Asignar Horarios Laborables ---
        horarios_laborales = {} # {day_of_week_num: (hora_inicio, hora_fin)}
        dias_laborales_nums = [num for num in range(1, 8) if num not in dias_descanso_nums]
        dias_laborales_nombres = [dias_semana_map[num] for num in dias_laborales_nums]

        if not dias_laborales_nombres:
            mostrar_info("Todos los días fueron marcados como descanso. No se asignarán horarios laborables.")
            input("Presione Enter...")
        else:
            apply_all_same_schedule = input_prompt("¿Aplicar el mismo horario a todos los días laborables? (s/n)", default="s").lower() == "s"

            if apply_all_same_schedule:
                hora_inicio_all = input_prompt("Hora de entrada (HH:MM)", default="09:00")
                hora_fin_all = input_prompt("Hora de salida (HH:MM)", default="17:00")
                for dia_num in dias_laborales_nums:
                    horarios_laborales[dia_num] = (hora_inicio_all, hora_fin_all)
            else:
                for dia_num in dias_laborales_nums:
                    dia_nombre = dias_semana_map[dia_num]
                    console.print(f"""
--- Horario para {dia_nombre} ---""")
                    hora_inicio = input_prompt("Hora de entrada (HH:MM)", default="09:00")
                    hora_fin = input_prompt("Hora de salida (HH:MM)", default="17:00")
                    horarios_laborales[dia_num] = (hora_inicio, hora_fin)
            
        # --- Determinar Periodo de Asignación (FIJO 38 DÍAS) ---
        today = datetime.now()
        fecha_inicio = today + timedelta(days=1)
        fecha_fin = today + timedelta(days=38)

        mostrar_info(f"Registrando horarios para los próximos 38 días ({fecha_inicio.strftime('%d/%m')} al {fecha_fin.strftime('%d/%m')})...")
        
        # --- NEW: Delete existing schedules in the range ---
        try:
            self.personal_repo.eliminar_horarios_por_rango(trabajador_id, fecha_inicio.strftime("%Y-%m-%d"), fecha_fin.strftime("%Y-%m-%d"))
            mostrar_info(f"Se eliminaron horarios previos para {trabajador['nombre']} en el rango {fecha_inicio.strftime('%Y-%m-%d')} a {fecha_fin.strftime('%Y-%m-%d')}.")
        except Exception as e:
            mostrar_advertencia(f"Error al eliminar horarios previos: {e}. Se intentará agregar nuevos.")

        current_date = fecha_inicio
        horarios_agregados = 0
        while current_date <= fecha_fin:
            # isoweekday() returns 1 for Monday, 7 for Sunday. Matches our map.
            day_of_week_num = current_date.isoweekday() 

            if day_of_week_num in dias_no_laborables_dict: # Use the new dictionary
                tipo_actividad, descripcion = dias_no_laborables_dict[day_of_week_num]
                try:
                    self.personal_repo.agregar_horario(
                        trabajador_id,
                        current_date.strftime("%Y-%m-%d"),
                        "", "",
                        tipo_actividad,
                        descripcion
                    )
                    horarios_agregados += 1
                except Exception as e:
                    # Updated warning message for clarity
                    mostrar_advertencia(f"No se pudo agregar horario de '{tipo_actividad}' para {dias_semana_map[day_of_week_num]} ({current_date.strftime('%Y-%m-%d')}): {e}")
            elif day_of_week_num in horarios_laborales:
                hora_inicio, hora_fin = horarios_laborales[day_of_week_num]
                try:
                    self.personal_repo.agregar_horario(
                        trabajador_id,
                        current_date.strftime("%Y-%m-%d"),
                        hora_inicio, hora_fin, "trabajo", "Horario laboral"
                    )
                    horarios_agregados += 1
                except Exception as e:
                    mostrar_advertencia(f"No se pudo agregar horario de trabajo para {current_date.strftime('%Y-%m-%d')}: {e}")
            
            current_date += timedelta(days=1)
        
        mostrar_exito(f"Se registraron {horarios_agregados} entradas de horario para {trabajador['nombre']}.")
        input("Presione Enter...")


    def _ver_horarios_trabajador(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]📋 Ver Horarios de Trabajador[/bold cyan]
""")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados.")
            input("Presione Enter...")
            return
        
        table_trab = Table(box=box.SIMPLE, title="Trabajadores Disponibles")
        table_trab.add_column("ID", style="cyan")
        table_trab.add_column("Nombre")
        table_trab.add_column("Cargo")
        for t in trabajadores:
            table_trab.add_row(str(t["id"]), t["nombre"], t["cargo"])
        console.print(table_trab)

        trabajador_id_str = input_prompt("""
Ingrese el ID del trabajador para ver su horario""")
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
        
        # --- RANGO DE VISUALIZACIÓN SINCRONIZADO CON WEB (30 DÍAS) ---
        today = datetime.now()
        fecha_inicio_rango = (today - timedelta(days=1)).strftime("%Y-%m-%d")
        fecha_fin_rango = (today + timedelta(days=30)).strftime("%Y-%m-%d")

        horarios = self.personal_repo.obtener_horarios_trabajador(trabajador_id, fecha_inicio_rango, fecha_fin_rango)

        if not horarios:
            mostrar_advertencia(f"No hay horarios registrados para {trabajador['nombre']} en el periodo seleccionado.")
            input("Presione Enter...")
            return
        
        table_horarios = Table(box=box.ROUNDED, title=f"Planificación: {trabajador['nombre']}", border_style="cyan")
        table_horarios.add_column("Fecha", style="white")
        table_horarios.add_column("Día", style="yellow")
        table_horarios.add_column("Actividad", style="bold")
        table_horarios.add_column("Horario", justify="center")
        table_horarios.add_column("Descripción", style="dim")

        dias_semana_nombres = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

        # Mostrar en orden cronológico puro (como vienen de la BD)
        for h in horarios:
            fecha_dt = datetime.strptime(h["fecha"], '%Y-%m-%d')
            dia_nombre = dias_semana_nombres[fecha_dt.weekday()]
            
            tipo = h["tipo_actividad"].upper()
            estilo_tipo = "green" if tipo == "TRABAJO" else "yellow"
            
            horario_str = f"{h['hora_inicio']} - {h['hora_fin']}" if h['hora_inicio'] else "-"
            
            table_horarios.add_row(
                h["fecha"],
                dia_nombre,
                f"[{estilo_tipo}]{tipo}[/]",
                horario_str,
                h["descripcion"] or ""
            )
            
        console.print(table_horarios)
        input("\nPresione Enter para volver...")


    def _compartir_horarios_whatsapp(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]🖨️ Compartir Horarios (WhatsApp)[/bold cyan]
""")

        trabajadores = self.personal_repo.obtener_todos_trabajadores()
        if not trabajadores:
            mostrar_advertencia("No hay trabajadores registrados para compartir horarios.")
            input("Presione Enter...")
            return
        
        # Display workers for selection
        table_trab = Table(box=box.SIMPLE, title="Trabajadores Disponibles")
        table_trab.add_column("ID", style="cyan")
        table_trab.add_column("Nombre")
        table_trab.add_column("Cargo")
        for t in trabajadores:
            table_trab.add_row(str(t["id"]), t["nombre"], t["cargo"])
        console.print(table_trab)

        trabajador_ids_input = input_prompt("Ingrese los IDs de los trabajadores separados por coma (ej. '1,3,5'), o 0 para todos")
        
        trabajadores_a_seleccionar = []
        if trabajador_ids_input.strip() == "0":
            trabajadores_a_seleccionar = trabajadores # All workers
        else:
            input_ids_str = trabajador_ids_input.split(',')
            for tid_str in input_ids_str:
                try:
                    tid = int(tid_str.strip())
                    trabajador = self.personal_repo.obtener_trabajador_por_id(tid)
                    if trabajador:
                        trabajadores_a_seleccionar.append(trabajador)
                    else:
                        mostrar_advertencia(f"Trabajador con ID {tid} no encontrado y será omitido.")
                except ValueError:
                    mostrar_advertencia(f"ID inválido '{tid_str}' y será omitido.")
            
            if not trabajadores_a_seleccionar:
                mostrar_error("No se seleccionaron trabajadores válidos.")
                input("Presione Enter...")
                return

        # --- RANGO DE COMPARTIDO SINCRONIZADO CON WEB (30 DÍAS) ---
        today = datetime.now()
        fecha_inicio = today - timedelta(days=1)
        fecha_fin = today + timedelta(days=30)
        
        fecha_inicio_str = fecha_inicio.strftime("%Y-%m-%d")
        fecha_fin_str = fecha_fin.strftime("%Y-%m-%d")

        # Calculate the Monday of the week containing fecha_inicio (from the determined period)
        first_monday_in_period = fecha_inicio - timedelta(days=fecha_inicio.weekday())
        # Calculate the Sunday of the week containing fecha_fin (from the determined period)
        last_sunday_in_period = fecha_fin + timedelta(days=(6 - fecha_fin.weekday()))

        horarios_a_imprimir = []
        for t in trabajadores_a_seleccionar:
            horarios = self.personal_repo.obtener_horarios_trabajador(t["id"], fecha_inicio_str, fecha_fin_str)
            if horarios:
                horarios_a_imprimir.append({"trabajador": t, "horarios": horarios})
        
        if not horarios_a_imprimir:
            mostrar_advertencia("No hay horarios para compartir en el período seleccionado.")
            input("Presione Enter...")
            return

        # --- Generación de texto para WhatsApp (Monoespaciado optimizado) ---
        
        # --- Generación de texto para WhatsApp (Formato limpio sin monoespaciado) ---
        
        output_text = "📅 *HORARIOS DE TRABAJO*\n"
        output_text += f"{fecha_inicio.strftime('%d/%m/%Y')} - {fecha_fin.strftime('%d/%m/%Y')}\n"
        output_text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        DIAS_SEMANA_CORTO = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
        
        for i, data in enumerate(horarios_a_imprimir):
        
            if i > 0:
                output_text += "\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
            trabajador_info = data["trabajador"]
            horarios_info = data["horarios"]
        
            nombre_formateado = trabajador_info['nombre'].title()
            cargo_formateado = trabajador_info['cargo'].title()
            
            output_text += f"*{nombre_formateado}* | {cargo_formateado}\n"
            output_text += "──────────────────────\n"
        
            # Agrupar horarios por fecha
            horarios_por_fecha = {}
        
            for h in horarios_info:
                fecha_dt = datetime.strptime(h["fecha"], "%Y-%m-%d")
                fecha_key = fecha_dt.strftime("%Y-%m-%d")
        
                if fecha_key not in horarios_por_fecha:
                    horarios_por_fecha[fecha_key] = {
                        "fecha_dt": fecha_dt,
                        "registros": []
                    }
        
                horarios_por_fecha[fecha_key]["registros"].append(h)
        
            no_laborables = {}   # {"descanso": [Lun, Mar], "vacaciones": [Mié]}
            dias_trabajo = []
        
            TIPOS_NO_LABORABLES = ["descanso", "vacaciones", "incapacidad", "permiso", "libre"]
            
            for fecha_key in sorted(horarios_por_fecha.keys()):
                fecha_data = horarios_por_fecha[fecha_key]
                fecha_dt = fecha_data["fecha_dt"]
                dia_corto = DIAS_SEMANA_CORTO[fecha_dt.weekday()]
                fecha_formateada = fecha_dt.strftime("%d/%m/%Y")
            
                registros = fecha_data["registros"]
            
                solo_no_laborable = all(
                    r["tipo_actividad"] in TIPOS_NO_LABORABLES
                    for r in registros
                )
            
                if solo_no_laborable:
                    tipo = registros[0]["tipo_actividad"]
            
                    if tipo not in no_laborables:
                        no_laborables[tipo] = []
            
                    if dia_corto not in no_laborables[tipo]:
                        no_laborables[tipo].append(dia_corto)
            
                else:
                    for r in sorted(registros, key=lambda x: x["hora_inicio"] or ""):
                        if r["tipo_actividad"] == "trabajo":
                            linea = f"{dia_corto} {fecha_formateada}  {r['hora_inicio']} - {r['hora_fin']}"
            
                            if linea not in dias_trabajo:
                                dias_trabajo.append(linea)
        
            for tipo, dias in no_laborables.items():
                tipo_formateado = tipo.capitalize()
                output_text += f"{tipo_formateado}: {', '.join(dias)}\n"
        
            output_text += "──────────────────────\n"
        
            if dias_trabajo:
                for linea in dias_trabajo:
                    output_text += linea + "\n"
            else:
                output_text += "Sin turnos asignados\n"

        output_text += "\n━━━━━━━━━━━━━━━━━━━━━━\n"
        output_text += "RESmil v1.0 © 2026\n"
        output_text += "Juan Martinez Rojas\n"
                
        clear()
        console.print(output_text)
        #print("Generado por: RESmil v.1.0 | ©2026 - Juan Martinez Rojas")
        mostrar_info("\nEl horario se ha generado para compartir por WhatsApp. Puede copiarlo y pegarlo.")
        input("Presione Enter...")
