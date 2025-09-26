from flask import Flask, request, jsonify, session, send_from_directory, make_response
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import pyautogui
import os
import secrets
import shutil
import threading
import time
from PIL import Image
import io
import logging
import json
import socket  # Nuevo import para obtener el nombre de host
from utils import verificar_password, ejecutar_comando, esperar_aplicacion, buscar_campo_editable

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["5 per minute"])

# Configurar pausa mínima para pyautogui y desactivar fail-safe
pyautogui.PAUSE = 0.01
pyautogui.FAILSAFE = False

ALLOWED_IPS = ["192.168.1.133", "192.168.1.128"]

# Archivo para persistencia de sesiones
SESSION_FILE = "sessions.json"

def load_sessions():
    try:
        if os.path.exists(SESSION_FILE):
            with open(SESSION_FILE, 'r') as f:
                return json.load(f)
        return {}
    except Exception as e:
        logging.error(f"Error al cargar sesiones: {e}")
        return {}

def save_sessions(sessions):
    try:
        with open(SESSION_FILE, 'w') as f:
            json.dump(sessions, f)
    except Exception as e:
        logging.error(f"Error al guardar sesiones: {e}")

def ejecutar_rapido(func, *args):
    try:
        hilo = threading.Thread(target=func, args=args)
        hilo.daemon = True
        hilo.start()
    except Exception as e:
        logging.error(f"Error al ejecutar función rápida: {e}")

@app.before_request
def verificar_ip():
    # Comentar para pruebas, permite acceso desde cualquier IP
    # if request.remote_addr not in ALLOWED_IPS:
    #     return jsonify({"error": f"Acceso no autorizado (tu IP: {request.remote_addr})"}), 403
    pass

@app.route('/')
def index():
    token = request.cookies.get('auth_token')
    sessions = load_sessions()
    if token and token in sessions:
        return send_from_directory('static', 'index.html')
    return send_from_directory('static', 'login.html')

@app.route("/login", methods=["POST"])
@limiter.limit("50 per minute")
def login():
    try:
        data = request.json
        password = data.get('password')
        if verificar_password(password):
            token = secrets.token_hex(16)
            sessions = load_sessions()
            sessions[token] = True
            save_sessions(sessions)
            response = make_response(jsonify({"status": "Autenticado correctamente", "token": token}))
            response.set_cookie('auth_token', token, max_age=30*24*60*60)
            logging.info(f"Inicio de sesión exitoso desde {request.remote_addr}")
            return response
        return jsonify({"error": "Contraseña incorrecta"}), 401
    except Exception as e:
        logging.error(f"Error en login: {e}")
        return jsonify({"error": "Error interno"}), 500

