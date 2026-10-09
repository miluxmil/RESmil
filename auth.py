# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import sqlite3
import bcrypt
import os
from datetime import datetime
from core.db import get_connection
from core.ui import clear, show_logo, mostrar_info, mostrar_error, mostrar_exito
from core.navigation import input_prompt
from core.config_manager import ConfigManager
from rich.panel import Panel
from rich.align import Align
from rich.text import Text
from rich.console import Console
from rich import box
from rich.table import Table
import time

console = Console()

# ==============================
# GESTIÓN DE ÚLTIMO USUARIO
# ==============================

def save_last_username(username):
    config_manager = ConfigManager()
    config_manager.repo.guardar("last_username", username)

def get_last_username():
    config_manager = ConfigManager()
    return config_manager.repo.obtener("last_username")

def create_users_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash BLOB NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('operativo','admin','financiero','owner')),
            active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            nombre_personal TEXT,
            cargo TEXT
        )
    """)

    # Check if new columns exist (for existing databases)
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'nombre_personal' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN nombre_personal TEXT")
    if 'cargo' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN cargo TEXT")

    conn.commit()
    conn.close()


# ==============================
# PASSWORD
# ==============================

def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())


def verify_password(password: str, hashed: bytes) -> bool:
    return bcrypt.checkpw(password.encode(), hashed)


# ==============================
# CREAR USUARIO
# ==============================

def create_user(username, password, role="operativo", nombre_personal=None, cargo=None):
    conn = get_connection()
    cursor = conn.cursor()

    if role == "owner" and _owner_exists():
        mostrar_error("Ya existe un usuario con el rol 'owner'. Solo puede haber un owner.")
        return False

    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash, role, created_at, nombre_personal, cargo)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            username,
            hash_password(password),
            role,
            datetime.now().isoformat(),
            nombre_personal,
            cargo
        ))

        conn.commit()
        return True # Indicate success
    except sqlite3.IntegrityError:
        return False # Indicate user already exists
    finally:
        conn.close()

# ==============================
# CHECK OWNER EXISTENCE
# ==============================
def _owner_exists():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'owner'")
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0

# ==============================
# GESTIÓN DE USUARIOS
# ==============================

def get_users():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, username, role, active, created_at, nombre_personal, cargo
        FROM users
        ORDER BY username
    """)
    users = cursor.fetchall()
    conn.close()
    return [{
        "id": u[0],
        "username": u[1],
        "role": u[2],
        "active": bool(u[3]),
        "created_at": u[4],
        "nombre_personal": u[5],
        "cargo": u[6]
    } for u in users]

def get_user_by_username(username):
    """Obtiene los detalles de un usuario por su nombre de usuario."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, username, role, active, created_at, nombre_personal, cargo
        FROM users
        WHERE username = ?
    """, (username,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "id": row[0],
            "username": row[1],
            "role": row[2],
            "active": bool(row[3]),
            "created_at": row[4],
            "nombre_personal": row[5],
            "cargo": row[6]
        }
    return None

def update_user_role(user_id, new_role):
    conn = get_connection()
    cursor = conn.cursor()

    # Get current role to prevent changing owner's role
    cursor.execute("SELECT role FROM users WHERE id=?", (user_id,))
    current_role = cursor.fetchone()
    if current_role and current_role[0] == 'owner':
        mostrar_error("No se puede cambiar el rol del usuario 'owner'.")
        conn.close()
        return False

    cursor.execute("""
        UPDATE users
        SET role=?
        WHERE id=?
    """, (new_role, user_id))

    conn.commit()
    conn.close()
    return True

def update_user_details(user_id, nombre_personal, cargo):
    """Actualiza el nombre personal y cargo de un usuario."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET nombre_personal=?, cargo=?
        WHERE id=?
    """, (nombre_personal, cargo, user_id))

    conn.commit()
    conn.close()
    return True

