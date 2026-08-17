from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QLabel, QHBoxLayout)

from modulos.coordinador import CoordinadorSistema

import sys
import os
import platform
import requests
import hashlib  
import sqlite3  
from requests.exceptions import ConnectionError, Timeout 
import subprocess
from datetime import datetime, timedelta, timezone

# Ajuste de rutas para importar desde la carpeta raíz
if getattr(sys, 'frozen', False):
     ruta_raiz = os.path.dirname(sys.executable)
else:
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

from modulos.sincronizacion import sincronizar_nube_local
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QLabel, QHBoxLayout)
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
from modulos.recuperarContraseña import VentanaRecuperar
from modulos.cambioClave import VentanaCambioClave
from modulos.registroUsuario import RegistroUsuario 


# NOTA: No importamos VentanaPrincipal aquí arriba para evitar el error de importación circular.
# Lo haremos dentro de procesar_login_final.


class VentanaLogin(QWidget):
    # Definimos la señal que "gritará" cuando el login sea correcto
    # Pasará el diccionario del usuario y un booleano (es_offline)
    login_exitoso = pyqtSignal(dict, bool)
    abrir_registro_signal = pyqtSignal() 
    abrir_recuperacion_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Gestión Lemon Blue")
        self.setFixedSize(380, 280)

        # Inicializamos el coordinador
        self.coordinador = CoordinadorSistema()
        
        # Usamos el coordinador para registrar el equipo
        self.coordinador.registrar_dispositivo()
        
        self.url_base = self.coordinador.url_base
        self.headers = self.coordinador.headers
        self.ruta_bd_local = self.coordinador.ruta_bd_local
        
        self.configurar_interfaz()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")


    
    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        
        # Título Estético
        titulo = QLabel("Bienvenido al Sistema")
        titulo.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 10px; color: #0277BD;")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_principal.addWidget(titulo)

        # Formulario
        formulario = QFormLayout()
        self.entrada_usuario = QLineEdit()
        self.entrada_usuario.setPlaceholderText("Nombre de usuario")
        
        self.entrada_contrasena = QLineEdit()
        self.entrada_contrasena.setPlaceholderText("Tu contraseña")
        self.entrada_contrasena.setEchoMode(QLineEdit.EchoMode.Password) 

        self.entrada_contrasena.returnPressed.connect(self.intentar_login)

        formulario.addRow("Usuario:", self.entrada_usuario)
        formulario.addRow("Contraseña:", self.entrada_contrasena)
        layout_principal.addLayout(formulario)

        # --- BOTONES DE ACCIÓN ---
        layout_botones = QHBoxLayout()
        
        self.btn_ingresar = QPushButton("Ingresar")
        self.btn_ingresar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #66BB6A; }
        """)
        self.btn_ingresar.clicked.connect(self.intentar_login)

        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setStyleSheet("""
            QPushButton {
                background-color: #F44336; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #EF5350; }
        """)
        self.btn_salir.clicked.connect(self.close)

        layout_botones.addWidget(self.btn_ingresar)
        layout_botones.addWidget(self.btn_salir)
        layout_principal.addLayout(layout_botones)

        # --- ENLACES ---
        layout_enlaces = QVBoxLayout()
        layout_enlaces.setSpacing(5)
        layout_enlaces.setContentsMargins(0, 10, 0, 0)

        self.lbl_registrar = QPushButton("Regístrarse")
        self.lbl_registrar.setStyleSheet("""
            QPushButton { color: #0277BD; text-decoration: underline; border: none; background: none; }
            QPushButton:hover { color: #29B6F6; }
        """)
        self.lbl_registrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_registrar.clicked.connect(self.abrir_registro)

        self.lbl_recuperar = QPushButton("Olvidé mi contraseña")
        self.lbl_recuperar.setStyleSheet("""
            QPushButton { color: #0277BD; text-decoration: underline; border: none; background: none; font-size: 11px; }
            QPushButton:hover { color: #29B6F6; }
        """)    
        self.lbl_recuperar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_recuperar.clicked.connect(self.ir_a_recuperar)

        layout_enlaces.addWidget(self.lbl_registrar)
        layout_enlaces.addWidget(self.lbl_recuperar)
        layout_principal.addLayout(layout_enlaces)

        self.setLayout(layout_principal)

    def abrir_registro(self):
        self.abrir_registro_signal.emit()

    def ir_a_recuperar(self):
        self.abrir_recuperacion_signal.emit()
        self.close()

    """def recuperar_password(self):
        self.ventana_recu = VentanaRecuperar()
        self.ventana_recu.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.close()
        self.ventana_recu.show()"""

    def intentar_login(self):
        usuario_escrito = self.entrada_usuario.text().strip()
        contrasena_plana = self.entrada_contrasena.text().strip()

        if not usuario_escrito or not contrasena_plana:
            QMessageBox.warning(self, "Error", "Por favor llena todos los campos.")
            return
        
        self.btn_ingresar.setEnabled(False)
        self.btn_ingresar.setText("Procesando...")
        QApplication.processEvents() 

        password_encriptada = hashlib.sha256(contrasena_plana.encode()).hexdigest()

        try:
            # 1. INTENTAMOS LA NUBE
            url_busqueda = f"{self.url_base}/usuarios?usuario=ilike.{usuario_escrito}"
            respuesta = requests.get(url_busqueda, headers=self.headers, timeout=3)
            respuesta.raise_for_status()
            usuarios = respuesta.json()

            if not usuarios:
                QMessageBox.critical(self, "Acceso Denegado", "Combinacion usuario y contraseña incorrecta.")
                self.restaurar_boton_login()
                return

            user = usuarios[0]
            self.procesar_login_final(user, password_encriptada, es_offline=False)

        except (ConnectionError, Timeout):
            # 2. SI FALLA EL INTERNET, VAMOS A LA BASE DE DATOS LOCAL
            print("Sin internet detectado, intentando login local...")
            self.login_local(usuario_escrito, password_encriptada)

        except Exception as e:
            QMessageBox.critical(self, "Error Técnico", f"Ocurrió un error en la nube: {str(e)}")
            self.restaurar_boton_login()

    def login_local(self, usuario_escrito, password_encriptada):
        try:
            conexion = sqlite3.connect(self.ruta_bd_local)
            conexion.row_factory = sqlite3.Row 
            cursor = conexion.cursor()
            
            cursor.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario_escrito,))
            usuario_db = cursor.fetchone()
            conexion.close()

            if not usuario_db:
                QMessageBox.critical(self, "Acceso Denegado", "Usuario no encontrado en la base de datos local.")
                self.restaurar_boton_login()
                return

            user = dict(usuario_db)
            self.procesar_login_final(user, password_encriptada, es_offline=True)

        except Exception as e:
            QMessageBox.critical(self, "Error Local", f"Error al intentar leer la base de datos local: {str(e)}")
            self.restaurar_boton_login()

    
           
    def procesar_login_final(self, user, password_encriptada, es_offline):
        # 1. Verificar bloqueo por tiempo usando el coordinador
        bloqueado, mensaje = self.coordinador.verificar_bloqueo(user)
        if bloqueado:
            QMessageBox.critical(self, "Acceso Restringido", mensaje)
            self.restaurar_boton_login()
            return

        # 2. Validar contraseña
        if user.get("contrasena") == password_encriptada:
            es_superadmin = (user.get("usuario") == "superadmin")
            
            if es_superadmin:
                self.coordinador.autorizar_dispositivo_actual()
            else:
                if not self.coordinador.dispositivo_esta_autorizado():
                    QMessageBox.critical(self, "Equipo no autorizado", "Este equipo no está autorizado.")
                    self.restaurar_boton_login()
                    return

            # Limpiar bloqueos y actualizar sesión
            id_u = user.get("idUsuario") or user.get("idusuario")
            self.coordinador.limpiar_seguridad_exitosa(id_u)

            if not es_offline: 
                self.coordinador.verificar_y_asignar_rangos()

            # --- LA MAGIA ESTÁ AQUÍ ---
            # En lugar de abrir la ventana, le pasamos la "pelota" al main.py
            self.login_exitoso.emit(user, es_offline)

        else:
            # Manejar intento fallido usando el coordinador
            bloqueado, mensaje, conteo = self.coordinador.manejar_intento_fallido(user)
            if bloqueado:
                QMessageBox.critical(self, "Bloqueo", mensaje)
            else:
                QMessageBox.warning(self, "Error", mensaje)
                
            self.restaurar_boton_login()

    def restaurar_boton_login(self):
        self.btn_ingresar.setEnabled(True)
        self.btn_ingresar.setText("Ingresar")
        self.entrada_contrasena.clear()

    
    
if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        from modulos.sincronizacion import sincronizar_nube_local
        print("Sincronizando datos de inicio...")
        sincronizar_nube_local()
    except Exception as e:
        print(f"No se pudo sincronizar al iniciar: {e}")
    ventana_login = VentanaLogin()
    ventana_login.show()
    sys.exit(app.exec())