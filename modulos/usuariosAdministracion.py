import requests
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QMessageBox, QComboBox, 
                             QCheckBox, QHBoxLayout, QApplication)
from PyQt6.QtCore import Qt
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

class WidgetUsuariosAdmin(QWidget):
    def __init__(self):
        super().__init__()
        self.initUI()
        self.cargar_usuarios()

    def initUI(self):
        layout = QVBoxLayout()

        lbl_titulo = QLabel("Gestión de Usuarios - Acceso SuperAdmin")
        lbl_titulo.setStyleSheet("font-size: 18px; font-weight: bold; color: #0277BD;")
        layout.addWidget(lbl_titulo)

        # Botón para refrescar la tabla
        self.btn_recargar = QPushButton("Recargar Usuarios")
        self.btn_recargar.setStyleSheet("""
            QPushButton {
                background-color: #F44336; color: white; padding: 8px 15px; 
                font-weight: bold; border-radius: 4px;
            }
            QPushButton:hover { background-color: #EF5350; }
        """)
        self.btn_recargar.clicked.connect(self.ejecutar_actualizacion_completa)
        layout.addWidget(self.btn_recargar)

        # Configuración de la tabla
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(7)
        self.tabla.setHorizontalHeaderLabels([
            "Nombre", "Apellidos", "Usuario", "Correo-e", "Rol", "Habilitado", "Acciones"
        ])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabla)

        self.setLayout(layout)

    def ejecutar_actualizacion_completa(self):
        self.btn_recargar.setEnabled(False)
        self.btn_recargar.setText("Sincronizando...")
        QApplication.processEvents()

        try:
            from modulos.sincronizacion import sincronizar_nube_local
            sincronizar_nube_local()
            self.cargar_usuarios()
            QMessageBox.information(self, "Sincronización", "Datos actualizados con éxito.")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Hubo un problema al sincronizar: {e}")
        finally:
            self.btn_recargar.setEnabled(True)
            self.btn_recargar.setText("Recargar Usuarios")

    def cargar_usuarios(self):
        try:
            url = f"{CONFIG_URL}/usuarios?select=idUsuario,nombre,apellidos,usuario,correo-e,rol,habilitado"
            response = requests.get(url, headers=CONFIG_HEADERS)
            
            if response.status_code == 200:
                usuarios = response.json()
                self.llenar_tabla(usuarios)
            else:
                QMessageBox.warning(self, "Error", f"No se pudieron cargar los usuarios. HTTP {response.status_code}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error de conexión con la base de datos: {e}")

    def llenar_tabla(self, usuarios):
        self.tabla.setRowCount(0)
        
        for row, user in enumerate(usuarios):
            self.tabla.insertRow(row)

            # Columnas de texto (No editables)
            campos = ["nombre", "apellidos", "usuario", "correo-e"]
            for i, campo in enumerate(campos):
                item = QTableWidgetItem(user.get(campo, ""))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.tabla.setItem(row, i, item)

            # ComboBox de Rol
            combo_rol = QComboBox()
            combo_rol.addItems(["operativo1", "operativo2", "administrador"])
            rol_actual = user.get("rol", "operativo1")
            if rol_actual in ["operativo1", "operativo2", "administrador"]:
                combo_rol.setCurrentText(rol_actual)
            self.tabla.setCellWidget(row, 4, combo_rol)

            # Checkbox Habilitado
            widget_check = QWidget()
            layout_check = QHBoxLayout(widget_check)
            check_habilitado = QCheckBox()
            
            if user.get("usuario") == "superadmin":
                check_habilitado.setChecked(True)
                check_habilitado.setEnabled(False) 
            else:
                check_habilitado.setChecked(user.get("habilitado", False))
                
            layout_check.addWidget(check_habilitado)
            layout_check.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout_check.setContentsMargins(0, 0, 0, 0)
            self.tabla.setCellWidget(row, 5, widget_check)

            # Botón Guardar
            btn_guardar = QPushButton("Guardar Cambios")
            btn_guardar.setStyleSheet("""
                QPushButton { background-color: #4CAF50; color: white; font-weight: bold; border-radius: 4px; padding: 5px; }
                QPushButton:hover { background-color: #66BB6A; }
            """)
            btn_guardar.clicked.connect(lambda checked, uid=user["idUsuario"], r=row: self.actualizar_usuario(uid, r))
            self.tabla.setCellWidget(row, 6, btn_guardar)

    def actualizar_usuario(self, id_usuario, row):
        combo_rol = self.tabla.cellWidget(row, 4)
        widget_check = self.tabla.cellWidget(row, 5)
        check_habilitado = widget_check.findChild(QCheckBox)

        nuevo_rol = combo_rol.currentText()
        nuevo_estado = check_habilitado.isChecked()

        datos = {"rol": nuevo_rol, "habilitado": nuevo_estado}

        if nuevo_estado:
            datos.update({
                "claveTemporal": False, "sesionActiva": False,
                "dispositivoActual": None, "intentosFallidos": 0,
                "horaPrimerFallido": None, "bloqueadoHasta": None
            })

        try:
            url = f"{CONFIG_URL}/usuarios?idUsuario=eq.{id_usuario}"
            response = requests.patch(url, headers=CONFIG_HEADERS, json=datos)
            
            if response.status_code in [200, 204]:
                QMessageBox.information(self, "Éxito", "Usuario actualizado correctamente.")
            else:
                QMessageBox.warning(self, "Error", f"Error {response.status_code}: {response.text}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error de red: {e}")