def set_user_active_status(user_id, active_status):
    conn = get_connection()
    cursor = conn.cursor()

    # Get current role to prevent deactivating owner
    cursor.execute("SELECT role FROM users WHERE id=?", (user_id,))
    current_role = cursor.fetchone()
    if current_role and current_role[0] == 'owner':
        if not active_status: # Trying to deactivate an owner
            mostrar_error("No se puede desactivar el usuario 'owner'.")
            conn.close()
            return False

    cursor.execute("""
        UPDATE users
        SET active=?
        WHERE id=?
    """, (1 if active_status else 0, user_id))

    conn.commit()
    conn.close()
    return True

def change_user_password(user_id, new_password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET password_hash=?
        WHERE id=?
    """, (hash_password(new_password), user_id))

    conn.commit()
    conn.close()
    return True

def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    # Prevent deleting owner or admin through this function
    cursor.execute("SELECT role FROM users WHERE id=?", (user_id,))
    user_role_row = cursor.fetchone()
    if user_role_row:
        user_role = user_role_row[0]
        if user_role == 'owner':
            mostrar_error("No se puede eliminar el usuario 'owner'.")
            conn.close()
            return False
        if user_role == 'admin': # Existing admin check
            mostrar_error("No se puede eliminar un usuario administrador a través de esta función.")
            conn.close()
            return False

    # Solicitamos contraseña antes de realizar la eliminación real de cualquier otro usuario
    # asumiendo que el que llama a esta función es un administrador logueado
    # Importante: Como esta función es llamada desde el menú, necesitamos que el menú pase el current_user
    # Para no romper firmas de funciones, haremos la validación en el nivel del menú o pasaremos el objeto si es posible.
    
    cursor.execute("""
        DELETE FROM users
        WHERE id=?
    """, (user_id,))

    conn.commit()
    conn.close()
    return True

# ==============================
# CREAR OWNER INICIAL
# ==============================

def ensure_owner_exists():
    if _owner_exists():
        return # Owner already exists, no need to create

    clear()
    show_logo()
    print("No existe usuario 'owner'. Crear usuario owner inicial.")
    username = input_prompt("Usuario owner")
    nombre_personal = input_prompt("Nombre personal (ej: Juan Martinez)")
    cargo = input_prompt("Cargo (ej: Chef/Administrador)")
    password = input_prompt("Contraseña owner", secret=True)
    
    success = create_user(username, password, role="owner", nombre_personal=nombre_personal, cargo=cargo)
    if success:
        print("Usuario 'owner' creado correctamente.")
    else:
        # The create_user function itself prints an error if owner already exists.
        # This 'else' would catch if username already exists.
        print(f"Error al crear usuario 'owner' con el nombre '{username}'. Puede que ya exista este nombre de usuario.")
    input("Presione Enter...")

import os
from rich.live import Live
from rich.table import Table

# ... resto de importaciones ...

def _verificar_integridad_sistema(current_user):
    """Realiza una verificación visual de la integridad del sistema tras el login."""
    clear()
    show_logo()
    
    console.print(f"[bold cyan]🔐 INICIANDO SESIÓN:[/bold cyan] [bold white]{current_user['username'].upper()}[/bold white]\n")
    
    # Definición de las tareas a verificar
    tareas = [
        {"desc": "Validación de Credenciales", "status": "pend"},
        {"desc": "Integridad de Base de Datos", "status": "pend"},
        {"desc": "Verificación de Copias de Seguridad", "status": "pend"},
        {"desc": "Estructura de Archivos del Sistema", "status": "pend"}
    ]

    def generar_tabla():
        table = Table(box=box.ROUNDED, expand=False, show_header=False, border_style="cyan")
        table.add_column("Estado", width=4)
        table.add_column("Tarea", width=40)
        
        for t in tareas:
            icon = "[bold yellow]⏳[/bold yellow]"
            if t["status"] == "ok":
                icon = "[bold green]✔[/bold green]"
            elif t["status"] == "error":
                icon = "[bold red]✘[/bold red]"
            
            style = "dim" if t["status"] == "pend" else "bold white"
            table.add_row(icon, f"[{style}]{t['desc']}[/]")
        return Align.center(table)

    with Live(generar_tabla(), refresh_per_second=4) as live:
        # 1. Credenciales (Ya validadas por el login)
        time.sleep(0.6)
        tareas[0]["status"] = "ok"
        live.update(generar_tabla())

        # 2. Base de Datos
        time.sleep(0.6)
        try:
            conn = get_connection()
            res = conn.execute("PRAGMA integrity_check").fetchone()
            conn.close()
            tareas[1]["status"] = "ok" if res[0] == "ok" else "error"
        except:
            tareas[1]["status"] = "error"
        live.update(generar_tabla())

        # 3. Backups
        time.sleep(0.6)
        # Ajustamos la ruta del backup para que sea relativa a la raíz
        if os.path.exists("backups") and any(f.endswith(".db") for f in os.listdir("backups")):
            tareas[2]["status"] = "ok"
        else:
            tareas[2]["status"] = "pend" # No es un error crítico, pero indicamos que no hay
        live.update(generar_tabla())

        # 4. Estructura de archivos
        time.sleep(0.6)
        carpetas_criticas = ["core", "modules", "data", "security"]
        integridad = all(os.path.isdir(os.path.join(os.getcwd(), d)) for d in carpetas_criticas)
        tareas[3]["status"] = "ok" if integridad else "error"
        live.update(generar_tabla())
        
        time.sleep(0.8)

    # Panel Final de Bienvenida
    role_colors = {
        "admin": "bold red",
        "financiero": "bold blue",
        "operativo": "bold green",
        "owner": "bold magenta"
    }
    role_style = role_colors.get(current_user["role"], "cyan")
    
    status_final = "[bold green]SISTEMA INTEGRAL Y SEGURO[/bold green]" if all(t["status"] == "ok" for t in tareas) else "[bold yellow]SISTEMA OPERATIVO (Con advertencias)[/bold yellow]"

    welcome_panel = Panel(
        Align.center(
            f"{status_final}\n\n"
            f"Bienvenido, [bold white]{current_user['nombre_personal'] or current_user['username']}[/bold white]\n"
            f"Cargo: [cyan]{current_user['cargo'] or 'Personal'}[/cyan] | Rol: [{role_style}]{current_user['role'].upper()}[/]"
        ),
        border_style="green",
        box=box.DOUBLE,
        title="[bold white]Acceso Concedido[/bold white]",
        padding=(1, 2)
    )
    
    clear()
    show_logo()
    console.print(Align.center(welcome_panel))
    time.sleep(2)
    return True

def solicitar_confirmacion_password(current_user):
    """
    Solicita la contraseña del usuario actual para confirmar una acción sensible.
    Retorna True si la contraseña es correcta, False de lo contrario.
    """
    clear()
    show_logo()
    
    warning_text = Text.assemble(
        ("¡ACCIÓN CRÍTICA DETECTADA!\n\n", "bold red"),
        ("Para proceder con la eliminación de datos sensibles, \n", "white"),
        (f"el usuario ", "white"),
        (f"{current_user['username'].upper()}", "bold yellow"),
        (f" debe re-ingresar su contraseña por seguridad.", "white")
    )
    
    panel = Panel(
        Align.center(warning_text),
        title="[bold red]🔐 Verificación de Seguridad[/bold red]",
        border_style="red",
        box=box.DOUBLE,
        padding=(1, 2)
    )
    
    console.print(Align.center(panel))
    console.print()
    
    # --- VALIDACIÓN DE RANGO ---
    if current_user['role'] not in ['admin', 'owner']:
        mostrar_error("ACCESO DENEGADO: Solo un Administrador o el Owner pueden autorizar la eliminación de datos.")
        time.sleep(2)
        return False

    password = input_prompt("Ingrese su contraseña para confirmar", secret=True)
    
    if password == "0":
        return False

    # Verificar contra la base de datos
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password_hash, role FROM users WHERE username = ?", (current_user['username'],))
    row = cursor.fetchone()
    conn.close()
    
    if row and verify_password(password, row[0]):
        # Doble verificación del rol desde la base de datos por seguridad
        if row[1] in ['admin', 'owner']:
            mostrar_exito("Identidad y privilegios verificados correctamente.")
            time.sleep(1)
            return True
        else:
            mostrar_error("Sus privilegios han cambiado. Ya no tiene permiso para esta acción.")
            return False
    else:
        mostrar_error("Contraseña incorrecta. Acción cancelada por seguridad.")
        time.sleep(2)
        return False

# ==============================
# LOGIN
# ==============================

def _authenticate_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, password_hash, role, active, nombre_personal, cargo
        FROM users
        WHERE username=?
    """, (username,))

    user = cursor.fetchone()
    conn.close()

    if user:
        user_id, password_hash_db, role, active, nombre_personal, cargo = user

        if not active:
            mostrar_error("Usuario desactivado.")
            return None

        if verify_password(password, password_hash_db):
            return {
                "id": user_id,
                "username": username,
                "role": role,
                "nombre_personal": nombre_personal,
                "cargo": cargo
            }
    return None

