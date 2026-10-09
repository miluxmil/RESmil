# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.


import os
import re
from datetime import datetime

file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'modules', 'compras.py')
with open(file_path, 'r') as f:
    content = f.read()

# Define the pattern to find the _registrar_compra_por_codigo_lista method block
registrar_compra_pattern = r"(def _registrar_compra_por_codigo_lista\(self\):.*?)(def _ver_gestionar_compras\(self\):|\Z)"

match = re.search(registrar_compra_pattern, content, re.DOTALL)

if match:
    registrar_compra_block = match.group(1)
    
    # --- Start modifications within the block ---
    # The new logic to insert after 'items_compra = []' and 'total_compra = 0.0'
    # And replace the loop for processing items and the final confirmation.

    new_item_processing_logic = """
        productos_recibidos = []
        total_recibido = 0.0
        
        # This map might be needed if multiple providers are implied, but for simplicity
        # we're still assigning to a single provider for the purchase record.
        # proveedores_data = self.proveedores_repo.obtener_todos() 
        # proveedor_categoria_map = {p['nombre']: p['categoria'] for p in proveedores_data}
        
        for item_lista in lista["items"]:
            presentacion_details = self.presentaciones_repo.obtener_por_id(item_lista["presentacion_id"])
            producto_nombre = presentacion_details['producto_nombre'] if presentacion_details else "Producto Desconocido"

            console.print(f"
[bold]Procesando Item: [magenta]{producto_nombre} ({item_lista['presentacion_nombre']})[/magenta][/bold]")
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

        confirm = input_prompt(f"
[bold green]¿Confirmar recepción de productos por un total de [yellow]{self.config.get_moneda()} {total_recibido:.2f}[/yellow]?[/bold green] (s/n)").lower()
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
"""
    # Use re.sub to replace the existing item processing loop and final confirmation
    # The pattern will be from 'for item_lista in lista["items"]:' to the end of the method,
    # or just before 'def _ver_gestionar_compras'
    
    # Old pattern to replace: from 'for item_lista in lista["items"]:' to the end of the method block's content
    # This is complex to get right with regex, so let's try a simpler split.

    # Find the line 'for item_lista in lista["items"]:'
    start_replace_marker = '        for item_lista in lista["items"]:'
    
    # Find the line '        input("Presione Enter...")' which is the last line of the current method
    end_replace_marker = '        input("Presione Enter...")' # This needs to be the LAST input before next method.
                                                            # This might be tricky if there are other inputs.
    
    # A more robust way is to replace the whole content of the method except its definition and the initial checks
    # up to the point of 'items_compra = []' and 'total_compra = 0.0'
    
    # Let's rebuild the method content
    lines = registrar_compra_block.splitlines()
    
    # Find the index after 'total_compra = 0.0'
    insert_point_index = -1
    for i, line in enumerate(lines):
        if 'total_compra = 0.0' in line:
            insert_point_index = i + 1
            break
            
    if insert_point_index != -1:
        # Keep lines up to insert_point_index
        modified_lines = lines[:insert_point_index]
        # Add the new logic, ensuring correct indentation
        for new_line in new_item_processing_logic.splitlines():
            modified_lines.append("    " + new_line) # Add indentation
        
        modified_block_content = "\n".join(modified_lines)
        
        # Reconstruct the full content with the modified block
        cleaned_content = content[:match.start(1)] + modified_block_content + "\n" + content[match.end(1):]
        
        with open(file_path, 'w') as f:
            f.write(cleaned_content)
        print("_registrar_compra_por_codigo_lista method modified successfully.")
    else:
        print("Could not find insertion point within _registrar_compra_por_codigo_lista method.")
else:
    print("_registrar_compra_por_codigo_lista method not found.")
