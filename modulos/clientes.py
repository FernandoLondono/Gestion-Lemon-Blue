import sys
import os
import sqlite3
import requests
import re
from datetime import datetime, timezone
from PyQt6.QtWidgets import (QLabel, QHBoxLayout, QWidget, QVBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView)
from PyQt6.QtGui import QIntValidator
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtCore import QEvent, Qt, pyqtSignal
import uuid
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS


if getattr(sys, 'frozen', False):
     ruta_raiz = os.path.dirname(sys.executable)
else:
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class PestañaClientes(QWidget):
    cliente_actualizado = pyqtSignal()
    
    def __init__(self, id_usuario, nombre_usuario):
        super().__init__()

        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        
        # 1. URL y Headers originales
        self.url = f"{CONFIG_URL}/clientes"
        self.headers = {str(k): str(v) for k, v in CONFIG_HEADERS.items()}
        self.ruta_bd_local = os.path.join(ruta_raiz, "lemon_blue.db")
        
        self.cliente_en_edicion = None
        self.configurar_interfaz()
        
        # Al iniciar, cargamos desde el PC (SQLite)
        self.cargar_clientes()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        
        # --- 1. SECCIÓN DE FORMULARIO ---
        formulario = QFormLayout()

        self.entrada_nombre = QLineEdit()
        self.entrada_cedula = QLineEdit()
        self.entrada_celular = QLineEdit()

        self.entrada_cedula.setPlaceholderText("Digite cédula para buscar o registrar...")
        validador_numerico = QIntValidator()
        self.entrada_cedula.setValidator(validador_numerico)
        self.entrada_cedula.textChanged.connect(self.filtrar_tabla)

        

        

        formulario.addRow("Número Identificación:", self.entrada_cedula)
        formulario.addRow("Nombre del Cliente:", self.entrada_nombre)
        formulario.addRow("Número Celular (Whatsapp):", self.entrada_celular)
        
        self.entrada_celular.setPlaceholderText("Ej: 3101234567")
        self.entrada_celular.setValidator(QIntValidator()) 
        self.entrada_celular.setMaxLength(10)

        # --- BOTONES (Tus estilos originales) ---
        layout_botones = QHBoxLayout()
        
        self.btn_guardar = QPushButton("Guardar Cliente")
        self.btn_guardar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #66BB6A; }
        """)
        self.btn_guardar.clicked.connect(self.guardar_en_supabase)

        self.btn_cancelar = QPushButton("Cancelar Edición")
        self.btn_cancelar.setStyleSheet("""
            QPushButton {
                background-color: #757575; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #9E9E9E; }
        """)
        self.btn_cancelar.hide() 
        self.btn_cancelar.clicked.connect(self.limpiar_formulario)

        self.btn_eliminar = QPushButton("Eliminar Cliente")
        self.btn_eliminar.setStyleSheet("""
            QPushButton { background-color: #F44336; color: white; padding: 10px; font-weight: bold; border-radius: 5px; }
            QPushButton:hover { background-color: #D32F2F; }
        """)
        self.btn_eliminar.hide()
        self.btn_eliminar.clicked.connect(self.eliminar_cliente)

        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_cancelar)
        layout_botones.addWidget(self.btn_eliminar)

        # --- 2. TABLA (3 columnas originales + 1 para estado de nube) ---
        self.tabla_clientes = QTableWidget()
        self.tabla_clientes.setColumnCount(4) 
        self.tabla_clientes.setHorizontalHeaderLabels(["Sinc", "Cédula", "Nombre", "Celular"])
        self.tabla_clientes.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_clientes.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

        self.tabla_clientes.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_clientes.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla_clientes.cellDoubleClicked.connect(self.cargar_datos_en_campos)

        layout_principal.addLayout(formulario)
        layout_principal.addLayout(layout_botones)
        layout_principal.addWidget(self.tabla_clientes)

        self.setLayout(layout_principal)

    def guardar_en_supabase(self):
        """Implementación Local First: SQLite primero, luego Supabase"""
        nombre = self.entrada_nombre.text().strip()
        numeroCedula = self.entrada_cedula.text().strip()
        numeroCelular = self.entrada_celular.text().strip()

        if not nombre or not numeroCedula:
            QMessageBox.warning(self, "Error", "El nombre y la cédula son obligatorios.")
            return
        
        if numeroCelular and not self.validar_formato_celular(numeroCelular):
            QMessageBox.warning(self, "Celular Inválido", "Por favor digite un número de celular válido.")
            return

        # --- NUEVO: Generar el UUID ---
        import uuid # Lo puedes dejar aquí o ponerlo al inicio del archivo
        id_cliente_uuid = str(uuid.uuid4())

        ahora_estandar = self.obtener_fecha_utc_estandar()
        # Diccionarios preparados
        datos_local = {
            "nombre": nombre,
            "numeroCedula": numeroCedula,
            "numeroCelular": numeroCelular,
            "creadoPor": self.id_usuario,
            "fechaUltimaActualizacion": ahora_estandar
        }

        datos_nube = {
            "nombre": nombre,
            "numeroCedula": int(numeroCedula),
            "numeroCelular": int(numeroCelular) if numeroCelular else None,
            "creadoPor": self.id_usuario,
            "fechaUltimaActualizacion": ahora_estandar
        }

        # --- NUEVO: Agregar UUID solo si es un cliente nuevo ---
        # Si NO estamos editando, le pasamos el UUID a Supabase.
        # IMPORTANTE: Cambia "idCliente" por el nombre real de tu columna primaria en Supabase si se llama diferente (ej. "id").
        if not self.cliente_en_edicion:
            datos_nube["idCliente"] = id_cliente_uuid 

        # --- 1. GUARDAR EN LOCAL (SQLite) ---
        try:
            conexion = sqlite3.connect(self.ruta_bd_local)
            cursor = conexion.cursor()
            
            if self.cliente_en_edicion:
                cursor.execute("""
                    UPDATE clientes SET nombre=?, numeroCelular=?, fechaUltimaActualizacion=?, sincronizado=0 
                    WHERE numeroCedula=?
                """, (nombre, numeroCelular, datos_local["fechaUltimaActualizacion"], self.cliente_en_edicion))
                mensaje_final = "Cliente actualizado localmente."
            else:
                # Verificar duplicado local
                cursor.execute("SELECT numeroCedula FROM clientes WHERE numeroCedula = ?", (numeroCedula,))
                if cursor.fetchone():
                    QMessageBox.warning(self, "Error", "Esta cédula ya existe en la base de datos.")
                    conexion.close()
                    return
                
                # --- NUEVO: Insertar el UUID en lugar de f"LOC-{numeroCedula}" ---
                cursor.execute("""
                    INSERT INTO clientes (idCliente, nombre, numeroCedula, numeroCelular, fechaUltimaActualizacion, sincronizado,creadoPor)
                    VALUES (?, ?, ?, ?, ?, 0,?)
                """, (id_cliente_uuid, nombre, numeroCedula, numeroCelular, datos_local["fechaUltimaActualizacion"],self.id_usuario))
                mensaje_final = "Cliente guardado localmente."
            
            conexion.commit()
            conexion.close()
        except Exception as e:
            QMessageBox.critical(self, "Error Local", f"Error en BD local: {e}")
            return
        self.cliente_actualizado.emit()
        
        # --- 2. INTENTAR NUBE (Supabase) ---
        try:
            if self.cliente_en_edicion:
                url_api = f"{self.url}?numeroCedula=eq.{self.cliente_en_edicion}"
                res = requests.patch(url_api, headers=self.headers, json=datos_nube, timeout=5)
            else:
                res = requests.post(self.url, headers=self.headers, json=datos_nube, timeout=5)

            # Para depuración: imprime el error real en la consola
            print(f"Status Code: {res.status_code}")
            print(f"Respuesta Nube: {res.text}")

            if res.status_code in [200, 201, 204]:
                conexion = sqlite3.connect(self.ruta_bd_local)
                conexion.execute("UPDATE clientes SET sincronizado=1 WHERE numeroCedula=?", (numeroCedula,))
                conexion.commit()
                conexion.close()
                QMessageBox.information(self, "Éxito", "¡Datos sincronizados con la nube!")
            else:
                # Aquí capturamos errores de la base de datos (columnas mal escritas, etc.)
                QMessageBox.warning(self, "Error de Servidor", f"La nube rechazó los datos:\n{res.text}")

        except requests.exceptions.ConnectionError:
            QMessageBox.warning(self, "Sin Internet", "No se pudo contactar al servidor. Se guardó localmente.")
        except Exception as e:
            # Esto te dirá si el error es de tu código Python
            QMessageBox.critical(self, "Error de Código", f"Ocurrió un error inesperado: {str(e)}")
        self.cargar_clientes()
        self.limpiar_formulario()
        
    def cargar_clientes(self):
        """Lee de la base de datos local para que siempre haya datos (con o sin internet)"""
        try:
            conexion = sqlite3.connect(self.ruta_bd_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT sincronizado, numeroCedula, nombre, numeroCelular FROM clientes ORDER BY creado DESC")
            filas = cursor.fetchall()
            conexion.close()

            self.tabla_clientes.setRowCount(0)
            for i, cliente in enumerate(filas):
                self.tabla_clientes.insertRow(i)
                
                # Icono de nube o check según sincronización
                estado = "✅" if cliente[0] == 1 else "☁️"
                
                self.tabla_clientes.setItem(i, 0, QTableWidgetItem(estado))
                self.tabla_clientes.setItem(i, 1, QTableWidgetItem(str(cliente[1])))
                self.tabla_clientes.setItem(i, 2, QTableWidgetItem(str(cliente[2])))
                self.tabla_clientes.setItem(i, 3, QTableWidgetItem(str(cliente[3])))
        except Exception as e:
            print(f"Error al cargar local: {e}")

    def cargar_datos_en_campos(self, fila, columna):
        numeroCedula = self.tabla_clientes.item(fila, 1).text()
        nombre = self.tabla_clientes.item(fila, 2).text()
        celular = self.tabla_clientes.item(fila, 3).text()

        self.entrada_cedula.setText(numeroCedula)
        self.entrada_nombre.setText(nombre)
        self.entrada_celular.setText(celular)

        self.cliente_en_edicion = numeroCedula
        self.btn_guardar.setText("Actualizar Registro")
        self.btn_cancelar.show()
        self.btn_eliminar.show()
        self.entrada_cedula.setEnabled(False)

    def eliminar_cliente(self):
        if not self.cliente_en_edicion: return

        msg = QMessageBox(self)
        msg.setWindowTitle("Confirmar Eliminación")
        msg.setText(f"¿Eliminar al cliente con cédula {self.cliente_en_edicion}?")
        btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
        msg.addButton("No", QMessageBox.ButtonRole.NoRole)
        msg.exec()

        if msg.clickedButton() == btn_si:
            try:
                # 1. Eliminar Local
                conn = sqlite3.connect(self.ruta_bd_local)
                conn.execute("DELETE FROM clientes WHERE numeroCedula=?", (self.cliente_en_edicion,))
                conn.commit()
                conn.close()

                # 2. Intentar Eliminar Nube
                requests.delete(f"{self.url}?numeroCedula=eq.{self.cliente_en_edicion}", headers=self.headers, timeout=2)
                
                QMessageBox.information(self, "Eliminado", "Registro borrado correctamente.")
                self.limpiar_formulario()
                self.cargar_clientes()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    def limpiar_formulario(self):
        self.entrada_cedula.blockSignals(True)
        self.entrada_nombre.clear()
        self.entrada_cedula.clear()
        self.entrada_celular.clear()
        self.entrada_cedula.blockSignals(False)
        for fila in range(self.tabla_clientes.rowCount()):
            self.tabla_clientes.setRowHidden(fila, False)
            
        self.entrada_cedula.setEnabled(True)
        self.cliente_en_edicion = None
        self.btn_guardar.setText("Guardar Cliente")
        self.btn_cancelar.hide()
        self.btn_eliminar.hide()

    def filtrar_tabla(self):
        termino = self.entrada_cedula.text().lower()
        if not termino:
            for fila in range(self.tabla_clientes.rowCount()):
                self.tabla_clientes.setRowHidden(fila, False)
            return
        
        for fila in range(self.tabla_clientes.rowCount()):
            cedula = self.tabla_clientes.item(fila, 1).text().lower()
            nombre = self.tabla_clientes.item(fila, 2).text().lower()
            celular = self.tabla_clientes.item(fila, 3).text().lower()
            self.tabla_clientes.setRowHidden(fila, not (termino in cedula or termino in nombre or termino in celular))

    def validar_formato_celular(self, numero):
        return bool(re.match(r"^3\d{9}$", numero))
    
    def eventFilter(self, source, event):
        return super().eventFilter(source, event)
    