# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from functools import wraps
from core.ui import mostrar_error
from core.navigation import input_prompt # For 'Presione Enter...'

def admin_required(func):
    """
    Decorator that checks if the current user has 'admin' role.
    Assumes the decorated method is part of a class that has
    'self.current_user' available and it contains a 'role' key.
    """
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        if not hasattr(self, 'current_user') or not self.current_user:
            mostrar_error("Error de autenticación: Usuario no disponible. Vuelva a iniciar sesión.")
            input_prompt("Presione Enter para continuar...")
            return

        if self.current_user.get('role') not in ['admin', 'owner']:
            mostrar_error("Acceso denegado: Se requiere rol de administrador o owner para realizar esta acción.")
            input_prompt("Presione Enter para continuar...")
            return

        return func(self, *args, **kwargs)
    return wrapper

def role_required(allowed_roles):
    """
    Decorator that checks if the current user has one of the allowed roles.
    'allowed_roles' should be an iterable (e.g., list, tuple) of role strings.
    Assumes the decorated method is part of a class that has
    'self.current_user' available and it contains a 'role' key.
    """
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            if not hasattr(self, 'current_user') or not self.current_user:
                mostrar_error("Error de autenticación: Usuario no disponible. Vuelva a iniciar sesión.")
                input_prompt("Presione Enter para continuar...")
                return

            user_role = self.current_user.get('role')
            
            # Owner always has access
            if user_role == 'owner':
                return func(self, *args, **kwargs)

            if user_role not in allowed_roles:
                mostrar_error(f"Acceso denegado: Se requieren los roles {', '.join(allowed_roles)} para realizar esta acción. Su rol es '{user_role}'.")
                input_prompt("Presione Enter para continuar...")
                return

            return func(self, *args, **kwargs)
        return wrapper
    return decorator

def owner_required(func):
    """
    Decorator that checks if the current user has 'owner' role.
    Assumes the decorated method is part of a class that has
    'self.current_user' available and it contains a 'role' key.
    """
    @wraps(func)
    def wrapper(self, *args, **kwargs):
        if not hasattr(self, 'current_user') or not self.current_user:
            mostrar_error("Error de autenticación: Usuario no disponible. Vuelva a iniciar sesión.")
            input_prompt("Presione Enter para continuar...")
            return

        if self.current_user.get('role') != 'owner':
            mostrar_error("Acceso denegado: Se requiere rol de owner para realizar esta acción.")
            input_prompt("Presione Enter para continuar...")
            return

        return func(self, *args, **kwargs)
    return wrapper
