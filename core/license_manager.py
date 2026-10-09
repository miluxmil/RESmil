# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import os
import json
import base64
import uuid
from datetime import datetime
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.exceptions import InvalidSignature

DATA_DIR = "data"
LICENSE_FILE = os.path.join(DATA_DIR, "license.dat")
SYSTEM_ID_FILE = os.path.join(DATA_DIR, "system_id.dat")

# Cargar clave pública

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_KEY_PATH = os.path.join(BASE_DIR, "keys", "public_key.pem")

with open(PUBLIC_KEY_PATH, "rb") as f:
    public_key = serialization.load_pem_public_key(f.read())

def generar_system_id():
    os.makedirs(DATA_DIR, exist_ok=True)

    if os.path.exists(SYSTEM_ID_FILE):
        with open(SYSTEM_ID_FILE, "r") as f:
            return f.read().strip()

    nuevo_id = str(uuid.uuid4())

    with open(SYSTEM_ID_FILE, "w") as f:
        f.write(nuevo_id)

    return nuevo_id

def guardar_licencia(license_key):
    with open(LICENSE_FILE, "w") as f:
        json.dump({"license_key": license_key}, f)

def cargar_licencia():
    if not os.path.exists(LICENSE_FILE):
        return None

    with open(LICENSE_FILE, "r") as f:
        data = json.load(f)
        return data.get("license_key")

def validar_licencia():

    licencia = cargar_licencia()
    if not licencia:
        return False, "NO_LICENSE"

    try:
        data_b64, firma_b64 = licencia.split(".")

        data_json = base64.b64decode(data_b64)
        firma = base64.b64decode(firma_b64)

        public_key.verify(
            firma,
            data_json,
            padding.PKCS1v15(),
            hashes.SHA256()
        )

        data = json.loads(data_json)
        system_id_actual = generar_system_id()

        if data["system_id"] != system_id_actual:
            return False, "INVALID_SYSTEM"

        fecha = data["fecha"]

        if fecha == "PERMANENTE":
            return True, "OK"

        fecha_exp = datetime.strptime(fecha, "%Y-%m-%d")
        hoy = datetime.now()

        dias_restantes = (fecha_exp - hoy).days

        if dias_restantes < 0:
            return False, "EXPIRED"

        if dias_restantes <= 7:
            return True, f"WARNING:{dias_restantes}"

        return True, "OK"

    except InvalidSignature:
        return False, "INVALID_SIGNATURE"
    except:
        return False, "CORRUPTED"
