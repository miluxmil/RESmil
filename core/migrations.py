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


MIGRATIONS = (
    (1, "add_recipe_yield_and_event_recipe_reference", _migration_1),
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
