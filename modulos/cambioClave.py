import sys
import requests
import hashlib
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, QLineEdit, 
                             QPushButton, QMessageBox, QLabel, QHBoxLayout)
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

class VentanaCambioClave(QWidget):
    regresar_login_signal = pyqtSignal()
    def __init__(self, id_usuario, nombre_usuario):
        super().__init__()
        # Guardamos los datos del usuario
        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        
        self.setWindowTitle("Definir Nueva Contraseña - Lemon Blue")
        self.resize(400, 250)

        self.url_base = CONFIG_URL
        self.headers = CONFIG_HEADERS

        self.configurar_interfaz()

    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        
        # Título y datos del usuario
        titulo = QLabel("Actualización de Seguridad")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; color: #0277BD;")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        info_usuario = QLabel(f"Usuario: {self.nombre_usuario}")
        info_usuario.setStyleSheet("font-size: 14px; font-weight: bold; color: #555; margin-bottom: 10px;")
        info_usuario.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout_principal.addWidget(titulo)
        layout_principal.addWidget(info_usuario)

        # Formulario de contraseñas
        formulario = QFormLayout()
        
        self.entrada_nueva = QLineEdit()
        self.entrada_nueva.setPlaceholderText("Mínimo 4 caracteres")
        self.entrada_nueva.setEchoMode(QLineEdit.EchoMode.Password)
        
        self.entrada_repetir = QLineEdit()
        self.entrada_repetir.setPlaceholderText("Repita la nueva contraseña")
        self.entrada_repetir.setEchoMode(QLineEdit.EchoMode.Password)

        formulario.addRow("Nueva Contraseña:", self.entrada_nueva)
        formulario.addRow("Repetir Contraseña:", self.entrada_repetir)
        layout_principal.addLayout(formulario)

        # --- BOTONES ---
        layout_botones = QHBoxLayout()
        
        # Botón Guardar (Verde)
        self.btn_guardar = QPushButton("Guardar")
        self.btn_guardar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
        """)
        self.btn_guardar.clicked.connect(self.guardar_nueva_password)

        # Botón Salir 
        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setStyleSheet("""
            QPushButton {
                background-color: #F44336; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #EF5350;
            }
        """)
        #self.btn_salir.clicked.connect(self.close)
        self.btn_salir.clicked.connect(self.regresar_al_login)
        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_salir)
        layout_principal.addLayout(layout_botones)

        self.setLayout(layout_principal)

    def guardar_nueva_password(self):
        clave = self.entrada_nueva.text().strip()
        repetir = self.entrada_repetir.text().strip()

        # 1. Validaciones
        if len(clave) < 4:
            QMessageBox.warning(self, "Error", "La contraseña debe tener al menos 4 caracteres.")
            return

        if clave != repetir:
            QMessageBox.warning(self, "Error", "Las contraseñas no coinciden.")
            return

        # 2. Encriptar con SHA-256
        password_encriptada = hashlib.sha256(clave.encode()).hexdigest()

        try:
            # 3. Petición PATCH a Supabase
            url_update = f"{self.url_base}/usuarios?idUsuario=eq.{self.id_usuario}"
            
            datos_actualizar = {
                "contrasena": password_encriptada,
                "claveTemporal": False # Ya no es temporal
            }
            
            respuesta = requests.patch(url_update, headers=self.headers, json=datos_actualizar)
            
            if respuesta.status_code in [200, 204]:
                QMessageBox.information(self, "Éxito", "Contraseña actualizada correctamente.\nAhora puede ingresar con su nueva clave.")
                self.regresar_al_login()
                #self.close() # Cierra la ventana tras el éxito
            else:
                QMessageBox.critical(self, "Error API", f"No se pudo actualizar: {respuesta.text}")
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Ocurrió un problema de conexión:\n{e}")

    def regresar_al_login(self):
        try:
            self.regresar_login_signal.emit()
            self.close()
        except Exception as e:
            print(f"Error al regresar al login: {e}")
            self.close()

# Bloque para probar la ventana por separado
if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    # Ejemplo con ID 1 y nombre Prueba
    ventana = VentanaCambioClave(1, "Usuario de Prueba")
    ventana.show()
    sys.exit(app.exec())