def login():
    current_user = None
    last_username = get_last_username()

    while not current_user:
        clear()
        show_logo()

        title = Text("RESmil", style="bold cyan")
        subtitle = Text("Sistema de Gestión Profesional", style="dim")

        header = Panel(
            Align.center(Text.assemble(title, "\n", subtitle)),
            border_style="cyan",
            box=box.ROUNDED,
            padding=(1, 6)
        )

        console.print(Align.center(header))
        console.print()

        if last_username:
            console.print(f"[dim]Último usuario:[/dim] [bold yellow]{last_username}[/bold yellow]")
            console.print("[dim]Escriba contraseña | 'cu' cambiar usuario | '0' salir[/dim]\n")
            password_input = input_prompt("Contraseña", secret=True)

            if password_input.lower() == "cu":
                last_username = None
                continue
            elif password_input == "0":
                return None

            username = last_username
            password = password_input
        else:
            username = input_prompt("Usuario")
            if username == "0":
                return None
            password = input_prompt("Contraseña", secret=True)

        # Animación moderna
        clear()
        show_logo()
        with console.status("[bold cyan]Verificando credenciales...[/bold cyan]", spinner="dots"):
            time.sleep(1)
            current_user = _authenticate_user(username, password)

        if current_user:
            save_last_username(current_user["username"])
            
            # Ejecutar la verificación animada de integridad
            _verificar_integridad_sistema(current_user)

            return current_user

        else:
            error_panel = Panel(
                "[bold red]Credenciales incorrectas[/bold red]\n[dim]Intente nuevamente[/dim]",
                border_style="red",
                box=box.ROUNDED,
                padding=(1, 6)
            )

            console.print()
            console.print(Align.center(error_panel))
            input("\nPresione Enter para continuar...")

    # Full login (if no last_username or user chose to change)
    while not current_user:
        clear()
        show_logo()
        username_input = input("Usuario (o '0' para salir): ").strip()

        if username_input == "0":
            return None
        
        username = username_input
        print("Contraseña:")
        password = input_prompt(">> ", secret=True)

        current_user = _authenticate_user(username, password)
        if current_user:
            save_last_username(current_user["username"])
            mostrar_info(f"Bienvenido {current_user['username']} ({current_user['role']})")
            return current_user
        else:
            mostrar_error("Credenciales incorrectas.")
            input("Presione Enter para reintentar...")
    return current_user # Should not reach here, but for safety
