import sys
import requests
import hashlib
import sqlite3
import uuid 
from datetime import date, datetime
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QFormLayout, QLineEdit, QPushButton, QMessageBox, QLabel)

from modulos.dataBaseManager import LocalDB
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

class RegistroUsuario(QWidget):
    cerrar_registro_signal = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.db_manager = LocalDB() # Instancia de herramientas
        
        self.setWindowTitle("Registro Lemon Blue")
        self.resize(400, 400)
        self.url = f"{CONFIG_URL}/usuarios"
        self.headers = {str(k): str(v) for k, v in CONFIG_HEADERS.items()}
        
        self.configurar_interfaz()

    # --- MÉTODOS DE GESTIÓN DE DATOS (ESPECÍFICOS DE REGISTRO) ---

    def usuario_existe_local(self, usuario):
        """Verifica en SQLite local si el nombre de usuario ya está registrado."""
        try:
            conn = self.db_manager.conectar()
            cursor = conn.cursor()
            # Buscamos si hay al menos un registro con ese usuario (insensible a mayúsculas/minúsculas)
            cursor.execute("SELECT 1 FROM usuarios WHERE LOWER(usuario) = LOWER(?)", (usuario,))
            existe = cursor.fetchone() is not None
            conn.close()
            return existe
        except Exception as e:
            print(f"Error comprobando usuario local: {e}")
            return True # Retornamos True por seguridad para evitar duplicados si hay un error

    def upsert_usuario_local(self, d, sincronizado=0):
        """Consulta SQL manejada directamente por el módulo de registro."""
        try:
            conn = self.db_manager.conectar()
            cursor = conn.cursor()
            query = """
                INSERT OR REPLACE INTO usuarios (
                    idUsuario, creado, nombre, apellidos, usuario, contrasena, correo_e, 
                    rol, habilitado, intentosFallidos, sincronizado, fechaUltimaActualizacion
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            cursor.execute(query, (
                d.get('idUsuario'),
                d.get('creado'), d.get('nombre'), d.get('apellidos'), 
                d.get('usuario'), d.get('contrasena'), d.get('correo-e'), 
                d.get('rol', 'operativo1'), 
                1 if d.get('habilitado') else 0,
                d.get('intentosFallidos', 0), 
                sincronizado, datetime.now().isoformat()
            ))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Error local en registro: {e}")
            return False

    
    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        
        titulo = QLabel("Formulario de Registro")
        titulo.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #333;")
        layout_principal.addWidget(titulo)
        
        formulario = QFormLayout()
        self.entrada_nombre = QLineEdit()
        self.entrada_apellidos = QLineEdit()
        self.entrada_usuario = QLineEdit()
        
        self.entrada_contrasena = QLineEdit()
        self.entrada_contrasena.setEchoMode(QLineEdit.EchoMode.Password)

        self.entrada_repetir_contrasena = QLineEdit()
        self.entrada_repetir_contrasena.setEchoMode(QLineEdit.EchoMode.Password)
        self.entrada_repetir_contrasena.setPlaceholderText("Confirme su contraseña") 
        
        self.entrada_correo = QLineEdit()

        formulario.addRow("Nombre:", self.entrada_nombre)
        formulario.addRow("Apellidos:", self.entrada_apellidos)
        formulario.addRow("Usuario (Único):", self.entrada_usuario)
        formulario.addRow("Contraseña:", self.entrada_contrasena)
        formulario.addRow("Repetir Contraseña:", self.entrada_repetir_contrasena)
        formulario.addRow("Correo Electrónico:", self.entrada_correo)
        
        layout_principal.addLayout(formulario)
        
        layout_botones = QHBoxLayout() 
        
        self.btn_guardar = QPushButton("Guardar")
        self.btn_guardar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #66BB6A; /* Verde más claro */
            }        
        """)
        self.btn_guardar.clicked.connect(self.guardar_usuario)
        
        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setStyleSheet("""
            QPushButton {
                background-color: #F44336; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #EF5350; /* Rojo más claro */
            }
        """)
        self.btn_salir.clicked.connect(self.regresar_al_login) 
        
        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_salir)
        
        layout_principal.addLayout(layout_botones)
        self.setLayout(layout_principal)

    def encriptar_password(self, password):
        """Convierte la contraseña plana en un hash SHA-256."""
        return hashlib.sha256(password.encode()).hexdigest()

    def usuario_existe(self, usuario):
        """Verifica en Supabase si el nombre de usuario ya está registrado."""
        try:
            url_verificar = f"{self.url}?usuario=ilike.{usuario}&select=usuario"
            respuesta = requests.get(url_verificar, headers=self.headers)
            if respuesta.status_code == 200:
                # Si la lista tiene elementos, el usuario existe
                return len(respuesta.json()) > 0
            return False
        except:
            return False

    def guardar_usuario(self):
        nombre = self.entrada_nombre.text().strip()
        apellidos = self.entrada_apellidos.text().strip()
        usuario = self.entrada_usuario.text().strip()
        contrasena_plana = self.entrada_contrasena.text().strip()
        repetir_contrasena = self.entrada_repetir_contrasena.text().strip()
        correo = self.entrada_correo.text().strip()
        
        # 1. Verificación de campos vacíos
        if not all([nombre, apellidos, usuario, contrasena_plana, correo]):
            QMessageBox.warning(self, "Error", "Por favor ingrese todos los campos.")
            return
        
        if contrasena_plana != repetir_contrasena:
            QMessageBox.warning(self, "Error de Validación", "Las contraseñas no coinciden. Por favor verifique.")
            return

        # 2. Verificación de longitud de contraseña
        if len(contrasena_plana) < 4:
            QMessageBox.warning(self, "Seguridad", "La contraseña debe tener mínimo 4 caracteres.")
            return
        
        if self.usuario_existe_local(usuario):
            QMessageBox.critical(self, "Error", f"El usuario '{usuario}' ya existe. Por favor elija otro.")
            return
            
        # 3. Encriptación de contraseña y preparación de datos
        password_segura = self.encriptar_password(contrasena_plana)
        nuevo_id = str(uuid.uuid4())
        es_superadmin = (usuario.lower() == "superadmin")
        datos = {
            "idUsuario": nuevo_id,
            "creado": date.today().isoformat(),
            "nombre": nombre,
            "apellidos": apellidos,
            "usuario": usuario,
            "contrasena": password_segura,
            "correo-e": correo,
            "rol": "administrador" if es_superadmin else "operativo1", # Asigna el rol correcto
            "habilitado": True if es_superadmin else False,            # El superadmin nace habilitado
            "intentosFallidos": 0
        }

        # ==============================================================
        # PASO 4: SIEMPRE GUARDAR LOCALMENTE PRIMERO (Offline-First)
        # ==============================================================
        exito_local = self.upsert_usuario_local(datos, sincronizado=0)
        
        if not exito_local:
            QMessageBox.critical(self, "Error Local", "No se pudo guardar en la base de datos del equipo. Revise si el usuario ya existe localmente.")
            return

        # ==============================================================
        # PASO 5: INTENTAR SINCRONIZAR CON LA NUBE
        # ==============================================================
        try:
            # Primero verificamos si el usuario ya existe en Supabase
            if self.usuario_existe(usuario):
                QMessageBox.critical(self, "Error de Nube", f"El usuario '{usuario}' ya existe en la nube. Cambie el nombre y vuelva a guardar.")
                return

            # Intentamos enviar a Supabase
            respuesta = requests.post(self.url, headers=self.headers, json=datos, timeout=3)
            
            if respuesta.status_code == 201:
                # Éxito en la nube -> Actualizamos SQLite a Sincronizado (1)
                self.upsert_usuario_local(datos, sincronizado=1)
                QMessageBox.information(self, "Éxito", "¡Usuario registrado localmente y sincronizado en la nube!")
                self.limpiar_formulario()
            else:
                QMessageBox.warning(self, "Aviso API", f"Guardado localmente, pero la nube lo rechazó: {respuesta.text}")
                self.limpiar_formulario()

        except (requests.ConnectionError, requests.Timeout):
            # NO HAY INTERNET -> Como ya lo guardamos en el Paso 4, solo avisamos
            QMessageBox.warning(self, "Modo Offline", 
                "No hay internet. El registro quedó guardado en este equipo y se sincronizará cuando haya conexión.")
            self.limpiar_formulario()

        except Exception as e:
            QMessageBox.critical(self, "Error Inesperado", f"Ocurrió un problema de red: {str(e)}")
            
    def regresar_al_login(self):
        try:
            self.cerrar_registro_signal.emit()
            self.close()
        except ImportError:
            # Si el archivo tiene otro nombre (ej. VentanaLogin.py), cámbialo arriba
            QMessageBox.critical(self, "Error", "No se encontró el archivo login.py")
            self.close()        
    
    
    def limpiar_formulario(self):
        self.entrada_nombre.clear()
        self.entrada_apellidos.clear()
        self.entrada_usuario.clear()
        self.entrada_contrasena.clear()
        self.entrada_repetir_contrasena.clear()
        self.entrada_correo.clear()
        self.entrada_nombre.setFocus() 

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = RegistroUsuario()
    ventana.show()
    sys.exit(app.exec())