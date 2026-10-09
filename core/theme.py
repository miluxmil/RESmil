# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.console import Console
from rich.panel import Panel
from rich.align import Align
from rich.text import Text
from rich import box

console = Console()

PRIMARY = "cyan"
SUCCESS = "green"
ERROR = "red"
WARNING = "yellow"
DIM = "dim"

def panel(title, content, style=PRIMARY):
    return Align.center(
        Panel(
            content,
            title=f"[bold {style}]{title}[/bold {style}]",
            border_style=style,
            box=box.ROUNDED,
            padding=(1, 4)
        )
    )

def success(message):
    console.print(panel("✔ Éxito", f"[bold green]{message}[/bold green]", SUCCESS))

def error(message):
    console.print(panel("✖ Error", f"[bold red]{message}[/bold red]", ERROR))

def warning(message):
    console.print(panel("⚠ Advertencia", f"[yellow]{message}[/yellow]", WARNING))

def info(message):
    console.print(panel("ℹ Información", f"[dim]{message}[/dim]", PRIMARY))