@app.route("/control", methods=["POST"])
@limiter.limit("1000 per minute")
def control():
    token = request.cookies.get('auth_token')
    sessions = load_sessions()
    if not token or token not in sessions:
        return jsonify({"error": "No autenticado o token inválido"}), 401

    data = request.json
    comando = data.get('comando')

    try:
        if comando == "click":
            ejecutar_rapido(pyautogui.click)
            return jsonify({"status": "Clic ejecutado"})
        elif comando == "doble_click":
            ejecutar_rapido(pyautogui.doubleClick)
            return jsonify({"status": "Doble clic ejecutado"})
        elif comando == "mover_raton":
            x = float(data.get('x', 0))
            y = float(data.get('y', 0))
            screen_width, screen_height = pyautogui.size()
            new_x = max(1, min(int(x * screen_width / 150), screen_width - 1))
            new_y = max(1, min(int(y * screen_height / 150), screen_height - 1))
            ejecutar_rapido(pyautogui.moveTo, new_x, new_y, 0.1)
            return jsonify({"status": f"Raton movido a ({new_x}, {new_y})"})
        elif comando == "escribir":
            texto = data.get('texto', '')
            ejecutar_rapido(pyautogui.typewrite, texto)
            return jsonify({"status": "Texto escrito"})
        elif comando == "apagar":
            ejecutar_rapido(pyautogui.hotkey, "alt", "f4")
            return jsonify({"status": "Ventana cerrada"})
        elif comando == "minimizar":
            ejecutar_rapido(pyautogui.hotkey, "win", "m")
            return jsonify({"status": "Ventanas minimizadas"})
        elif comando == "maximizar":
            ejecutar_rapido(pyautogui.hotkey, "win", "shift", "m")
            return jsonify({"status": "Ventanas maximizadas"})
        elif comando == "boton_windows":
            ejecutar_rapido(pyautogui.press, "win")
            return jsonify({"status": "Botón Windows pulsado"})
        elif comando == "apagar_windows":
            os.system("shutdown /s /t 0")
            return jsonify({"status": "Windows apagado"})
        elif comando == "refrescar_pagina":
            ejecutar_rapido(pyautogui.hotkey, "f5")
            return jsonify({"status": "Página refrescada"})
        elif comando == "pagina_atras":
            ejecutar_rapido(pyautogui.hotkey, "alt", "left")
            return jsonify({"status": "Página atrás"})
        elif comando == "pagina_adelante":
            ejecutar_rapido(pyautogui.hotkey, "alt", "right")
            return jsonify({"status": "Página adelante"})
        elif comando == "abrir_bat":
            bat_path = data.get('bat_path', r"C:\Users\abrah\Desktop\tu_script.bat")
            if os.path.exists(bat_path):
                ejecutar_rapido(os.startfile, bat_path)
                return jsonify({"status": "Script BAT abierto"})
            return jsonify({"error": f"Archivo BAT no encontrado en {bat_path}"}), 400
        elif comando == "abrir_app":
            app_name = data.get('app', '')
            if app_name == "opera":
                app_path = r"C:\Users\abrah\AppData\Local\Programs\Opera GX\opera.exe"
            else:
                app_path = shutil.which(app_name) or f"C:\\Program Files\\{app_name}\\{app_name}.exe"
            if os.path.exists(app_path):
                ejecutar_rapido(os.startfile, app_path)
                return jsonify({"status": f"Aplicación {app_name} abierta"})
            return jsonify({"error": f"Aplicación {app_name} no encontrada"}), 400
        elif comando == "abrir_archivo":
            archivo = data.get('archivo', '')
            if archivo and os.path.exists(archivo):
                ejecutar_rapido(os.startfile, archivo)
                return jsonify({"status": f"Archivo {archivo} abierto"})
            return jsonify({"error": "Archivo no encontrado"}), 400
        elif comando == "terminal":
            comando_terminal = data.get('comando', '')
            if comando_terminal:
                salida, error = ejecutar_comando(comando_terminal)
                return jsonify({"status": "Comando ejecutado", "output": salida, "error": error})
            return jsonify({"error": "Comando vacío"}), 400
        elif comando == "pausar":
            ejecutar_rapido(pyautogui.press, "space")
            return jsonify({"status": "Pausado/Reanudado"})
        elif comando == "pantalla_completa":
            ejecutar_rapido(pyautogui.hotkey, "f")
            return jsonify({"status": "Pantalla completa activada"})
        elif comando == "programar_apagado":
            minutos = data.get('minutos', '0')
            try:
                segundos = int(minutos) * 60
                os.system(f"shutdown /s /t {segundos}")
                return jsonify({"status": f"Apagado programado en {minutos} minutos"})
            except ValueError:
                return jsonify({"error": "Minutos inválidos"}), 400
        elif comando == "cancelar_apagado":
            os.system("shutdown /a")
            return jsonify({"status": "Apagado cancelado"})
        elif comando == "subir_volumen":
            ejecutar_rapido(pyautogui.hotkey, "volumeup")
            return jsonify({"status": "Volumen subido"})
        elif comando == "bajar_volumen":
            ejecutar_rapido(pyautogui.hotkey, "volumedown")
            return jsonify({"status": "Volumen bajado"})
        elif comando == "silenciar":
            ejecutar_rapido(pyautogui.hotkey, "volumemute")
            return jsonify({"status": "Silenciado"})
        elif comando == "siguiente":
            ejecutar_rapido(pyautogui.hotkey, "ctrl", "right")
            return jsonify({"status": "Siguiente episodio"})
        elif comando == "anterior":
            ejecutar_rapido(pyautogui.hotkey, "ctrl", "left")
            return jsonify({"status": "Episodio anterior"})
        elif comando == "scroll_arriba":
            ejecutar_rapido(pyautogui.scroll, 10)
            return jsonify({"status": "Scroll hacia arriba"})
        elif comando == "scroll_abajo":
            ejecutar_rapido(pyautogui.scroll, -10)
            return jsonify({"status": "Scroll hacia abajo"})
        elif comando == "alt_tab":
            ejecutar_rapido(pyautogui.hotkey, "alt", "tab")
            return jsonify({"status": "Alt+Tab ejecutado"})
        elif comando == "ctrl_c":
            ejecutar_rapido(pyautogui.hotkey, "ctrl", "c")
            return jsonify({"status": "Ctrl+C ejecutado"})
        elif comando == "ctrl_v":
            ejecutar_rapido(pyautogui.hotkey, "ctrl", "v")
            return jsonify({"status": "Ctrl+V ejecutado"})
        elif comando == "saltar_10s":
            ejecutar_rapido(pyautogui.hotkey, "right")
            return jsonify({"status": "Saltado 10 segundos adelante"})
        elif comando == "retroceder_10s":
            ejecutar_rapido(pyautogui.hotkey, "left")
            return jsonify({"status": "Retrocedido 10 segundos"})
        elif comando == "subir_brillo":
            ejecutar_rapido(pyautogui.hotkey, "fn", "f6")
            return jsonify({"status": "Brillo subido"})
        elif comando == "bajar_brillo":
            ejecutar_rapido(pyautogui.hotkey, "fn", "f5")
            return jsonify({"status": "Brillo bajado"})
        elif comando == "modo_cine":
            stremio_path = r"C:\Users\abrah\AppData\Local\Programs\LNV\Stremio-4\stremio.exe"
            if os.path.exists(stremio_path):
                ejecutar_rapido(os.startfile, stremio_path)
                if esperar_aplicacion("stremio.exe"):
                    ejecutar_rapido(pyautogui.hotkey, "f")
                    for _ in range(5):
                        ejecutar_rapido(pyautogui.hotkey, "volumedown")
                return jsonify({"status": "Modo Cine activado (volumen bajo)"})
            return jsonify({"error": "Stremio no encontrado"}), 400
        elif comando == "captura_pantalla":
            screenshot = pyautogui.screenshot()
            img_byte_arr = io.BytesIO()
            screenshot.save(img_byte_arr, format='PNG')
            img_byte_arr = img_byte_arr.getvalue()
            return app.response_class(response=img_byte_arr, status=200, mimetype='image/png')
        elif comando == "refrescar_video":
            ejecutar_rapido(pyautogui.hotkey, "f5")
            return jsonify({"status": "Video refrescado"})
        elif comando == "escape":
            ejecutar_rapido(pyautogui.press, "esc")
            return jsonify({"status": "Escape pulsado"})
        elif comando == "intro":
            ejecutar_rapido(pyautogui.press, "enter")
            return jsonify({"status": "Intro pulsado"})
        elif comando == "borrar":
            ejecutar_rapido(pyautogui.press, "backspace")
            return jsonify({"status": "Borrar pulsado"})
        elif comando == "inicio":
            ejecutar_rapido(pyautogui.press, "home")
            return jsonify({"status": "Inicio pulsado (saltar intro)"})
        elif comando == "buscar_campo_editable":
            if buscar_campo_editable():
                return jsonify({"status": "Campo editable encontrado y clickeado"})
            return jsonify({"error": "No se encontró campo editable"}), 400

        return jsonify({"error": "Comando no reconocido"}), 400

    except Exception as e:
        logging.error(f"Error en control: {e}")
        return jsonify({"error": f"Error en pyautogui: {str(e)}"}), 500

if __name__ == "__main__":
    # Obtener y mostrar el nombre de host
    hostname = socket.gethostname()
    logging.info(f"Servidor iniciado. Nombre de host: {hostname}")
    logging.info(f"Accede desde: http://{hostname}:5000 o http://localhost:5000")
    app.run(host="0.0.0.0", port=5000, debug=False)