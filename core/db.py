# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

import sqlite3
from pathlib import Path

# ==============================
# RUTAS DEL PROYECTO
# ==============================

# Unificamos la ruta de la base de datos al directorio 'data'
BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data"
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "resmil.db"


# ==============================
# OBTENER CONEXIÓN
# ==============================

def get_connection():
    """Devuelve una conexión activa a la base de datos con soporte para concurrencia."""
    DB_DIR.mkdir(exist_ok=True)
    # Aumentar el timeout a 20s para evitar errores de base de datos bloqueada
    conn = sqlite3.connect(str(DB_PATH), timeout=20)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

# ==============================
# INICIALIZAR BASE DE DATOS
# ==============================

def init_db():
    """Inicializa la base de datos y crea todas las tablas necesarias."""
    conn = get_connection()
    # WAL es persistente; se configura durante la inicialización, no en cada conexión.
    conn.execute("PRAGMA journal_mode = WAL;")
    cursor = conn.cursor()

    # ==============================
    # TABLA PROVEEDORES
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proveedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT NOT NULL,
            direccion TEXT,
            email TEXT,
            fecha_registro TEXT NOT NULL
        );
    """)

    # ==============================
    # TABLA PRODUCTOS
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            descripcion TEXT,
        fecha_registro TEXT NOT NULL
    );
""")

    # ==============================
    # TABLA PRESENTACIONES
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS presentaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER NOT NULL,
            nombre_presentacion TEXT NOT NULL,
            unidad_medida TEXT NOT NULL,
            cantidad_equivalente REAL NOT NULL DEFAULT 1.0,
            stock_actual REAL NOT NULL DEFAULT 0.0,
            stock_minimo REAL NOT NULL DEFAULT 0.0,
            codigo TEXT UNIQUE,
            fecha_registro TEXT,
            FOREIGN KEY (producto_id) REFERENCES productos (id) ON DELETE CASCADE
        );
    """)

    # ==============================
    # TABLA RELACIÓN PRESENTACION_PROVEEDOR
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS presentacion_proveedor (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            presentacion_id INTEGER NOT NULL,
            proveedor_id INTEGER NOT NULL,
            activo INTEGER DEFAULT 1,
            FOREIGN KEY (presentacion_id) REFERENCES presentaciones(id) ON DELETE CASCADE,
            FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE CASCADE,
            UNIQUE(presentacion_id, proveedor_id)
        );
    """)
    # ==============================
    # TABLA HISTORIAL DE PRECIOS
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS historial_precios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            presentacion_id INTEGER NOT NULL,
            proveedor_id INTEGER NOT NULL,
            precio REAL NOT NULL,
            fecha_registro TEXT NOT NULL,
            FOREIGN KEY (presentacion_id) REFERENCES presentaciones(id) ON DELETE CASCADE,
            FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE CASCADE
        );
    """)

    # ==============================
    # TABLA CONFIGURACIONES
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuraciones (
            clave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)

    # ==============================
    # TABLAS GESTIÓN DE COMPRAS
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proveedor_id INTEGER,
            fecha_compra TEXT NOT NULL,
            total_compra REAL NOT NULL,
            estado TEXT NOT NULL,
            FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            compra_id INTEGER NOT NULL,
            presentacion_id INTEGER NOT NULL,
            cantidad REAL NOT NULL,
            precio_unitario REAL NOT NULL,
            FOREIGN KEY (compra_id) REFERENCES compras(id) ON DELETE CASCADE,
            FOREIGN KEY (presentacion_id) REFERENCES presentaciones(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS listas_pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_lista TEXT NOT NULL UNIQUE,
            fecha_creacion TEXT NOT NULL,
            estado TEXT NOT NULL,
            usuario_genero TEXT,
            usuario_proceso TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS listas_pedidos_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lista_id INTEGER NOT NULL,
            presentacion_id INTEGER NOT NULL,
            proveedor_id INTEGER,
            cantidad_sugerida REAL NOT NULL,
            surtido INTEGER DEFAULT 0,
            FOREIGN KEY (lista_id) REFERENCES listas_pedidos(id) ON DELETE CASCADE,
            FOREIGN KEY (presentacion_id) REFERENCES presentaciones(id) ON DELETE CASCADE,
            FOREIGN KEY (proveedor_id) REFERENCES proveedores(id) ON DELETE SET NULL
        )
    """)

    # ==============================
    # TABLAS GESTIÓN DE RECETAS
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recetas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            descripcion TEXT,
            categoria TEXT,
            porciones REAL DEFAULT 1,
            costo_produccion REAL DEFAULT 0.0,
            precio_venta_sugerido REAL DEFAULT 0.0,
            fecha_creacion TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recetas_ingredientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receta_id INTEGER NOT NULL,
            presentacion_id INTEGER NOT NULL,
            cantidad REAL NOT NULL,
            unidad_medida TEXT NOT NULL,
            FOREIGN KEY (receta_id) REFERENCES recetas(id) ON DELETE CASCADE,
            FOREIGN KEY (presentacion_id) REFERENCES presentaciones(id) ON DELETE RESTRICT,
            UNIQUE(receta_id, presentacion_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recetas_pasos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            receta_id INTEGER NOT NULL,
            numero_paso INTEGER NOT NULL,
            descripcion TEXT NOT NULL,
            FOREIGN KEY (receta_id) REFERENCES recetas(id) ON DELETE CASCADE,
            UNIQUE(receta_id, numero_paso)
        )
    """)

    # ==============================
    # TABLAS GESTIÓN DE CARTA
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS elementos_carta (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            descripcion TEXT,
            precio REAL NOT NULL,
            categoria_id INTEGER NOT NULL,
            FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE CASCADE
        )
    """)

    # TABLAS GESTIÓN DE PERSONAL
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trabajadores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            cargo TEXT NOT NULL,
            fecha_ingreso TEXT NOT NULL,
            telefono TEXT,
            email TEXT,
            estatus TEXT NOT NULL DEFAULT 'activo' CHECK(estatus IN ('activo', 'inactivo', 'vacaciones', 'permiso', 'baja'))
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS horarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trabajador_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            hora_inicio TEXT,
            hora_fin TEXT,
            tipo_actividad TEXT NOT NULL CHECK(tipo_actividad IN ('trabajo', 'descanso', 'libre', 'vacaciones', 'incapacidad', 'permiso')),
            descripcion TEXT,
            FOREIGN KEY (trabajador_id) REFERENCES trabajadores(id) ON DELETE CASCADE,
            UNIQUE(trabajador_id, fecha, tipo_actividad, hora_inicio)
        )
    """)

    # ==============================
    # TABLAS GESTIÓN DE EVENTOS
    # ==============================
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items_evento_menu (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('platillo', 'entrada', 'postre', 'complemento', 'cafe', 'galletas')),
            descripcion TEXT,
            UNIQUE(nombre, tipo)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo_evento_general TEXT NOT NULL CHECK(tipo_evento_general IN ('grupo', 'general')),
            fecha TEXT NOT NULL,
            lugar TEXT NOT NULL,
            numero_personas INTEGER NOT NULL,
            fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS eventos_grupos (
            evento_id INTEGER PRIMARY KEY,
            tipo_grupo TEXT NOT NULL CHECK(tipo_grupo IN ('coffee break', 'reunion', 'privado')),
            lleva_galletas INTEGER NOT NULL DEFAULT 0,
            lleva_cafe INTEGER NOT NULL DEFAULT 0,
            lleva_platillo INTEGER NOT NULL DEFAULT 0,
            platillo_id INTEGER,
            complementos_ids TEXT, -- Store as comma-separated IDs if multiple
            FOREIGN KEY (evento_id) REFERENCES eventos(id) ON DELETE CASCADE,
            FOREIGN KEY (platillo_id) REFERENCES items_evento_menu(id) ON DELETE SET NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS eventos_generales (
            evento_id INTEGER PRIMARY KEY,
            tipo_evento_especifico TEXT NOT NULL,
            entrada_id INTEGER,
            platillo_id INTEGER,
            postre_id INTEGER,
            lleva_pastel INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (evento_id) REFERENCES eventos(id) ON DELETE CASCADE,
            FOREIGN KEY (entrada_id) REFERENCES items_evento_menu(id) ON DELETE SET NULL,
            FOREIGN KEY (platillo_id) REFERENCES items_evento_menu(id) ON DELETE SET NULL,
            FOREIGN KEY (postre_id) REFERENCES items_evento_menu(id) ON DELETE SET NULL
        )
    """)

    conn.commit()
    conn.close()

    # Apply versioned schema changes after the base tables exist.
    from core.migrations import run_migrations

    migration_conn = get_connection()
    try:
        run_migrations(migration_conn)
    finally:
        migration_conn.close()