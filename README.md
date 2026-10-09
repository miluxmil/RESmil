# RESmil 🍳📦

> **Sistema Integral de Gestión para Cocina, Restauración e Inventario**  
> Diseñado para optimizar la operativa diaria en hostelería: control de stock, escandallos, compras, eventos, horarios y gestión de costes.

[![License: GPL-3.0-or-later](https://img.shields.io/badge/License-GPL--3.0--or--later-blue.svg)](LICENSE)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Platform: Linux | Termux | macOS](https://img.shields.io/badge/Platform-Linux%20%7C%20Termux%20%7C%20macOS-green.svg)]()
[![Author: miluxmil](https://img.shields.io/badge/Author-miluxmil-orange.svg)](https://t.me/miluxmil)

---

## 📋 Tabla de Contenidos

- [Descripción General](#-descripción-general)
- [Características Principales](#-características-principales)
- [Arquitectura del Sistema](#-arquitectura-del-sistema)
- [Estructura del Repositorio](#-estructura-del-repositorio)
- [Requisitos Previos](#-requisitos-previos)
- [Instalación](#-instalación)
  - [Opción 1: Entorno Linux / PC / Servidor](#opción-1-entorno-linux--pc--servidor)
  - [Opción 2: Android con Termux](#opción-2-android-con-termux)
- [Puesta en Marcha](#-puesta-en-marcha)
  - [Interfaz de Terminal (CLI)](#1-interfaz-de-terminal-cli)
  - [Panel de Control Web](#2-panel-de-control-web)
- [Sistema de Usuarios y Roles](#-sistema-de-usuarios-y-roles)
- [Licenciamiento y Seguridad](#-licenciamiento-y-seguridad)
- [Licencia](#-licencia)
- [Autor y Contacto](#-autor-y-contacto)

---

## 📖 Descripción General

**RESmil** es una plataforma modular y ligera desarrollada en Python concebida para la gestión integral de cocinas profesionales, restaurantes, obradores y empresas de catering. 

Combina dos experiencias de usuario sobre un mismo motor de datos SQLite de alta concurrencia:
1. **Interfaz CLI Avanzada**: Diseñada con [Rich](https://github.com/Textualize/rich), optimizada para su uso ultrarrápido en terminales, servidores remotos o dispositivos móviles mediante Termux.
2. **Interfaz Web Responsiva**: Desarrollada con [Flask](https://flask.palletsprojects.com/) y desplegada en producción mediante [Waitress](https://docs.pylonsproject.org/projects/waitress/), accesible desde cualquier navegador en la red local.

---

## ✨ Características Principales

### 🏢 Proveedores
- Fichero completo de proveedores con datos de contacto (teléfono, email, dirección).
- Historial de suministros y vinculación directa a presentaciones de productos.

### 📦 Productos y Presentaciones
- Catálogo de ingredientes y materias primas agrupados por categorías.
- Soporte para **mermas operativas (%)** y **factores de rendimiento**.
- Precios y unidades personalizadas por proveedor (caja, kg, litro, unidad, etc.).

### 📊 Inventario y Stock
- Supervisión en tiempo real del stock actual frente al stock mínimo.
- Ajustes de inventario, mermas imprevistas y entradas directas.
- Generación automática de listas de compra basadas en faltantes de stock mínimo.

### 🛒 Compras y Listas de Pedidos
- Creación y seguimiento de listas de pedidos por proveedor o necesidad.
- Registro detallado de compras con impacto automático en el inventario.
- Historial continuo de evolución de precios de compra.

### 🍳 Recetas y Escandallos
- Fichas técnicas completas con ingredientes, cantidades y pasos de elaboración.
- Cálculo dinámico y preciso de costes por ración considerando mermas y rendimientos.
- Exportación de recetas y fichas a formato PDF con formato profesional.

### 👥 Personal y Horarios
- Gestión de trabajadores y cargos dentro del equipo de cocina y sala.
- Cuadrante semanal y diario de turnos, jornadas, descansos y vacaciones.
- Resumen en tiempo real del personal activo en el turno actual desde el Dashboard.

### 📋 Carta y Menú
- Creación de platos de carta vinculados a recetas base.
- Cálculo instantáneo de margen bruto comercial y porcentaje de *Food Cost*.

### 💰 Análisis de Costes
- Monitoreo de rentabilidad global e indicadores clave de rendimiento operacional.
- Visualización de desviaciones de costes entre compra teórica y real.

### 📅 Eventos y Catering
- Planificación de servicios, banquetes y eventos especiales.
- Cálculo automático de escalado de ingredientes y requerimientos de compra según el número de comensales.

### 🛡️ Copias de Seguridad Automáticas
- Creación de backups diarios de la base de datos al iniciar el sistema.
- Rotación automática que conserva los últimos 7 respaldos para garantizar la recuperación ante fallos.

---

## 🏛️ Arquitectura del Sistema

El proyecto sigue el patrón de diseño **Repository Pattern** y principios de arquitectura limpia:

- **Separación de Responsabilidades**: Desacoplamiento total entre la capa de presentación (CLI y Web), la lógica de negocio (`modules/`) y el acceso a datos (`core/repositories/`).
- **Base de Datos Robusta**: SQLite configurado con `PRAGMA journal_mode = WAL` (Write-Ahead Logging) y claves foráneas activas (`foreign_keys = ON`), garantizando transacciones atómicas y lecturas concurrentes sin bloqueos.
- **Seguridad**: Autenticación con cifrado unidireccional y salting mediante `bcrypt`.
- **Criptografía RSA-2048**: Sistema de validación de licencias de hardware basado en firma digital asimétrica.

---

## 📂 Estructura del Repositorio

```text
RESmil/
├── auth.py                  # Autenticación, gestión de usuarios y roles (bcrypt)
├── core/                    # Núcleo del sistema
│   ├── config_manager.py    # Gestor de configuraciones persistentes
│   ├── database.py          # Adaptadores y utilidades de base de datos
│   ├── db.py                # Inicialización de esquema y conexiones WAL
│   ├── keys/                # Clave pública RSA del sistema
│   │   └── public_key.pem
│   ├── license_manager.py   # Validador de licencias criptográficas
│   ├── navigation.py        # Control de navegación y excepciones de menú
│   ├── privileges.py        # Decoradores de control de acceso por rol
│   ├── repositories/        # Capa de acceso a datos (Repositorios)
│   │   ├── carta_repo.py
│   │   ├── compras_repo.py
│   │   ├── config_repo.py
│   │   ├── eventos_repo.py
│   │   ├── listas_pedidos_repo.py
│   │   ├── personal_repo.py
│   │   ├── precios_repo.py
│   │   ├── presentacion_proveedor_repo.py
│   │   ├── presentaciones_repo.py
│   │   ├── productos_repo.py
│   │   ├── proveedores_repo.py
│   │   └── recetas_repo.py
│   ├── theme.py             # Configuración de estilos visuales
│   └── ui.py                # Componentes visuales y tablas en terminal (Rich)
├── data/                    # Directorio de datos locales (ignorado en git)
│   └── .gitkeep
├── install/                 # Scripts de instalación automatizada
│   └── install.sh           # Instalador para entornos Android / Termux
├── main.py                  # Punto de entrada principal (Terminal CLI)
├── modules/                 # Módulos de lógica de negocio
│   ├── carta.py
│   ├── compras.py
│   ├── configuracion.py
│   ├── costos.py
│   ├── eventos.py
│   ├── horarios.py
│   ├── inventario.py
│   ├── personal.py
│   ├── productos_y_presentaciones.py
│   ├── proveedores.py
│   └── recetas.py
├── requirements.txt         # Dependencias de Python
├── security/                # Utilidades de seguridad y generación de claves RSA
│   ├── generar_claves.py    # Generador de pares de claves RSA
│   ├── keygen.py            # Generador de licencias por ID de sistema
│   └── public_key.pem       # Clave pública de verificación
├── tools/                   # Scripts y herramientas auxiliares de mantenimiento
├── web/                     # Interfaz web (Flask + Waitress)
│   ├── app.py               # Servidor web y API REST
│   ├── static/              # Archivos estáticos (CSS, JS, imágenes)
│   └── templates/           # Plantillas HTML responsivas
├── .gitignore               # Reglas de exclusión para Git
├── LICENSE                  # Licencia GNU GPL v3.0 o posterior
└── README.md                # Documentación del proyecto
```

---

## ⚙️ Requisitos Previos

- **Python** 3.10 o superior.
- **Git** instalado.
- **SQLite3**.
- En distribuciones Linux basadas en Debian/Ubuntu: `python3-pip`, `python3-venv`.

---

## 🚀 Instalación

### Opción 1: Entorno Linux / PC / Servidor

1. **Clonar el repositorio**:
   ```bash
   git clone https://github.com/miluxmil/RESmil.git
   cd RESmil
   ```

2. **Crear un entorno virtual (recomendado)**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Instalar dependencias**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

### Opción 2: Android con Termux

RESmil incluye un instalador preparado especialmente para el entorno **Termux**:

1. Abrir Termux y clonar el repositorio:
   ```bash
   pkg update -y && pkg install -y git
   git clone https://github.com/miluxmil/RESmil.git
   cd RESmil
   ```

2. Ejecutar el script instalador:
   ```bash
   bash install/install.sh
   ```

3. El instalador configurará el comando de acceso directo `resmil` en tu terminal.

---

## 🚦 Puesta en Marcha

### 1. Interfaz de Terminal (CLI)

Para iniciar el sistema en modo terminal:

```bash
python3 main.py
```

Al iniciarse por primera vez:
1. **Base de Datos**: Se inicializarán automáticamente todas las tablas de `data/resmil.db`.
2. **Usuario Owner**: El sistema te solicitará crear el usuario con rol de propietario inicial (`owner`) y su contraseña.
3. **Licencia**: Se verificará la licencia activa del equipo (ver sección [Licenciamiento y Seguridad](#-licenciamiento-y-seguridad)).

### 2. Panel de Control Web

Para iniciar el servidor web:

```bash
python3 web/app.py
```

- El servidor se ejecutará de forma predeterminada en `http://localhost:5000` (o `http://<IP-DE-TU-DISPOSITIVO>:5000` en tu red local).
- Inicia sesión con las mismas credenciales creadas en la interfaz de terminal.

---

## 👤 Sistema de Usuarios y Roles

RESmil cuenta con un modelo de control de acceso basado en roles (**RBAC**):

| Rol | Descripción | Permisos |
| :--- | :--- | :--- |
| **`owner`** | Propietario del negocio | Acceso total e ilimitado a todos los módulos y administración de usuarios. |
| **`admin`** | Administrador | Control operativo, compras, recetas, personal, eventos y configuración. |
| **`financiero`** | Gestión económica | Control de compras, facturas, cartas, costes y reportes. |
| **`operativo` / `común`** | Personal de cocina | Acceso a consulta de recetas, inventario y eventos sin permisos de modificación sensible. |

---

## 🔐 Licenciamiento y Seguridad

RESmil incorpora un mecanismo de activación por equipo basado en firmas digitales RSA-2048:

1. Al ejecutarse en un entorno nuevo, el sistema generará un identificador único de hardware (`System ID`).
2. Para activar la instalación, se requiere una clave de activación firmada digitalmente con la clave privada del autor.
3. Puedes contactar directamente con el autor a través de Telegram: [t.me/miluxmil](https://t.me/miluxmil).

### Para Desarrolladores y Self-Hosting:
Si deseas gestionar tus propias claves:
- Ejecuta `python3 security/generar_claves.py` para crear un nuevo par de claves (`private_key.pem` y `public_key.pem`).
- Copia `public_key.pem` a `core/keys/public_key.pem`.
- Genera licencias para tus equipos utilizando `python3 security/keygen.py`.
- **Nota de Seguridad**: Nunca compartas ni subas tu archivo `security/private_key.pem` a repositorios públicos. El archivo `.gitignore` ya está preconfigurado para protegerlo.

---

## 📄 Licencia

Este proyecto está distribuido bajo la licencia **GNU General Public License v3.0 o posterior (GPL-3.0-or-later)**.  
Consulta el archivo [LICENSE](LICENSE) para conocer los términos completos.

```text
RESmil - Sistema Integral de Gestión para Cocina y Restauración
Copyright (C) 2026 miluxmil

Este programa es software libre: puedes redistribuirlo y/o modificarlo
bajo los términos de la Licencia Pública General de GNU según es publicada
por la Free Software Foundation, bien de la versión 3 de dicha Licencia
o (a tu elección) cualquier versión posterior.
```

---

## 👨‍💻 Autor y Contacto

- **Autor**: miluxmil
- **Telegram**: [@miluxmil](https://t.me/miluxmil)
- **Repositorio**: [https://github.com/miluxmil/RESmil](https://github.com/miluxmil/RESmil)

---
*Hecho con dedicación para profesionales de la gastronomía y la cocina.* 🍳🔥
