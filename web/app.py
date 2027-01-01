# RESmil - Sistema de Gestión para Cocina
# Copyright (C) 2026 miluxmil
# Licensed under the GNU General Public License v3.0 or later (GPL-3.0-or-later)
# See the LICENSE file for details.

from flask import Flask, render_template, jsonify, request, session, redirect, url_for, flash
from functools import wraps
import sys
import os
from datetime import datetime, timedelta

# Añadir el directorio raíz al path para importar core y modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from core.repositories.presentaciones_repo import PresentacionesRepository
from core.repositories.recetas_repo import RecetasRepository
from core.repositories.personal_repo import PersonalRepository
from core.repositories.eventos_repo import EventosRepository
from core.repositories.listas_pedidos_repo import ListasPedidosRepository
from core.repositories.presentacion_proveedor_repo import PresentacionProveedorRepository
from core.repositories.compras_repo import ComprasRepository
from core.repositories.precios_repo import PreciosRepository
from core.repositories.proveedores_repo import ProveedoresRepository
from core.config_manager import ConfigManager
from core.db import get_connection, init_db
from core.repositories.carta_repo import CartaRepository
import auth

import logging
import time

# Configuración de Logging para Debug
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger("RESmil-Web")

app = Flask(__name__)
app.secret_key = 'resmil_secret_key_web_poc' # Cambiar en producción
app.permanent_session_lifetime = timedelta(hours=2)

@app.before_request
def start_timer():
    session.permanent = False
    request.start_time = time.time()
    if request.endpoint and 'static' not in request.endpoint:
        logger.info(f"➡ Inicia {request.method} {request.path}")

@app.after_request
def log_request(response):
    if hasattr(request, 'start_time'):
        duration = time.time() - request.start_time
        logger.info(f"⬅ Termina {request.method} {request.path} - Estado: {response.status_code} - Tiempo: {duration:.4f}s")
    return response

@app.route('/api/status')
def api_status():
    """Ruta para verificar si el servidor está vivo."""
    return jsonify({"status": "online", "time": datetime.now().isoformat()})

# Repositorios e Instancias
config = ConfigManager()
pres_repo = PresentacionesRepository()
recetas_repo = RecetasRepository()
personal_repo = PersonalRepository()
eventos_repo = EventosRepository()
listas_repo = ListasPedidosRepository()
pp_repo = PresentacionProveedorRepository()
compras_repo = ComprasRepository()
precios_repo = PreciosRepository()
prov_repo = ProveedoresRepository()
carta_repo = CartaRepository()

# Inicializar el esquema completo y aplicar migraciones antes de crear usuarios.
init_db()
auth.create_users_table()

