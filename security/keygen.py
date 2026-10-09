# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import json
import base64
from datetime import datetime
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

with open("private_key.pem", "rb") as f:
    private_key = serialization.load_pem_private_key(
        f.read(),
        password=None
    )

def generar_licencia(system_id, fecha):

    data = {
        "system_id": system_id,
        "fecha": fecha
    }

    data_json = json.dumps(data).encode()

    firma = private_key.sign(
        data_json,
        padding.PKCS1v15(),
        hashes.SHA256()
    )

    licencia = (
        base64.b64encode(data_json).decode()
        + "."
        + base64.b64encode(firma).decode()
    )

    return licencia

def menu():
    print("\n=== KEYGEN RESmil RSA ===\n")

    system_id = input("SYSTEM ID: ").strip()

    print("\n1. Licencia con vencimiento")
    print("2. Licencia PERMANENTE")

    opcion = input("Opción: ").strip()

    if opcion == "1":
        fecha = input("Fecha (YYYY-MM-DD): ").strip()
        datetime.strptime(fecha, "%Y-%m-%d")
    elif opcion == "2":
        fecha = "PERMANENTE"
    else:
        print("Opción inválida")
        return

    licencia = generar_licencia(system_id, fecha)

    print("\nLICENCIA GENERADA:\n")
    print(licencia)

if __name__ == "__main__":
    menu()
