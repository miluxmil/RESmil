# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.table import Table
from rich import box
from rich.console import Console

from core.ui import clear, show_logo, opcion_menu, opcion_salida, mostrar_info, mostrar_error, mostrar_advertencia, mostrar_exito
from core.navigation import input_prompt, BackException, MainMenuException
from core.repositories.carta_repo import CartaRepository
from core.config_manager import ConfigManager
from core.privileges import admin_required, role_required # Import decorators

console = Console()

class CartaModule:
    def __init__(self, current_user):
        self.carta_repo = CartaRepository()
        self.config_manager = ConfigManager()
        self.current_user = current_user # Store current user

    def menu(self):
        while True:
            clear()
            show_logo()
            console.print("""
[bold cyan]🍽️ Gestión de Carta[/bold cyan]
""")

            opcion_menu([1], "Ver Carta")
            opcion_menu([2], "Agregar Elemento a la Carta")
            opcion_menu([3], "Gestionar Categorías")
            opcion_menu([4], "Editar Elemento de la Carta")
            opcion_menu([5], "Eliminar Elemento de la Carta")
            opcion_salida()
            print()

            opcion = input_prompt("Seleccione una opción")

            try:
                if opcion == "1":
                    self._ver_carta()
                elif opcion == "2":
                    self._agregar_elemento()
                elif opcion == "3":
                    self._gestionar_categorias()
                elif opcion == "4":
                    self._editar_elemento()
                elif opcion == "5":
                    self._eliminar_elemento()
                elif opcion == "0":
                    return
                else:
                    mostrar_error("Opción inválida.")
                    input("Presione Enter...")
            except BackException:
                pass # Go back to main carta menu

    def _ver_carta(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]📋 Carta Actual[/bold cyan]
""")

        elementos = self.carta_repo.obtener_todos_elementos_carta()
        if not elementos:
            mostrar_advertencia("No hay elementos en la carta.")
            input("Presione Enter...")
            return
        
        moneda = self.config_manager.get_moneda()
        
        current_category = None
        table = None

        for el in elementos:
            if el["categoria_nombre"] != current_category:
                if table:
                    console.print(table)
                    console.print("""
""") # Add a newline between categories
                current_category = el["categoria_nombre"]
                console.print(f"[bold magenta]Categoría: {current_category}[/bold magenta]")
                table = Table(box=box.SIMPLE)
                table.add_column("ID", style="cyan")
                table.add_column("Nombre")
                table.add_column("Descripción")
                table.add_column("Precio", justify="right")
            
            table.add_row(
                str(el["id"]),
                el["nombre"],
                el["descripcion"],
                f"{moneda} {el['precio']:.2f}"
            )
        if table: # Print the last table
            console.print(table)

        input("""
Presione Enter para volver...""")

    @admin_required
    def _agregar_elemento(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]➕ Agregar Elemento a la Carta[/bold cyan]
""")

        categorias = self.carta_repo.obtener_todas_categorias()
        if not categorias:
            mostrar_advertencia("No hay categorías creadas. Cree una antes de agregar elementos.")
            input("Presione Enter...")
            return
        
        table_cat = Table(box=box.SIMPLE, title="Categorías Disponibles")
        table_cat.add_column("ID", style="cyan")
        table_cat.add_column("Nombre")
        for cat in categorias:
            table_cat.add_row(str(cat["id"]), cat["nombre"])
        console.print(table_cat)
        console.print("""
""")

        nombre = input_prompt("Nombre del elemento (platillo, bebida, etc.)")
        if not nombre:
            mostrar_error("El nombre del elemento no puede estar vacío.")
            input("Presione Enter...")
            return
        
        if self.carta_repo.obtener_elemento_carta_por_nombre(nombre):
            mostrar_error(f"Ya existe un elemento con el nombre '{nombre}'.")
            input("Presione Enter...")
            return

        descripcion = input_prompt("Descripción del elemento (opcional)", default="")

        precio_str = input_prompt("Precio del elemento")
        try:
            precio = float(precio_str)
            if precio <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Precio inválido. Debe ser un número positivo.")
            input("Presione Enter...")
            return
        
        categoria_id_str = input_prompt("Ingrese el ID de la categoría a la que pertenece el elemento")
        if not categoria_id_str.isdigit():
            mostrar_error("ID de categoría inválido.")
            input("Presione Enter...")
            return
        categoria_id = int(categoria_id_str)

        if not self.carta_repo.obtener_categoria_por_id(categoria_id):
            mostrar_error("La categoría seleccionada no existe.")
            input("Presione Enter...")
            return

        if self.carta_repo.agregar_elemento_carta(nombre, descripcion, precio, categoria_id):
            mostrar_exito(f"Elemento '{nombre}' agregado exitosamente a la carta.")
        else:
            mostrar_error("Error al agregar el elemento a la carta.")
        input("Presione Enter...")

    @admin_required
    def _editar_elemento(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]✏️ Editar Elemento de la Carta[/bold cyan]