# ==============================
# SEGURIDAD & MIDDLEWARE
# ==============================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session['user'].get('role') not in ['admin', 'owner']:
            return jsonify({"error": "Acceso denegado. Se requieren permisos de administrador."}), 403
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = auth._authenticate_user(username, password)
        if user:
            session.clear()
            session['user'] = user
            session.permanent = False
            logger.info(f"✅ Login exitoso: {username}")
            return redirect(url_for('index'))
        else:
            logger.warning(f"❌ Intento de login fallido: {username}")
            flash('Credenciales incorrectas', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    username = session.get('user', {}).get('username', 'Anónimo')
    session.clear()
    logger.info(f"🚪 Sesión cerrada: {username}")
    return redirect(url_for('login'))

# ==============================
# RUTAS DE PÁGINAS (FRONTEND)
# ==============================

@app.route('/')
@login_required
def index():
    return render_template('index.html', user=session['user'], page="inventario")

@app.route('/recetas')
@login_required
def recetas():
    return render_template('recetas.html', user=session['user'], page="recetas")

@app.route('/personal')
@login_required
def personal():
    return render_template('personal.html', user=session['user'], page="personal")

@app.route('/eventos')
@login_required
def eventos():
    return render_template('eventos.html', user=session['user'], page="eventos")

@app.route('/compras')
@login_required
def compras():
    return render_template('compras.html', user=session['user'], page="compras")

@app.route('/carta')
@login_required
def carta():
    return render_template('carta.html', user=session['user'], page="carta")

from werkzeug.utils import secure_filename

@app.route('/configuracion', methods=['GET', 'POST'])
@login_required
def configuracion():
    if session['user'].get('role') not in ['admin', 'owner']:
        flash('Acceso denegado. Se requieren permisos de administrador.', 'error')
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        # Manejo de subida de Logo
        logo_file = request.files.get('logo_upload')
        logo_path = request.form.get('logo_path')
        
        if logo_file and logo_file.filename != '':
            filename = secure_filename(logo_file.filename)
            upload_folder = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
            os.makedirs(upload_folder, exist_ok=True)
            full_path = os.path.join(upload_folder, filename)
            logo_file.save(full_path)
            # Guardamos la ruta relativa para que Flask pueda servirla
            logo_path = f"static/uploads/{filename}"

        empresa_dict = {
            "nombre": request.form.get('nombre_empresa'), 
            "direccion": request.form.get('direccion'), 
            "telefono": request.form.get('telefono'), 
            "rfc": request.form.get('rfc'), 
            "email": request.form.get('email')
        }
        config.set_empresa(empresa_dict)
        config.set_moneda(request.form.get('moneda', 'MXN'))
        config.set_logo_path(logo_path)
        config.set_ruta_exportaciones(request.form.get('ruta_exportaciones', '.'))
        flash('Configuración actualizada correctamente', 'success')
        return redirect(url_for('configuracion'))
        
    return render_template('configuracion.html', 
                          user=session['user'], 
                          page="configuracion", 
                          empresa=config.get_empresa(), 
                          moneda=config.get_moneda(), 
                          logo_path=config.get_logo_path(), 
                          ruta_exportaciones=config.get_ruta_exportaciones())

@app.route('/usuarios')
@login_required
@admin_required
def usuarios():
    return render_template('usuarios.html', user=session['user'], page="usuarios")

# ==============================
# API USUARIOS
# ==============================

@app.route('/api/usuarios', methods=['GET'])
@login_required
@admin_required
def api_get_users():
    return jsonify(auth.get_users())

@app.route('/api/usuarios', methods=['POST'])
@login_required
@admin_required
def api_add_user():
    try:
        data = request.json
        success = auth.create_user(
            data['username'], 
            data['password'], 
            data.get('role', 'operativo'), 
            data.get('nombre_personal'), 
            data.get('cargo')
        )
        if success: return jsonify({"success": True})
        return jsonify({"error": "El usuario ya existe"}), 400
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/usuarios/<int:id>', methods=['PUT'])
@login_required
@admin_required
def api_edit_user(id):
    try:
        data = request.json
        # Actualizar detalles básicos
        auth.update_user_details(id, data.get('nombre_personal'), data.get('cargo'))
        # Actualizar rol si se proporciona y el usuario actual tiene permiso
        if 'role' in data:
            auth.update_user_role(id, data['role'])
        # Actualizar contraseña si se proporciona
        if data.get('password'):
            auth.change_user_password(id, data['password'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/usuarios/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_delete_user(id):
    if auth.delete_user(id): return jsonify({"success": True})
    return jsonify({"error": "No se puede eliminar este usuario (puede ser el owner)"}), 400

@app.route('/api/usuarios/<int:id>/toggle_active', methods=['POST'])
@login_required
@admin_required
def api_toggle_user(id):
    try:
        data = request.json
        if auth.set_user_active_status(id, data['active']):
            return jsonify({"success": True})
        return jsonify({"error": "No se pudo cambiar el estatus"}), 400
    except Exception as e: return jsonify({"error": str(e)}), 400

# ==============================
# API INVENTARIO
# ==============================

@app.route('/api/inventario')
@login_required
def api_inventario():
    return jsonify([{"id": p["id"], "producto": p["producto_nombre"], "presentacion": p["nombre_presentacion"], "unidad": p["unidad_medida"], "stock": p["stock_actual"], "minimo": p["stock_minimo"], "proveedores": p["proveedores_nombres"] or "", "estado": "Bajo Stock" if p["stock_actual"] < p["stock_minimo"] else "OK"} for p in pres_repo.obtener_con_info_producto_filtrado(limite=300)])

@app.route('/api/inventario/stock', methods=['POST'])
@login_required
@admin_required
def api_inv_stock():
    try:
        data = request.json
        pres_repo.actualizar_stock_y_minimo(data['id'], data['nuevo_stock'], data['nuevo_minimo'])
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/proveedores')
@login_required
def api_proveedores():
    return jsonify([dict(p) for p in prov_repo.obtener_todos()])

@app.route('/api/inventario/proveedores', methods=['GET'])
@login_required
def api_inv_prov_list():
    pres_id = request.args.get('presentacion_id')
    if pres_id: return jsonify([dict(p) for p in pp_repo.obtener_proveedores(pres_id)])
    return jsonify([dict(p) for p in prov_repo.obtener_todos()])

@app.route('/api/inventario/asignar_proveedor', methods=['POST'])
@login_required
@admin_required
def api_inv_assign_prov():
    try:
        data = request.json
        pp_repo.asignar(data['presentacion_id'], data['proveedor_id'])
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/inventario/precios', methods=['POST'])
@login_required
@admin_required
def api_inv_reg_precio():
    try:
        data = request.json
        precios_repo.registrar_precio(data['presentacion_id'], data['proveedor_id'], data['precio'])
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

# ==============================
# API RECETAS
# ==============================

@app.route('/api/recetas', methods=['GET'])
@login_required
def api_get_recetas():
    recetas = recetas_repo.obtener_todas_recetas()
    moneda = config.get_moneda()
    return jsonify([{
        "id": r["id"], "nombre": r["nombre"], "categoria": r["categoria"], "porciones": r["porciones"], 
        "costo": f"{moneda} {r['costo_produccion']:.2f}", "precio_sugerido": f"{moneda} {r['precio_venta_sugerido']:.2f}"
    } for r in recetas])

@app.route('/api/recetas', methods=['POST'])
@login_required
@admin_required
def api_crear_receta():
    try:
        data = request.json
        rid = recetas_repo.crear_receta(data['nombre'], data.get('descripcion',''), data.get('categoria','General'), float(data.get('porciones', 1.0)), 0.0, 0.0)
        return jsonify({"success": True, "id": rid})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/<int:id>', methods=['GET'])
@login_required
def api_get_receta_detalle(id):
    info = recetas_repo.obtener_receta_por_id(id)
    if not info: return jsonify({"error": "No existe"}), 404
    return jsonify({
        "info": dict(info),
        "ingredientes": [dict(i) for i in recetas_repo.obtener_ingredientes_receta(id)],
        "pasos": [dict(p) for p in recetas_repo.obtener_pasos_receta(id)]
    })

@app.route('/api/recetas/<int:id>', methods=['PUT'])
@login_required
@admin_required
def api_edit_receta(id):
    try:
        data = request.json
        actual = recetas_repo.obtener_receta_por_id(id)
        recetas_repo.actualizar_receta(id, data['nombre'], data.get('descripcion',''), data.get('categoria','General'), float(data.get('porciones', 1.0)), actual['costo_produccion'], actual['precio_venta_sugerido'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_del_receta(id):
    try:
        recetas_repo.eliminar_receta(id)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/<int:id>/ingredientes', methods=['POST'])
@login_required
@admin_required
def api_add_ingrediente(id):
    try:
        data = request.json
        recetas_repo.agregar_ingrediente(id, data['presentacion_id'], float(data['cantidad']), data['unidad'])
        from modules.recetas import RecetasModule
        RecetasModule(session['user'])._recalcular_costo_y_precio_receta(id)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/ingredientes/<int:ing_id>', methods=['DELETE'])
@login_required
@admin_required
def api_del_ingrediente(ing_id):
    try:
        conn = get_connection(); res = conn.execute("SELECT receta_id FROM ingredientes_receta WHERE id=?", (ing_id,)).fetchone(); rid = res[0] if res else None; conn.close()
        recetas_repo.eliminar_ingrediente(ing_id)
        if rid:
            from modules.recetas import RecetasModule
            RecetasModule(session['user'])._recalcular_costo_y_precio_receta(rid)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/<int:id>/pasos', methods=['POST'])
@login_required
@admin_required
def api_add_paso(id):
    try:
        data = request.json
        recetas_repo.agregar_paso(id, data['numero'], data['descripcion'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/recetas/pasos/<int:paso_id>', methods=['DELETE'])
@login_required
@admin_required
def api_del_paso(paso_id):
    try:
        recetas_repo.eliminar_paso(paso_id)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

# ==============================
# API CARTA (MENÚ)
# ==============================

@app.route('/api/carta')
@login_required
def api_get_carta():
    elementos = carta_repo.obtener_todos_elementos_carta()
    moneda = config.get_moneda()
    return jsonify([{
        "id": el["id"], "nombre": el["nombre"], "descripcion": el["descripcion"], 
        "precio": el["precio"], "precio_f": f"{moneda} {el['precio']:.2f}",
        "categoria_id": el["categoria_id"], "categoria_nombre": el["categoria_nombre"]
    } for el in elementos])

@app.route('/api/carta/categorias')
@login_required
def api_get_categorias():
    return jsonify([dict(c) for c in carta_repo.obtener_todas_categorias()])

@app.route('/api/carta', methods=['POST'])
@login_required
@admin_required
def api_add_carta_item():
    try:
        data = request.json
        carta_repo.agregar_elemento_carta(data['nombre'], data.get('descripcion',''), float(data['precio']), data['categoria_id'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/carta/<int:id>', methods=['PUT'])
@login_required
@admin_required
def api_edit_carta_item(id):
    try:
        data = request.json
        carta_repo.actualizar_elemento_carta(id, data['nombre'], data.get('descripcion',''), float(data['precio']), data['categoria_id'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/carta/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_del_carta_item(id):
    try:
        carta_repo.eliminar_elemento_carta(id)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/carta/categorias', methods=['POST'])
@login_required
@admin_required
def api_add_categoria():
    try:
        data = request.json
        carta_repo.crear_categoria(data['nombre'])
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/carta/categorias/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_del_categoria(id):
    try:
        carta_repo.eliminar_categoria(id)
        return jsonify({"success": True})
    except Exception as e: return jsonify({"error": str(e)}), 400

# ==============================
# API PERSONAL
# ==============================

@app.route('/api/personal/hoy')
@login_required
def api_personal_hoy():
    try:
        hoy = datetime.now().strftime("%Y-%m-%d")
        horarios = personal_repo.obtener_horarios_fecha(hoy)
        return jsonify([{"nombre": h['nombre'], "cargo": h['cargo'], "inicio": h['hora_inicio'] or "-", "fin": h['hora_fin'] or "-", "tipo": h['tipo_actividad'] or "LIBRE", "notas": h['descripcion'] or "-"} for h in horarios])
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route('/api/personal/trabajadores')
@login_required
def api_personal_lista():
    return jsonify([dict(t) for t in personal_repo.obtener_todos_trabajadores()])

@app.route('/api/personal/trabajadores', methods=['POST'])
@login_required
@admin_required
def api_worker_add():
    try:
        data = request.json
        personal_repo.agregar_trabajador(data['nombre'], data['cargo'], data['fecha_ingreso'], data.get('telefono',''), data.get('email',''), data.get('estatus','activo'))
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/personal/trabajadores/<int:id>', methods=['PUT', 'POST']) # Aceptamos POST por compatibilidad accidental previa
@login_required
@admin_required
def api_worker_edit(id):
    try:
        data = request.json
        personal_repo.actualizar_trabajador(id, data['nombre'], data['cargo'], data['fecha_ingreso'], data.get('telefono',''), data.get('email',''), data.get('estatus','activo'))
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/personal/trabajadores/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_worker_del(id):
    try:
        personal_repo.eliminar_trabajador(id)
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/personal/horarios')
@login_required
def api_horarios():
    try:
        # --- RANGO FIJO DE 38 DÍAS (COHERENCIA WEB/CLI HASTA 22/04) ---
        today = datetime.now()
        fecha_inicio = today - timedelta(days=1)
        fecha_fin = today + timedelta(days=38)

        inicio_str = fecha_inicio.strftime("%Y-%m-%d")
        fin_str = fecha_fin.strftime("%Y-%m-%d")

        res = []
        for t in personal_repo.obtener_todos_trabajadores():
            h = personal_repo.obtener_horarios_trabajador(t['id'], inicio_str, fin_str)
            res.append({
                "trabajador_id": t['id'], "nombre": t['nombre'], "cargo": t['cargo'], 
                "horarios": [{"id": x['id'], "fecha": x['fecha'], "inicio": x['hora_inicio'], "fin": x['hora_fin'], "tipo": x['tipo_actividad'], "desc": x['descripcion']} for x in h]
            })
        return jsonify(res)
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route('/api/personal/horarios', methods=['POST'])
@login_required
@admin_required
def api_horario_add():
    try:
        data = request.json
        trabajador_id = data['trabajador_id']; tipo = data['tipo_actividad']; desc = data.get('descripcion', ''); h_inicio = data['hora_inicio']; h_fin = data['hora_fin']
        if 'fecha_inicio' in data and 'fecha_fin' in data:
            start_date = datetime.strptime(data['fecha_inicio'], "%Y-%m-%d"); end_date = datetime.strptime(data['fecha_fin'], "%Y-%m-%d")
            personal_repo.eliminar_horarios_por_rango(trabajador_id, data['fecha_inicio'], data['fecha_fin'])
            curr = start_date
            while curr <= end_date:
                try: personal_repo.agregar_horario(trabajador_id, curr.strftime("%Y-%m-%d"), h_inicio, h_fin, tipo, desc)
                except: pass
                curr += timedelta(days=1)
        else:
            personal_repo.agregar_horario(trabajador_id, data.get('fecha', datetime.now().strftime("%Y-%m-%d")), h_inicio, h_fin, tipo, desc)
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/personal/horarios/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_horario_del(id):
    try:
        personal_repo.eliminar_horario(id)
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/personal/whatsapp')
@login_required
def api_personal_whatsapp():
    try:
        trabajador_id = request.args.get('id')
        
        # --- RANGO FIJO DE 38 DÍAS (COHERENCIA WEB/CLI HASTA 22/04) ---
        today = datetime.now()
        fecha_inicio = today + timedelta(days=1)
        fecha_fin = today + timedelta(days=38)
        
        trabajadores_a_procesar = []
        if trabajador_id and trabajador_id != 'all':
            t = personal_repo.obtener_trabajador_por_id(int(trabajador_id))
            if t: trabajadores_a_procesar.append(t)
        else:
            trabajadores_a_procesar = personal_repo.obtener_todos_trabajadores()
            
        if not trabajadores_a_procesar:
            return jsonify({"error": "No hay trabajadores seleccionados"}), 404

        output_text = "📅 *HORARIOS DE TRABAJO*\n"
        output_text += f"{fecha_inicio.strftime('%d/%m/%Y')} - {fecha_fin.strftime('%d/%m/%Y')}\n"
        output_text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        
        DIAS_SEMANA_CORTO = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
        TIPOS_NO_LABORABLES = ["descanso", "vacaciones", "incapacidad", "permiso", "libre"]

        for i, t in enumerate(trabajadores_a_procesar):
            horarios = personal_repo.obtener_horarios_trabajador(t["id"], fecha_inicio.strftime("%Y-%m-%d"), fecha_fin.strftime("%Y-%m-%d"))
            if not horarios and trabajador_id != 'all': continue
            
            if i > 0: output_text += "\n━━━━━━━━━━━━━━━━━━━━━━\n\n"
            
            output_text += f"*{t['nombre'].title()}* | {t['cargo'].title()}\n"
            output_text += "──────────────────────\n"
            
            # Listado cronológico día por día
            for h in sorted(horarios, key=lambda x: x['fecha']):
                fecha_dt = datetime.strptime(h["fecha"], "%Y-%m-%d")
                dia_corto = DIAS_SEMANA_CORTO[fecha_dt.weekday()]
                fecha_fmt = fecha_dt.strftime("%d/%m")
                
                if h["tipo_actividad"] in TIPOS_NO_LABORABLES:
                    status_text = h["tipo_actividad"].upper()
                    output_text += f"{dia_corto} {fecha_fmt}: *{status_text}*\n"
                else:
                    output_text += f"{dia_corto} {fecha_fmt}: {h['hora_inicio']} - {h['hora_fin']}\n"

        output_text += "\n━━━━━━━━━━━━━━━━━━━━━━\n"
        output_text += "RESmil v1.0 © 2026\n"
        
        import urllib.parse
        encoded_text = urllib.parse.quote(output_text)
        
        # Si es un trabajador específico y tiene teléfono, enviamos a su número
        if len(trabajadores_a_procesar) == 1:
            t_data = dict(trabajadores_a_procesar[0])
            tel_raw = t_data.get('telefono')
            if tel_raw:
                tel = "".join(filter(str.isdigit, tel_raw))
                # WhatsApp requiere código de país si no está. Por defecto agregamos 52 si tiene 10 dígitos (México)
                if len(tel) == 10: tel = "52" + tel
                whatsapp_url = f"https://wa.me/{tel}?text={encoded_text}"
            else:
                whatsapp_url = f"https://wa.me/?text={encoded_text}"
        else:
            whatsapp_url = f"https://wa.me/?text={encoded_text}"
            
        return jsonify({"success": True, "whatsapp_url": whatsapp_url, "text": output_text})
    except Exception as e: return jsonify({"error": str(e)}), 500

# ==============================
# API EVENTOS
# ==============================

@app.route('/api/eventos')
@login_required
def api_eventos():
    return jsonify([dict(e) for e in sorted(eventos_repo.get_all_events(), key=lambda x: x['fecha'])])

@app.route('/api/eventos', methods=['POST'])
@login_required
@admin_required
def api_event_add():
    try:
        data = request.json
        # Extraer detalles específicos según tipo_evento_general
        details = data.get('details', {})
        eid = eventos_repo.add_event(data['tipo_evento_general'], data['fecha'], data['lugar'], data['numero_personas'], details)
        return jsonify({"success":True, "id": eid})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/eventos/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_event_del(id):
    try:
        eventos_repo.delete_event(id)
        return jsonify({"success":True})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/eventos/menu', methods=['GET'])
@login_required
def api_event_menu_list():
    tipo = request.args.get('tipo')
    return jsonify([dict(i) for i in eventos_repo.get_event_menu_items(tipo=tipo)])

@app.route('/api/eventos/menu', methods=['POST'])
@login_required
@admin_required
def api_event_menu_add():
    try:
        data = request.json
        iid = eventos_repo.add_event_menu_item(data['nombre'], data['tipo'], data.get('descripcion',''), data.get('receta_id'))
        return jsonify({"success":True, "id": iid})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/eventos/insumos/<int:id>', methods=['GET'])
@login_required
def api_event_insumos(id):
    try:
        from modules.eventos import EventosModule
        # Simulamos el cálculo para obtener los datos JSON
        event = eventos_repo.get_event_by_id(id)
        if not event: return jsonify({"error":"No existe"}), 404
        
        # Lógica de cálculo extraída de EventosModule para no duplicar
        numero_personas = event["numero_personas"]
        items_a_procesar = []
        if event["tipo_evento_general"] == "grupo":
            if event["platillo_id"]: items_a_procesar.append(event["platillo_id"])
            if event["complementos_ids"]:
                for cid in event["complementos_ids"].split(','):
                    if cid.strip().isdigit(): items_a_procesar.append(int(cid))
        else: # general
            if event["entrada_id"]: items_a_procesar.append(event["entrada_id"])
            if event["platillo_id_general"]: items_a_procesar.append(event["platillo_id_general"])
            if event["postre_id"]: items_a_procesar.append(event["postre_id"])

        insumos_totales = {}
        for item_id in items_a_procesar:
            item = eventos_repo.get_event_menu_item_by_id(item_id)
            if not item or not item["receta_id"]: continue
            receta = recetas_repo.obtener_receta_por_id(item["receta_id"])
            ingredientes = recetas_repo.obtener_ingredientes_receta(item["receta_id"])
            factor_escala = numero_personas / (receta["porciones"] or 1)
            for ing in ingredientes:
                pres_id = ing["presentacion_id"]
                rendimiento = ing["rendimiento"] if ing["rendimiento"] and ing["rendimiento"] > 0 else 1.0
                factor_conv = ing["cantidad_equivalente"] if ing["cantidad_equivalente"] and ing["cantidad_equivalente"] > 0 else 1.0
                cant_bruta = ((ing["cantidad"] * factor_escala) / rendimiento) / factor_conv
                if pres_id in insumos_totales: insumos_totales[pres_id]["cantidad"] += cant_bruta
                else: insumos_totales[pres_id] = {"nombre": f"{ing['producto_nombre_parent']} ({ing['presentacion_nombre']})", "cantidad": cant_bruta, "unidad": ing["presentacion_unidad"]}
        
        return jsonify(list(insumos_totales.values()))
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route('/api/compras/listas', methods=['GET'])
@login_required
def api_compras_listas():
    return jsonify([{"id": l[0], "codigo": l[1], "fecha": l[2], "estado": l[3], "usuario": l[4]} for l in listas_repo.obtener_todas_las_listas()])

@app.route('/api/compras/listas', methods=['POST'])
@login_required
@admin_required
def api_crear_lista_pers():
    try:
        data = request.json or {}
        codigo = data.get('codigo') or f"WEB-PERS-{datetime.now().strftime('%m%d-%H%M')}"
        items = []
        for item in data.get('items', []):
            proveedor_id = item.get('proveedor_id')
            if not proveedor_id:
                pvs = pp_repo.obtener_proveedores(item['presentacion_id'])
                proveedor_id = pvs[0]['id'] if pvs else None
            items.append({
                "presentacion_id": item['presentacion_id'],
                "cantidad_sugerida": item['cantidad'],
                "proveedor_id": proveedor_id
            })
        lista_id = listas_repo.crear_lista_con_items(
            codigo, datetime.now().isoformat(), session['user']['username'], items, "GENERADA"
        )
        return jsonify({"success": True, "id": lista_id, "codigo": codigo})
    except Exception as e: return jsonify({"error": str(e)}), 400

@app.route('/api/compras/listas/<int:id>/items', methods=['GET'])
@login_required
def api_li_items(id):
    return jsonify([dict(i) for i in listas_repo.obtener_items_lista(id)])

@app.route('/api/compras/listas/<int:id>', methods=['DELETE'])
@login_required
@admin_required
def api_li_del(id):
    if listas_repo.eliminar_lista(id): return jsonify({"success":True})
    return jsonify({"error":"Error al eliminar"}), 400

@app.route('/api/compras/generar_stock_minimo', methods=['POST'])
@login_required
@admin_required
def api_li_stock_min():
    pres = pres_repo.obtener_con_info_producto_filtrado(limite=1000)
    falt = [p for p in pres if p['stock_actual'] < p['stock_minimo']]
    if not falt: return jsonify({"error":"No hay faltantes"}), 404
    cod = f"WEB-MIN-{datetime.now().strftime('%m%d-%H%M')}"
    items = []
    for f in falt:
        pvs = pp_repo.obtener_proveedores(f['id'])
        items.append({
            "presentacion_id": f['id'],
            "cantidad_sugerida": f['stock_minimo'] - f['stock_actual'],
            "proveedor_id": pvs[0]['id'] if pvs else None
        })
    lid = listas_repo.crear_lista_con_items(
        cod, datetime.now().isoformat(), session['user']['username'], items, "GENERADA"
    )
    return jsonify({"success": True, "id": lid, "codigo": cod})

if __name__ == '__main__':
    from waitress import serve
    print("🚀 Servidor RESmil iniciado en http://0.0.0.0:5000")
    print("Presione Ctrl+C para detener.")
    serve(app, host='0.0.0.0', port=5000, threads=4)
