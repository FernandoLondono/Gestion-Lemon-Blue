import sys
import sqlite3
import uuid
from datetime import datetime
import requests
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
                             QTableWidget, QTableWidgetItem, QPushButton, QMessageBox, QHeaderView)
from PyQt6.QtCore import Qt
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

class WidgetAjustesGenerales(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.cargar_datos_locales()

    def initUI(self):
        layout_principal = QVBoxLayout()

        # --- SECCIÓN PEDIDOS ---
        layout_pedidos = QHBoxLayout()
        lbl_pedidos = QLabel("Pedidos a:")
        self.txt_pedidos_dias = QLineEdit()
        self.txt_pedidos_dias.setPlaceholderText("Ej. 30")
        self.txt_pedidos_dias.setFixedWidth(60)
        lbl_dias = QLabel("días")
        
        layout_pedidos.addWidget(lbl_pedidos)
        layout_pedidos.addWidget(self.txt_pedidos_dias)
        layout_pedidos.addWidget(lbl_dias)
        layout_pedidos.addStretch()
        
        layout_principal.addLayout(layout_pedidos)

        # --- SECCIÓN TABLA DE ESTADOS ---
        layout_principal.addWidget(QLabel("Flujo de Estado (Configuración):"))
        
        self.tabla_estados = QTableWidget()
        self.tabla_estados.setColumnCount(2)
        self.tabla_estados.setHorizontalHeaderLabels(["ID (Oculto)", "Flujo de Estado"])
        self.tabla_estados.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.tabla_estados.setColumnHidden(0, True)
        
        layout_principal.addWidget(self.tabla_estados)

        # Botones para manejar la tabla
        layout_botones_tabla = QHBoxLayout()
        btn_agregar_fila = QPushButton("+ Agregar Estado")
        btn_agregar_fila.clicked.connect(self.agregar_fila)
        btn_quitar_fila = QPushButton("- Eliminar Fila")
        btn_quitar_fila.clicked.connect(self.eliminar_fila)
        
        layout_botones_tabla.addWidget(btn_agregar_fila)
        layout_botones_tabla.addWidget(btn_quitar_fila)
        layout_principal.addLayout(layout_botones_tabla)

        # --- BOTÓN GUARDAR ---
        self.btn_guardar = QPushButton("Guardar Configuración")
        self.btn_guardar.setStyleSheet("background-color: #4CAF50; color: white; padding: 10px; font-weight: bold;")
        self.btn_guardar.clicked.connect(self.guardar_todo)
        layout_principal.addWidget(self.btn_guardar)

        self.setLayout(layout_principal)

    def agregar_fila(self):
        row = self.tabla_estados.rowCount()
        self.tabla_estados.insertRow(row)
        self.tabla_estados.setItem(row, 0, QTableWidgetItem("")) 
        self.tabla_estados.setItem(row, 1, QTableWidgetItem("")) 

    def eliminar_fila(self):
        current_row = self.tabla_estados.currentRow()
        if current_row >= 0:
            item_id = self.tabla_estados.item(current_row, 0)
            id_db = item_id.text().strip() if item_id else ""

            if id_db:
                respuesta = QMessageBox.question(
                    self, "Confirmar", 
                    "Este estado ya está guardado. ¿Eliminar permanentemente en local y nube?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if respuesta == QMessageBox.StandardButton.Yes:
                    try:
                        conn = sqlite3.connect("lemon_blue.db")
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM estado WHERE idEstado = ?", (id_db,))
                        conn.commit()
                        conn.close()

                        requests.delete(f"{CONFIG_URL}/estado?idEstado=eq.{id_db}", headers=CONFIG_HEADERS)
                        self.tabla_estados.removeRow(current_row)
                    except Exception as e:
                        QMessageBox.critical(self, "Error", f"No se pudo eliminar:\n{e}")
            else:
                self.tabla_estados.removeRow(current_row)

    def guardar_todo(self):
        estados_data = []
        ahora = datetime.now().isoformat()
        
        for row in range(self.tabla_estados.rowCount()):
            item_id = self.tabla_estados.item(row, 0)
            item_nombre = self.tabla_estados.item(row, 1)
            
            nombre = item_nombre.text().strip() if item_nombre else ""
            if nombre:
                # Usa el ID existente o crea uno nuevo si está vacío
                id_estado = item_id.text().strip() if item_id and item_id.text().strip() else str(uuid.uuid4())
                estados_data.append({
                    "idEstado": id_estado, 
                    "creado": ahora, 
                    "nombre": nombre, 
                    "orden": row + 1,
                    "fechaUltimaActualizacion": ahora
                })

        if not estados_data:
            QMessageBox.warning(self, "Aviso", "No hay estados válidos para guardar.")
            return

        try:
            # Upsert en SQLite Local
            conn = sqlite3.connect("lemon_blue.db")
            cursor = conn.cursor()
            for est in estados_data:
                cursor.execute("""
                    INSERT INTO estado (idEstado, creado, nombre, orden) VALUES (?, ?, ?, ?)
                    ON CONFLICT(idEstado) DO UPDATE SET 
                               nombre=excluded.nombre, 
                               orden=excluded.orden,
                               sincronizado=excluded.sincronizado,
                               fechaUltimaActualizacion=excluded.fechaUltimaActualizacion
                """, (est["idEstado"], est["creado"], est["nombre"], est["orden"], 1, est["fechaUltimaActualizacion"]))
            conn.commit()
            conn.close()

            # Upsert en Supabase
            
            upsert_headers = CONFIG_HEADERS.copy()
            upsert_headers["Prefer"] = "resolution=merge-duplicates" 
            
            # NUEVO: Añadimos ?on_conflict=idEstado a la URL
            url_upsert = f"{CONFIG_URL}/estado?on_conflict=idEstado"
            
            response = requests.post(url_upsert, headers=upsert_headers, json=estados_data)
            
            # Mejoramos la captura de errores para ver el mensaje real de Supabase
            if not response.ok:
                raise Exception(f"Error {response.status_code}: {response.text}")

            QMessageBox.information(self, "Éxito", "Configuración guardada en Local y Supabase.")
            self.cargar_datos_locales() # Recarga para asegurar que IDs nuevos se asignen visualmente

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al guardar:\n{e}")

    def cargar_datos_locales(self):
        self.tabla_estados.setRowCount(0)
        try:
            conn = sqlite3.connect("lemon_blue.db")
            cursor = conn.cursor()
            cursor.execute("SELECT idEstado, nombre FROM estado ORDER BY orden ASC")
            registros = cursor.fetchall()
            
            for id_estado, nombre in registros:
                row = self.tabla_estados.rowCount()
                self.tabla_estados.insertRow(row)
                self.tabla_estados.setItem(row, 0, QTableWidgetItem(id_estado))
                self.tabla_estados.setItem(row, 1, QTableWidgetItem(nombre))
                
            conn.close()
        except sqlite3.OperationalError:
            pass # Si la tabla no existe o hay error, la ignoramos al iniciar