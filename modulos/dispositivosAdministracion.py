import requests
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QMessageBox, QCheckBox, 
                             QHBoxLayout, QApplication)
from PyQt6.QtCore import Qt
from datetime import datetime
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta, timezone
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

class WidgetDispositivosAdmin(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.cargar_dispositivos()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def initUI(self):
        layout = QVBoxLayout()

        lbl_titulo = QLabel("Gestión de Dispositivos Autorizados")
        lbl_titulo.setStyleSheet("font-size: 18px; font-weight: bold; color: #2E7D32;")
        layout.addWidget(lbl_titulo)

        self.btn_recargar = QPushButton("Recargar Dispositivos")
        self.btn_recargar.setStyleSheet("""
            QPushButton {
                background-color: #0277BD; color: white; padding: 8px 15px; 
                font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #0288D1; }
        """)
        self.btn_recargar.clicked.connect(self.cargar_dispositivos)
        layout.addWidget(self.btn_recargar)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(6)
        self.tabla.setHorizontalHeaderLabels([
            "ID Dispositivo", "Nombre", "Nombre Comercial", "Última Act.", "Habilitado", "Acciones"
        ])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabla)

        self.setLayout(layout)

    def cargar_dispositivos(self):
        self.btn_recargar.setEnabled(False)
        self.btn_recargar.setText("Sincronizando...")
        QApplication.processEvents()
        
        try:
            # Forzamos select=* para traer todo
            url = f"{CONFIG_URL}/dispositivosAutorizados?select=*" 
            response = requests.get(url, headers=CONFIG_HEADERS)
            
            if response.status_code == 200:
                datos = response.json()
                # DEBUG: Imprime en consola para ver EXACTAMENTE cómo vienen los nombres
                print("DEBUG Supabase:", datos) 
                self.llenar_tabla(datos)
            else:
                QMessageBox.warning(self, "Error", f"Error API: {response.status_code}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error de conexión: {e}")
        finally:
            self.btn_recargar.setEnabled(True)
            self.btn_recargar.setText("Recargar Dispositivos")

    def llenar_tabla(self, registros):
        self.tabla.setRowCount(0)
        
        for row, reg in enumerate(registros):
            self.tabla.insertRow(row)

            # 1. iddispositivo (BLOQUEADO)
            id_val = reg.get("idDispositivo") or reg.get("idDispositivo") or ""
            item_id = QTableWidgetItem(str(id_val))
            item_id.setFlags(item_id.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabla.setItem(row, 0, item_id)

            # 2. nombre (AHORA BLOQUEADO)
            # Quitamos el permiso de edición con ItemIsEditable
            item_nom = QTableWidgetItem(str(reg.get("nombre", "")))
            item_nom.setFlags(item_nom.flags() & ~Qt.ItemFlag.ItemIsEditable) 
            self.tabla.setItem(row, 1, item_nom)

            # 3. nombrecomercial (SIGUE EDITABLE)
            com_val = reg.get("nombrecomercial") or reg.get("nombreComercial") or ""
            item_com = QTableWidgetItem(str(com_val))
            # No aplicamos flags de bloqueo para que el usuario pueda escribir
            self.tabla.setItem(row, 2, item_com)

            # 4. fechaultimaactualizacion (BLOQUEADO)
            fecha = reg.get("fechaUltimaActualizacion") or reg.get("fechaUltimaActualizacion")
            item_fec = QTableWidgetItem(str(fecha) if fecha else "Nunca")
            item_fec.setFlags(item_fec.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.tabla.setItem(row, 3, item_fec)

            # 5. habilitado (Checkbox - Interactivo)
            widget_check = QWidget()
            ly_check = QHBoxLayout(widget_check)
            check = QCheckBox()
            check.setChecked(bool(reg.get("habilitado", False)))
            ly_check.addWidget(check)
            ly_check.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ly_check.setContentsMargins(0, 0, 0, 0)
            self.tabla.setCellWidget(row, 4, widget_check)

            # 6. Botón Guardar
            btn_guardar = QPushButton("Guardar")
            btn_guardar.setStyleSheet("""
                QPushButton { background-color: #4CAF50; color: white; font-weight: bold; border-radius: 4px; padding: 5px; }
                QPushButton:hover { background-color: #45a049; }
            """)
            btn_guardar.clicked.connect(lambda checked, idx=id_val, r=row: self.actualizar_dispositivo(idx, r))
            self.tabla.setCellWidget(row, 5, btn_guardar)

    def actualizar_dispositivo(self, id_disp, row):
        nuevo_nombre = self.tabla.item(row, 1).text()
        nuevo_comercial = self.tabla.item(row, 2).text()
        
        widget_check = self.tabla.cellWidget(row, 4)
        nuevo_habilitado = widget_check.findChild(QCheckBox).isChecked()
        fecha_actual = self.obtener_fecha_utc_estandar()


        # En el PATCH, enviamos los nombres como están en la DB (minúsculas usualmente)
        datos = {
            "nombre": nuevo_nombre,
            "nombreComercial": nuevo_comercial,
            "habilitado": nuevo_habilitado,
            "fechaUltimaActualizacion": fecha_actual
        }

        try:
            # Filtro usando el nombre de columna de la DB
            url = f"{CONFIG_URL}/dispositivosAutorizados?idDispositivo=eq.{id_disp}"
            response = requests.patch(url, headers=CONFIG_HEADERS, json=datos)
            
            if response.status_code in [200, 204]:
                QMessageBox.information(self, "Éxito", "Dispositivo actualizado.")
                self.cargar_dispositivos() # Recargar para ver la nueva fecha
            else:
                QMessageBox.warning(self, "Error", f"No se pudo actualizar: {response.text}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error de red: {e}")