import os
import bcrypt
import psutil
import subprocess
import time
import pyautogui
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Hash de la contraseña (ajústalo a tu contraseña deseada)
PASSWORD_HASH = bcrypt.hashpw("despelucado1.".encode(), bcrypt.gensalt()).decode()

def verificar_password(password):
    """Verifica si la contraseña ingresada coincide con el hash almacenado."""
    try:
        return bcrypt.checkpw(password.encode(), PASSWORD_HASH.encode())
    except Exception as e:
        logging.error(f"Error al verificar contraseña: {e}")
        return False

def ejecutar_comando(comando):
    """Ejecuta un comando en la terminal y devuelve el resultado."""
    try:
        result = subprocess.run(comando, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        return result.stdout.strip(), result.stderr.strip()
    except Exception as e:
        logging.error(f"Error al ejecutar comando: {e}")
        return "", str(e)

def esperar_aplicacion(nombre, timeout=5):
    """Espera a que una aplicación específica se ejecute (hasta timeout segundos)."""
    try:
        for _ in range(timeout):
            if any(nombre in p.name().lower() for p in psutil.process_iter(['name'])):
                return True
            time.sleep(1)
        return False
    except Exception as e:
        logging.error(f"Error al esperar aplicación: {e}")
        return False

def buscar_campo_editable():
    """Busca un campo editable en la pantalla, evitando la barra de tareas."""
    try:
        screen_width, screen_height = pyautogui.size()
        areas = [
            (screen_width // 4, screen_height // 4, screen_width // 2, screen_height // 2),
            (0, 0, screen_width, int(screen_height * 0.2)),
        ]
        for area in areas:
            x, y = area[0] + area[2] // 2, area[1] + area[3] // 2
            if y > screen_height - 50:
                continue
            pyautogui.moveTo(x, y)
            pyautogui.click()
            time.sleep(0.5)
            if pyautogui.position() != (x, y):
                return True
        return False
    except Exception as e:
        logging.error(f"Error al buscar campo editable: {e}")
        return False