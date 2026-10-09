# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from rich.prompt import Prompt


class BackException(Exception):
    pass


class MainMenuException(Exception):
    pass


def input_prompt(mensaje, default=None, secret=False):
    """
    Input universal con navegación integrada.
    b  -> volver
    mi -> menú principal
    """
    raw_value = Prompt.ask(mensaje, default=default)
    
    # Handle NoneType if Prompt.ask returns None (e.g., EOF)
    if raw_value is None:
        value = "" 
    else:
        value = raw_value.strip()

    if value == "b":
        raise BackException()

    if value == "mi":
        raise MainMenuException()

    return value
