import sys
from PyQt6.QtCore import pyqtSignal
import requests
from PyQt6.QtWidgets import (QApplication, QMainWindow, QLabel, QWidget, QVBoxLayout, 
                             QMessageBox, QTabWidget)
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
# IMPORTANTE: Importamos el widget que acabamos de crear


from modulos.usuariosAdministracion import WidgetUsuariosAdmin
# 1. IMPORTAR EL NUEVO WIDGET
from modulos.dispositivosAdministracion import WidgetDispositivosAdmin
from modulos.almacenamiento import WidgetAlmacenamiento
from modulos.ajustesGenerales import WidgetAjustesGenerales

class VentanaAdministracion(QMainWindow):
    cerrar_sesion_signal = pyqtSignal()
    def __init__(self, id_usuario, nombre_usuario):
        super().__init__()
        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        
        self.setWindowTitle(f"Panel de Administración Lemon Blue - {self.nombre_usuario}")
        self.resize(1000, 700)
        
        self.initUI()

    def initUI(self):
        self.pestañas = QTabWidget()

        # Estilo QSS (Se mantiene igual)
        estilo_pestañas = """
            QTabBar::tab {
                background-color: #E1F5FE; color: #333333; padding: 15px 40px; 
                font-size: 15px; border: 1px solid #B3E5FC; 
                border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 4px;
            }
            QTabBar::tab:selected {
                background-color: #81D4FA; font-weight: bold; font-size: 16px;
            }
            QTabBar::tab:last { background-color: #FF5252; color: white; }
            QTabWidget::pane { border: 2px solid #81D4FA; }
        """
        self.pestañas.setStyleSheet(estilo_pestañas)

        # --- PESTAÑA 0: GENERALES (NUEVA) ---
        self.tab_generales = WidgetAjustesGenerales()
        self.pestañas.addTab(self.tab_generales, "Generales")

        # --- PESTAÑA 1: USUARIOS (Usando el nuevo módulo) ---
        self.tab_usuarios = WidgetUsuariosAdmin()
        self.pestañas.addTab(self.tab_usuarios, "Usuarios")

        # --- PESTAÑA 2: EQUIPOS ---
        self.tab_dispositivos = WidgetDispositivosAdmin() 
        self.pestañas.addTab(self.tab_dispositivos, "Dispositivos")

        # --- PESTAÑA 3: ALMACENAMIENTO (NUEVA) ---
        self.tab_almacenamiento = WidgetAlmacenamiento()
        self.pestañas.addTab(self.tab_almacenamiento, "Almacenamiento")

        # --- PESTAÑA 4: SALIR ---
        self.tab_salir = QWidget()
        self.pestañas.addTab(self.tab_salir, "Salir")

        self.pestañas.currentChanged.connect(self.verificar_salida)
        self.setCentralWidget(self.pestañas)
        self.showMaximized()

    def verificar_salida(self, index):
        if index == 4:  # Índice de la pestaña Salir
            msg = QMessageBox(self)
            msg.setWindowTitle("Cerrar Sesión")
            msg.setText("¿Estás seguro de que deseas cerrar sesión?")
            msg.setIcon(QMessageBox.Icon.Question)
            
            btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
            btn_no = msg.addButton("No", QMessageBox.ButtonRole.NoRole)
            msg.setDefaultButton(btn_no)
            msg.exec()

            if msg.clickedButton() == btn_si:
                self.cerrar_sesion_signal.emit()
                self.close()
            else:
                self.pestañas.blockSignals(True)
                self.pestañas.setCurrentIndex(0) 
                self.pestañas.blockSignals(False)

   

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = VentanaAdministracion(id_usuario="test-id", nombre_usuario="Super Admin")
    ventana.show()
    sys.exit(app.exec())