""")

        elementos = self.carta_repo.obtener_todos_elementos_carta()
        if not elementos:
            mostrar_advertencia("No hay elementos en la carta para editar.")
            input("Presione Enter...")
            return
        
        moneda = self.config_manager.get_moneda()
        table_elem = Table(box=box.SIMPLE, title="Elementos Actuales")
        table_elem.add_column("ID", style="cyan")
        table_elem.add_column("Nombre")
        table_elem.add_column("Categoría")
        table_elem.add_column("Precio", justify="right")
        for el in elementos:
            table_elem.add_row(str(el["id"]), el["nombre"], el["categoria_nombre"], f"{moneda} {el['precio']:.2f}")
        console.print(table_elem)
        console.print("""
""")

        elemento_id_str = input_prompt("Ingrese el ID del elemento a editar")
        if not elemento_id_str.isdigit():
            mostrar_error("ID de elemento inválido.")
            input("Presione Enter...")
            return
        elemento_id = int(elemento_id_str)

        elemento = self.carta_repo.obtener_elemento_carta_por_id(elemento_id)
        if not elemento:
            mostrar_error("Elemento no encontrado.")
            input("Presione Enter...")
            return

        nombre = input_prompt("Nombre del elemento", default=elemento["nombre"])
        if not nombre:
            mostrar_error("El nombre del elemento no puede estar vacío.")
            input("Presione Enter...")
            return
        
        if nombre.lower() != elemento["nombre"].lower():
            if self.carta_repo.obtener_elemento_carta_por_nombre(nombre):
                mostrar_error(f"Ya existe otro elemento con el nombre '{nombre}'.")
                input("Presione Enter...")
                return

        descripcion = input_prompt("Descripción del elemento (opcional)", default=elemento["descripcion"])

        precio_str = input_prompt("Precio del elemento", default=str(elemento["precio"]))
        try:
            precio = float(precio_str)
            if precio <= 0:
                raise ValueError
        except ValueError:
            mostrar_error("Precio inválido. No se modificará.")
            precio = elemento["precio"]
        
        categorias = self.carta_repo.obtener_todas_categorias()
        table_cat = Table(box=box.SIMPLE, title="Categorías Disponibles")
        table_cat.add_column("ID", style="cyan")
        table_cat.add_column("Nombre")
        for cat in categorias:
            table_cat.add_row(str(cat["id"]), cat["nombre"])
        console.print(table_cat)
        
        categoria_id_str = input_prompt(f"Ingrese el ID de la nueva categoría (actual: {elemento['categoria_nombre']})", default=str(elemento["categoria_id"]))
        if not categoria_id_str.isdigit():
            mostrar_error("ID de categoría inválido. No se modificará.")
            categoria_id = elemento["categoria_id"]
        else:
            categoria_id = int(categoria_id_str)
            if not self.carta_repo.obtener_categoria_por_id(categoria_id):
                mostrar_error("La categoría seleccionada no existe. No se modificará.")
                categoria_id = elemento["categoria_id"]

        if self.carta_repo.actualizar_elemento_carta(elemento_id, nombre, descripcion, precio, categoria_id):
            mostrar_exito("Elemento de la carta actualizado exitosamente.")
        else:
            mostrar_error("Error al actualizar el elemento de la carta.")
        input("Presione Enter...")


    @admin_required
    def _eliminar_elemento(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]❌ Eliminar Elemento de la Carta[/bold cyan]
""")

        elementos = self.carta_repo.obtener_todos_elementos_carta()
        if not elementos:
            mostrar_advertencia("No hay elementos en la carta para eliminar.")
            input("Presione Enter...")
            return
        
        moneda = self.config_manager.get_moneda()
        table_elem = Table(box=box.SIMPLE, title="Elementos Actuales")
        table_elem.add_column("ID", style="cyan")
        table_elem.add_column("Nombre")
        table_elem.add_column("Categoría")
        table_elem.add_column("Precio", justify="right")
        for el in elementos:
            table_elem.add_row(str(el["id"]), el["nombre"], el["categoria_nombre"], f"{moneda} {el['precio']:.2f}")
        console.print(table_elem)
        console.print("""
""")

        elemento_id_str = input_prompt("Ingrese el ID del elemento a eliminar")
        if not elemento_id_str.isdigit():
            mostrar_error("ID de elemento inválido.")
            input("Presione Enter...")
            return
        elemento_id = int(elemento_id_str)

        elemento = self.carta_repo.obtener_elemento_carta_por_id(elemento_id)
        if not elemento:
            mostrar_error("Elemento no encontrado.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar el elemento '{elemento['nombre']}'? (s/n)").lower()
        if confirm == "s":
            if self.carta_repo.eliminar_elemento_carta(elemento_id):
                mostrar_exito("Elemento eliminado exitosamente.")
            else:
                mostrar_error("Error al eliminar el elemento.")
        else:
            mostrar_advertencia("Eliminación de elemento cancelada.")
        input("Presione Enter...")

    def _gestionar_categorias(self):
        while True:
            clear()
            show_logo()
            console.print("""
[bold cyan]⚙️ Gestión de Categorías de Carta[/bold cyan]
""")

            categorias = self.carta_repo.obtener_todas_categorias()
            if categorias:
                table_cat = Table(box=box.SIMPLE, title="Categorías Actuales")
                table_cat.add_column("ID", style="cyan")
                table_cat.add_column("Nombre")
                for cat in categorias:
                    table_cat.add_row(str(cat["id"]), cat["nombre"])
                console.print(table_cat)
            else:
                mostrar_advertencia("No hay categorías creadas.")

            console.print("""
1. ➕ Crear Categoría""")
            console.print("2. ✏️ Renombrar Categoría")
            console.print("3. ❌ Eliminar Categoría")
            console.print("""0. 🚪 Volver
""")

            opcion = input_prompt("Seleccione una opción")

            if opcion == "1":
                self._crear_categoria()
            elif opcion == "2":
                self._renombrar_categoria()
            elif opcion == "3":
                self._eliminar_categoria()
            elif opcion == "0":
                return
            else:
                mostrar_error("Opción inválida.")
                input("Presione Enter...")
            
    @admin_required
    def _crear_categoria(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]➕ Crear Nueva Categoría[/bold cyan]
