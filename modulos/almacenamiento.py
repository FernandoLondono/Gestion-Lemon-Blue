import sys
import uuid
from datetime import datetime, timezone
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                            QPushButton, QFileDialog, QFrame, QMessageBox)
from PyQt6.QtCore import Qt
from modulos.dataBaseManager import LocalDB 

class WidgetAlmacenamiento(QWidget):
    def __init__(self):
        super().__init__()
        self.db = LocalDB() 
        self.initUI()
        self.cargar_configuraciones_iniciales()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def cargar_configuraciones_iniciales(self):
        """Consulta SQLite y llena los labels si existen datos"""
        try:
            conn = self.db.conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT nombre, ruta FROM rutaAlmacenamiento")
            rutas_guardadas = cursor.fetchall()
            conn.close()

            # Mapeamos el nombre de la BD al label correspondiente
            mapeo = {
                "Pedidos": self.label_ruta_pedidos,
                "Informes": self.label_ruta_informes,
                "Pagos": self.label_ruta_pagos  # <-- NUEVO MAPEO
            }

            for nombre, ruta in rutas_guardadas:
                if nombre in mapeo:
                    label = mapeo[nombre]
                    label.setText(ruta)
                    label.setStyleSheet("color: #2E7D32; font-weight: bold; border: none;")
        
        except Exception as e:
            print(f"Error al cargar rutas: {e}")

    def initUI(self):
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(30, 30, 30, 30)
        layout_principal.setSpacing(20)

        titulo = QLabel("Configuración de Almacenamiento Local")
        titulo.setStyleSheet("font-size: 22px; font-weight: bold; color: #0277BD;")
        layout_principal.addWidget(titulo)

        # Layout Horizontal para las columnas
        layout_columnas = QHBoxLayout()
        layout_columnas.setSpacing(20)

        # --- COLUMNA 1: PEDIDOS ---
        self.label_ruta_pedidos = QLabel("No se ha seleccionado ninguna ruta")
        frame_pedidos = self.crear_contenedor_ruta(
            "Pedidos", 
            "Ruta para Carpeta de Pedidos:", 
            self.label_ruta_pedidos, 
            self.seleccionar_pedidos
        )

        # --- COLUMNA 2: INFORMES ---
        self.label_ruta_informes = QLabel("No se ha seleccionado ninguna ruta")
        frame_informes = self.crear_contenedor_ruta(
            "Informes", 
            "Ruta para Carpeta de Informes:", 
            self.label_ruta_informes, 
            self.seleccionar_informes
        )

        # --- NUEVA COLUMNA 3: RECIBO DE PAGOS ---
        self.label_ruta_pagos = QLabel("No se ha seleccionado ninguna ruta")
        frame_pagos = self.crear_contenedor_ruta(
            "Pagos", 
            "Ruta para Recibo de Pagos:", 
            self.label_ruta_pagos, 
            self.seleccionar_pagos
        )

        # Agregar los tres cuadros al layout de columnas
        layout_columnas.addWidget(frame_pedidos)
        layout_columnas.addWidget(frame_informes)
        layout_columnas.addWidget(frame_pagos) # <-- AGREGADO AL LAYOUT

        layout_principal.addLayout(layout_columnas)
        layout_principal.addStretch() 

        self.setLayout(layout_principal)

    def crear_contenedor_ruta(self, nombre_id, texto_titulo, label_ref, funcion_buscar):
        """Genera un frame reutilizable para las configuraciones"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                border: 1px solid #B3E5FC;
                border-radius: 10px;
                background-color: #F9F9F9;
            }
        """)
        layout = QVBoxLayout(frame)

        titulo = QLabel(texto_titulo)
        titulo.setStyleSheet("font-weight: bold; border: none; font-size: 14px;")
        
        label_ref.setStyleSheet("color: #666666; border: none; font-style: italic; min-height: 40px;")
        label_ref.setWordWrap(True)

        layout_botones = QHBoxLayout()
        btn_buscar = QPushButton("Buscar Carpeta")
        btn_buscar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_buscar.setStyleSheet("""
            QPushButton {
                background-color: #03A9F4; color: white; padding: 8px 12px;
                border-radius: 5px; font-weight: bold;
            }
            QPushButton:hover { background-color: #0288D1; }
        """)
        btn_buscar.clicked.connect(funcion_buscar)

        btn_guardar = QPushButton("Guardar")
        btn_guardar.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_guardar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 8px 12px;
                border-radius: 5px; font-weight: bold;
            }
            QPushButton:hover { background-color: #388E3C; }
        """)
        btn_guardar.clicked.connect(lambda: self.guardar_configuracion(nombre_id, label_ref.text()))
        
        layout_botones.addWidget(btn_buscar)
        layout_botones.addWidget(btn_guardar)

        layout.addWidget(titulo)
        layout.addWidget(label_ref)
        layout.addLayout(layout_botones)
        
        return frame

    # Métodos de selección
    def seleccionar_pedidos(self):
        self._abrir_dialogo(self.label_ruta_pedidos, "Seleccionar Carpeta de Pedidos")

    def seleccionar_informes(self):
        self._abrir_dialogo(self.label_ruta_informes, "Seleccionar Carpeta de Informes")

    def seleccionar_pagos(self): # <-- NUEVO MÉTODO
        self._abrir_dialogo(self.label_ruta_pagos, "Seleccionar Carpeta de Recibos de Pago")

    def _abrir_dialogo(self, label, titulo):
        """Método auxiliar para evitar repetición de código"""
        directorio = QFileDialog.getExistingDirectory(self, titulo)
        if directorio:
            label.setText(directorio)
            label.setStyleSheet("color: #2E7D32; font-weight: bold; border: none;")

    def guardar_configuracion(self, nombre_config, ruta):
        if "No se ha seleccionado" in ruta:
            QMessageBox.warning(self, "Advertencia", "Por favor seleccione una ruta válida.")
            return

        try:
            conn = self.db.conectar()
            cursor = conn.cursor()
            
            ahora = self.obtener_fecha_utc_estandar()
            cursor.execute("SELECT idRuta, creado FROM rutaAlmacenamiento WHERE nombre = ?", (nombre_config,))
            existe = cursor.fetchone()

            if existe:
                id_ruta, fecha_creado = existe
            else:
                id_ruta = str(uuid.uuid4())
                fecha_creado = ahora

            cursor.execute("""
                INSERT OR REPLACE INTO rutaAlmacenamiento 
                (idRuta, creado, nombre, ruta, fechaUltimaActualizacion)
                VALUES (?, ?, ?, ?, ?)
            """, (id_ruta, fecha_creado, nombre_config, ruta, ahora))

            conn.commit()
            conn.close()
            QMessageBox.information(self, "Éxito", f"Configuración de {nombre_config} guardada correctamente.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al guardar en base de datos: {str(e)}")