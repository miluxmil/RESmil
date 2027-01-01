# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later
# See the LICENSE file for details.

"""Versioned, idempotent SQLite schema migrations."""

from datetime import datetime, timezone


def _migration_1(cursor):
    """Add columns already consumed by repositories but missing from the base schema."""
    product_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(productos)").fetchall()
    }
    if "rendimiento" not in product_columns:
        cursor.execute(
            "ALTER TABLE productos "
            "ADD COLUMN rendimiento REAL NOT NULL DEFAULT 1.0"
        )

    event_item_columns = {
        row[1]
        for row in cursor.execute("PRAGMA table_info(items_evento_menu)").fetchall()
    }
    if "receta_id" not in event_item_columns:
        cursor.execute(
            "ALTER TABLE items_evento_menu "
            "ADD COLUMN receta_id INTEGER "
            "REFERENCES recetas(id) ON DELETE SET NULL"
        )


def _migration_2(cursor):
    """Add permanent user-facing sequential numbers to existing products."""
    product_columns = {
        row[1] for row in cursor.execute("PRAGMA table_info(productos)").fetchall()
    }
    if "numero_producto" not in product_columns:
        cursor.execute(
            "ALTER TABLE productos ADD COLUMN numero_producto INTEGER"
        )

    # Assign stable consecutive numbers to legacy products exactly once.
    products = cursor.execute(
        "SELECT id FROM productos WHERE numero_producto IS NULL ORDER BY id"
    ).fetchall()
    next_number = cursor.execute(
        "SELECT COALESCE(MAX(numero_producto), 0) FROM productos"
    ).fetchone()[0]
    for product in products:
        next_number += 1
        cursor.execute(
            "UPDATE productos SET numero_producto = ? WHERE id = ?",
            (next_number, product[0]),
        )

    cursor.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_productos_numero_producto "
        "ON productos(numero_producto)"
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS secuencia_productos (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            ultimo_numero INTEGER NOT NULL CHECK (ultimo_numero >= 0)
        )
        """
    )
    cursor.execute(
        """
        INSERT INTO secuencia_productos (id, ultimo_numero)
        SELECT 1, COALESCE(MAX(numero_producto), 0) FROM productos WHERE 1
        ON CONFLICT(id) DO UPDATE SET
            ultimo_numero = MAX(
                secuencia_productos.ultimo_numero,
                excluded.ultimo_numero
            )
        """
    )


MIGRATIONS = (
    (1, "add_recipe_yield_and_event_recipe_reference", _migration_1),
    (2, "add_permanent_sequential_product_numbers", _migration_2),
)


def run_migrations(conn):
    """Apply pending migrations atomically using an immediate write transaction."""
    if conn.in_transaction:
        raise RuntimeError(
            "run_migrations requires a connection without an active transaction"
        )

    try:
        # Serialize migration runners before reading the applied-version table.
        # This prevents two processes from applying the same migration at once.
        conn.execute("BEGIN IMMEDIATE")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )

        applied = {
            row[0]
            for row in conn.execute(
                "SELECT version FROM schema_migrations"
            ).fetchall()
        }

        for version, name, migration in MIGRATIONS:
            if version in applied:
                continue

            migration(conn.cursor())
            conn.execute(
                """
                INSERT INTO schema_migrations (version, name, applied_at)
                VALUES (?, ?, ?)
                """,
                (version, name, datetime.now(timezone.utc).isoformat()),
            )

        conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