""")

        nombre = input_prompt("Nombre de la nueva categoría")
        if not nombre:
            mostrar_error("El nombre de la categoría no puede estar vacío.")
            input("Presione Enter...")
            return
        
        if self.carta_repo.obtener_categoria_por_nombre(nombre):
            mostrar_error(f"Ya existe una categoría con el nombre '{nombre}'.")
            input("Presione Enter...")
            return

        if self.carta_repo.crear_categoria(nombre):
            mostrar_exito(f"Categoría '{nombre}' creada exitosamente.")
        else:
            mostrar_error("Error al crear la categoría.")
        input("Presione Enter...")

    @admin_required
    def _renombrar_categoria(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]✏️ Renombrar Categoría[/bold cyan]
""")

        categorias = self.carta_repo.obtener_todas_categorias()
        if not categorias:
            mostrar_advertencia("No hay categorías para renombrar.")
            input("Presione Enter...")
            return
        
        table_cat = Table(box=box.SIMPLE, title="Categorías Actuales")
        table_cat.add_column("ID", style="cyan")
        table_cat.add_column("Nombre")
        for cat in categorias:
            table_cat.add_row(str(cat["id"]), cat["nombre"])
        console.print(table_cat)
        console.print("""
""")

        categoria_id_str = input_prompt("Ingrese el ID de la categoría a renombrar")
        if not categoria_id_str.isdigit():
            mostrar_error("ID de categoría inválido.")
            input("Presione Enter...")
            return
        categoria_id = int(categoria_id_str)

        categoria = self.carta_repo.obtener_categoria_por_id(categoria_id)
        if not categoria:
            mostrar_error("Categoría no encontrada.")
            input("Presione Enter...")
            return
        
        nuevo_nombre = input_prompt(f"Nuevo nombre para la categoría '{categoria['nombre']}'", default=categoria["nombre"])
        if not nuevo_nombre:
            mostrar_error("El nombre de la categoría no puede estar vacío.")
            input("Presione Enter...")
            return

        if nuevo_nombre.lower() != categoria["nombre"].lower():
            if self.carta_repo.obtener_categoria_por_nombre(nuevo_nombre):
                mostrar_error(f"Ya existe otra categoría con el nombre '{nuevo_nombre}'.")
                input("Presione Enter...")
                return

        if self.carta_repo.actualizar_categoria(categoria_id, nuevo_nombre):
            mostrar_exito(f"Categoría renombrada a '{nuevo_nombre}' exitosamente.")
        else:
            mostrar_error("Error al renombrar la categoría.")
        input("Presione Enter...")

    @admin_required
    def _eliminar_categoria(self):
        clear()
        show_logo()
        console.print("""
[bold cyan]❌ Eliminar Categoría[/bold cyan]
""")

        categorias = self.carta_repo.obtener_todas_categorias()
        if not categorias:
            mostrar_advertencia("No hay categorías para eliminar.")
            input("Presione Enter...")
            return
        
        table_cat = Table(box=box.SIMPLE, title="Categorías Actuales")
        table_cat.add_column("ID", style="cyan")
        table_cat.add_column("Nombre")
        for cat in categorias:
            table_cat.add_row(str(cat["id"]), cat["nombre"])
        console.print(table_cat)
        console.print("""
""")

        categoria_id_str = input_prompt("Ingrese el ID de la categoría a eliminar")
        if not categoria_id_str.isdigit():
            mostrar_error("ID de categoría inválido.")
            input("Presione Enter...")
            return
        categoria_id = int(categoria_id_str)

        categoria = self.carta_repo.obtener_categoria_por_id(categoria_id)
        if not categoria:
            mostrar_error("Categoría no encontrada.")
            input("Presione Enter...")
            return
        
        confirm = input_prompt(f"¿Está seguro de eliminar la categoría '{categoria['nombre']}'? Todos los elementos asociados también se eliminarán (s/n)").lower()
        if confirm == "s":
            if self.carta_repo.eliminar_categoria(categoria_id):
                mostrar_exito(f"Categoría '{categoria['nombre']}' eliminada exitosamente.")
            else:
                mostrar_error("Error al eliminar la categoría.")
        else:
            mostrar_advertencia("Eliminación de categoría cancelada.")
        input("Presione Enter...")