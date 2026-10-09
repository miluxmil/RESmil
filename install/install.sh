#!/bin/bash
# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

# --- COLORES PARA LA TERMINAL ---
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

clear
echo -e "${CYAN}┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓${NC}"
echo -e "${CYAN}┃          INSTALADOR OFICIAL DE RESMIL v1.0            ┃${NC}"
echo -e "${CYAN}┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛${NC}"
echo ""

# --- CONFIGURACIÓN DE URLS (LLENAR MANUALMENTE) ---
SOURCE_URL="[URL_AQUI_PARA_DESCARGAR_EL_CODIGO_FUENTE]"
RESOURCES_URL="[URL_AQUI_PARA_RECURSOS_ADICIONALES]"

# --- 1. VERIFICACIÓN DE DEPENDENCIAS DEL SISTEMA ---
echo -e "${YELLOW}[1/4] Verificando dependencias del sistema...${NC}"
pkg update -y && pkg upgrade -y
pkg install -y python sqlite git nodejs-lts termux-api

# --- 2. CONFIGURACIÓN DEL ENTORNO PYTHON ---
echo -e "${YELLOW}[2/4] Instalando librerías de Python...${NC}"
pip install --upgrade pip
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    pip install rich reportlab requests cryptography bcrypt Flask waitress
fi

# --- 3. CONFIGURACIÓN DE CARPETAS Y PERMISOS ---
echo -e "${YELLOW}[3/4] Configurando carpetas del sistema...${NC}"
mkdir -p data backups security core/keys modules/__pycache__

# Si el archivo principal no existe, intentar descargarlo (Placeholder para URL)
if [ ! -f "main.py" ]; then
    echo -e "${CYAN}Descargando código fuente desde ${SOURCE_URL}...${NC}"
    # git clone $SOURCE_URL .
fi

# Inicializar base de datos
python3 -c "from core.db import init_db; init_db()"
echo -e "${GREEN}✓ Base de datos inicializada correctamente.${NC}"

# --- 4. CREACIÓN DE ACCESO DIRECTO ---
echo -e "${YELLOW}[4/4] Creando comando de acceso rápido...${NC}"
RESMIL_CMD="/data/data/com.termux/files/usr/bin/resmil"
cat <<EOF > $RESMIL_CMD
#!/bin/bash
cd $(pwd)
python3 main.py
EOF
chmod +x $RESMIL_CMD

echo ""
echo -e "${GREEN}┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓${NC}"
echo -e "${GREEN}┃         ¡INSTALACIÓN COMPLETADA CON ÉXITO!            ┃${NC}"
echo -e "${GREEN}┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛${NC}"
echo -e "${CYAN}Ahora puedes iniciar el sistema escribiendo: ${YELLOW}resmil${NC}"
echo -e "${CYAN}Ubicación del sistema: ${YELLOW}$(pwd)${NC}"
echo ""
