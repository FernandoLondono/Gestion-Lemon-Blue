import sys
from PyQt6.QtCore import Qt, pyqtSignal
import requests
import random
import hashlib
import smtplib
from email.mime.text import MIMEText
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, QLineEdit, 
                             QPushButton, QMessageBox, QLabel, QHBoxLayout,QApplication)
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS,CORREO_REMITENTE, PASSWORD_APP

class VentanaRecuperar(QWidget):
    regresar_login_signal = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Recuperar Contraseña - Lemon Blue")
        self.resize(380, 200)
        self.url_base = CONFIG_URL
        self.headers = CONFIG_HEADERS
        self.configurar_interfaz()

    def regresar_al_login(self):
        try:
            self.regresar_login_signal.emit()
            self.close()
        except Exception as e:
            print(f"Error al regresar al login: {e}")
            self.close()

    
    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        titulo = QLabel("Recuperación de Acceso")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #0277BD;")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_principal.addWidget(titulo)

        instruccion = QLabel("Ingresa tu nombre de usuario para enviarte un código:")
        instruccion.setStyleSheet("color: #555; margin-bottom: 5px;")
        layout_principal.addWidget(instruccion)

        formulario = QFormLayout()
        self.entrada_usuario = QLineEdit()
        self.entrada_usuario.setPlaceholderText("Ejemplo: juan.perez")
        formulario.addRow("Usuario:", self.entrada_usuario)
        layout_principal.addLayout(formulario)
        self.entrada_usuario.returnPressed.connect(self.procesar_recuperacion)

        layout_botones = QHBoxLayout()
        self.btn_enviar = QPushButton("Enviar código al correo")
        self.btn_enviar.setStyleSheet("""
            QPushButton { background-color: #4CAF50; color: white; padding: 10px; font-weight: bold; border-radius: 5px; }
            QPushButton:hover { background-color: #66BB6A; }
        """)
        self.btn_enviar.clicked.connect(self.procesar_recuperacion)

        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setStyleSheet("""
            QPushButton { background-color: #F44336; color: white; padding: 10px; font-weight: bold; border-radius: 5px; }
            QPushButton:hover { background-color: #EF5350; }
        """)
        self.btn_salir.clicked.connect(self.regresar_al_login)

        layout_botones.addWidget(self.btn_enviar)
        layout_botones.addWidget(self.btn_salir)
        layout_principal.addLayout(layout_botones)
        self.setLayout(layout_principal)

    
    def enviar_correo(self, destino, codigo):
        """Envía el correo electrónico usando Gmail"""
        remitente = CORREO_REMITENTE
        # RECUERDA: Aquí va tu "Contraseña de Aplicación" de 16 caracteres de Google
        password_app = PASSWORD_APP 

        msg = MIMEText(f"Hola,\n\nTu clave temporal de acceso es: {codigo}\n\nDebes cambiarla para ingresar.")
        msg['Subject'] = 'Código de Recuperación - Lemon Blue'
        msg['From'] = remitente
        msg['To'] = destino

        try:
            with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
                server.login(remitente, password_app)
                server.sendmail(remitente, destino, msg.as_string())
            return True
        except Exception as e:
            print(f"Error enviando correo: {e}")
            return False

    def procesar_recuperacion(self):
        usuario = self.entrada_usuario.text().strip()

        if not usuario:
            QMessageBox.warning(self, "Campo vacío", "Por favor escribe tu nombre de usuario.")
            return
        self.btn_enviar.setEnabled(False)
        self.btn_enviar.setText("Procesando...")
        QApplication.processEvents() # Fuerza a la interfaz a actualizarse inmediatamente

        try:
            # 1. Verificar si el usuario existe
            url_busqueda = f"{self.url_base}/usuarios?usuario=ilike.{usuario}&select=idUsuario,correo-e,habilitado"           
            respuesta = requests.get(url_busqueda, headers=self.headers)
            respuesta.raise_for_status()
            datos = respuesta.json()

            if not datos:
                QMessageBox.critical(self, "Error", f"Usuario no existe.")
                return
            esta_habilitado = datos[0].get("habilitado", True) # Por defecto True si no existe la columna
            if esta_habilitado is False:
                QMessageBox.warning(
                    self, 
                    "Cuenta Deshabilitada", 
                    "Tu cuenta se encuentra deshabilitada. No es posible generar una nueva contraseña. Contacta al administrador."
                )
                return
            id_user = datos[0].get("idUsuario")
            correo_destino = datos[0].get("correo-e")

            if not correo_destino:
                QMessageBox.warning(self, "Error", "El usuario no tiene un correo registrado.")
                return

            # 2. Generar código aleatorio de 4 cifras
            codigo_aleatorio = str(random.randint(1000, 9999))
            
            # 3. Hashear el código para guardarlo en la DB
            codigo_hash = hashlib.sha256(codigo_aleatorio.encode()).hexdigest()

            # 4. Actualizar Supabase (contrasena y claveTemporal)
            url_update = f"{self.url_base}/usuarios?idUsuario=eq.{id_user}"
            payload = {
                "contrasena": codigo_hash,
                "claveTemporal": True
            }
            resp_update = requests.patch(url_update, headers=self.headers, json=payload)
            
            if resp_update.status_code in [200, 204]:
                # 5. Enviar el correo real
                if self.enviar_correo(correo_destino, codigo_aleatorio):
                    QMessageBox.information(
                        self, "Éxito", 
                        f"Se envió un código temporal al correo registrado"
                    )

                    self.regresar_al_login()
                else:
                    QMessageBox.critical(self, "Error", "Se actualizó la clave pero falló el envío del correo.")
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar la clave en la base de datos.")

        except Exception as e:
            QMessageBox.critical(self, "Error Técnico", f"Error: {str(e)}")