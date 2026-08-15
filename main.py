import sys
from PyQt6.QtWidgets import QPushButton,QFrame, QToolBar,QStyle, QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel,QMessageBox
from modulos.clientes import PestañaClientes
from modulos.pedidosGenerar import PestañaPedidosGenerar 
from modulos.pedidosAdministrar import PestañaPedidosAdministrar
from modulos.config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
from modulos.pagosRegistrar import PestañaPagosRegistrar
import requests
from modulos.sincronizacion import sincronizar_nube_local
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtCore import Qt
from requests.exceptions import ConnectionError, Timeout

class VentanaPrincipal(QMainWindow):
    def __init__(self, id_usuario, nombre_usuario):

        super().__init__()

        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        
        self.setWindowTitle(f"Sistema de Gestion Lemon Blue ---- {self.nombre_usuario}")

           
        self.resize(800, 600)
       
        # Crear el contenedor de pestañas como variable de la clase (usando self)
        self.pestañas = QTabWidget()

        # --- APLICAR EL DISEÑO (QSS) PARA COLOR Y TAMAÑO ---
        estilo_pestañas = """
            QTabBar::tab {
                background-color: #E1F5FE; /* Azul claro suave */
                color: #333333; 
                
                /* AQUÍ LAS HACEMOS MÁS GRANDES: (Alto, Ancho) */
                padding: 15px 40px; 
                font-size: 15px; /* Letra más grande */
                
                border: 1px solid #B3E5FC; 
                border-top-left-radius: 8px; 
                border-top-right-radius: 8px;
                margin-right: 4px; /* Separación entre pestañas */
            }
            
            QTabBar::tab:hover {
                background-color: #B3E5FC; 
            }
            
            QTabBar::tab:selected {
                background-color: #81D4FA; 
                font-weight: bold; 
                font-size: 16px; /* Letra un poquito más grande al seleccionarse */
                border-bottom: 2px solid #81D4FA; 
            }
            
            QTabBar::tab:last {
                background-color: #FF8A80; /* Rojo */
                color: white; 
                border: 1px solid #FF8A80;
            }
            QTabBar::tab:last:hover {
                background-color: #FF5252; 
            }
            
            QTabWidget::pane {
                border: 2px solid #81D4FA; 
                background-color: #FAFAFA; 
            }
        """
        self.pestañas.setStyleSheet(estilo_pestañas)

        # --- PESTAÑA 1: CLIENTES ---
        tab_clientes = PestañaClientes(self.id_usuario, self.nombre_usuario)
        self.pestañas.addTab(tab_clientes, "Clientes")


        # --- PESTAÑA 2: PEDIDOS (CONTENEDOR CON SUB-PESTAÑAS) ---
        # 1. Creamos un widget contenedor para toda la sección de Pedidos
        tab_pedidos_principal = QWidget()
        layout_pedidos_principal = QVBoxLayout()
        layout_pedidos_principal.setContentsMargins(0, 10, 0, 0) # Margen para que no quede tan pegado arriba

        # 2. Creamos un sub-panel de pestañas para las opciones internas
        sub_pestanas_pedidos = QTabWidget()

        # Opcional: Le damos los mismos colores que la pestaña principal
        sub_pestanas_pedidos.setStyleSheet("""
            QTabBar::tab {
                background-color: #E1F5FE; /* Azul claro suave igual que el principal */
                color: #333333;
                padding: 10px 30px; /* Un poco más pequeñas para mantener la jerarquía */
                font-size: 14px;
                border: 1px solid #B3E5FC;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:hover {
                background-color: #B3E5FC; /* Mismo color hover */
            }
            QTabBar::tab:selected {
                background-color: #81D4FA; /* Mismo color al seleccionar */
                font-weight: bold;
                border-bottom: 2px solid #81D4FA;
            }
            QTabWidget::pane {
                border: 2px solid #81D4FA; /* Mismo borde de panel */
                background-color: #FAFAFA;
            }
        """)

        # 3. Sub-pestaña A: Generar Pedidos (Importamos la que ya tienes)
        tab_generar_pedido = PestañaPedidosGenerar(self.id_usuario, self.nombre_usuario)
        sub_pestanas_pedidos.addTab(tab_generar_pedido, "Generar")

        # 4. Sub-pestaña B: Administrar Pedidos (En blanco por ahora)
        tab_administrar_pedido = PestañaPedidosAdministrar(self.id_usuario)
        tab_clientes.cliente_actualizado.connect(tab_administrar_pedido.actualizar_lista_clientes)
        sub_pestanas_pedidos.addTab(tab_administrar_pedido, "Administrar")
        tab_generar_pedido.datos_actualizados.connect(tab_administrar_pedido.llenar_filtros_combobox)
        tab_generar_pedido.cliente_creado_signal.connect(tab_clientes.cargar_clientes)
        
        # 5. Añadimos el panel de sub-pestañas al contenedor principal de Pedidos
        layout_pedidos_principal.addWidget(sub_pestanas_pedidos)
        tab_pedidos_principal.setLayout(layout_pedidos_principal)

        # 6. Finalmente, agregamos este contenedor a las pestañas generales de la ventana
        self.pestañas.addTab(tab_pedidos_principal, "Pedidos")
        
        # --- PESTAÑA 3: PAGOS ---
        tab_pagos = PestañaPagosRegistrar(self.id_usuario, self.nombre_usuario)
        layout_pagos = QVBoxLayout()
        layout_pagos.addWidget(QLabel())
        tab_pagos.setLayout(layout_pagos)
        self.pestañas.addTab(tab_pagos, "Pagos")

               
        # --- PESTAÑA 4: SALIR ---
        tab_salir = QWidget()
        self.pestañas.addTab(tab_salir, "Salir")

        # Conectar el cambio de pestaña con la función para cerrar la app
        self.pestañas.currentChanged.connect(self.verificar_salida)

        # Poner las pestañas en el centro de la ventana principal
        self.setCentralWidget(self.pestañas)

        # --- AGREGAR EL BOTÓN EN LA ESQUINA DE LAS PESTAÑAS ---
        
        self.btn_sync = QPushButton()
        self.btn_sync.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))
        self.btn_sync.setToolTip("Sincronizar datos con Supabase")
        
        # Le damos un estilo para que combine con tus pestañas azules
        self.btn_sync.setStyleSheet("""
            QPushButton {
                background-color: #E1F5FE;
                border: 1px solid #B3E5FC;
                border-radius: 4px;
                padding: 5px 15px;
                margin-right: 10px;
                margin-top: 5px;
            }
            QPushButton:hover {
                background-color: #B3E5FC;
            }
            QPushButton:pressed {
                background-color: #81D4FA;
            }
        """)
        
        # Conectamos el clic a la función
        self.btn_sync.clicked.connect(self.ejecutar_sincronizacion)

        # LA MAGIA: Colocarlo en la esquina superior derecha de las pestañas
        self.pestañas.setCornerWidget(self.btn_sync, Qt.Corner.TopRightCorner)
        
      

    def ejecutar_sincronizacion(self):
        # Desactivamos el botón para evitar doble clic
        self.btn_sync.setEnabled(False)
        self.btn_sync.setText(" Sincronizando...") 
        QApplication.processEvents() # NUEVO: Obliga a la pantalla a actualizar el texto del botón inmediatamente
        
        #Pre-chequeo de conexión a internet
        try:
            # requests.head es más rápido que get porque solo pide las cabeceras, no descarga datos
            requests.head(CONFIG_URL, timeout=3)
        except (ConnectionError, Timeout):
            # Si falla el chequeo, mostramos el aviso, restauramos el botón y salimos
            QMessageBox.warning(self, "Sin Conexión", "No es posible sincronizar, no hay conexión a internet.")
            self.btn_sync.setEnabled(True)
            self.btn_sync.setText("")
            return
        try:
            
            resultado = sincronizar_nube_local()
            
            if resultado > 0:
                QMessageBox.information(self, "Sincronización", f"Éxito: usuarios sincronizados.")
            elif resultado == 0:
                QMessageBox.information(self, "Sincronización", "No hay datos pendientes.")
            else:
                QMessageBox.warning(self, "Sincronización", "Error. Revisa la consola.")
        finally:
            # Reestablecemos el botón
            self.btn_sync.setEnabled(True)
            self.btn_sync.setText("")

    # Función que cierra el programa si tocas la pestaña "Salir"
    def verificar_salida(self, index):
        # El índice 3 es la pestaña 'Salir'
        if index == 3:
            msg = QMessageBox(self)
            msg.setWindowTitle("Cerrar Sesión")
            msg.setText("¿Estás seguro de que deseas cerrar sesión?")
            msg.setIcon(QMessageBox.Icon.Question)
            
            # Agregamos los botones y guardamos la referencia
            btn_si = msg.addButton("Sí", QMessageBox.ButtonRole.YesRole)
            btn_no = msg.addButton("No", QMessageBox.ButtonRole.NoRole)
            msg.setDefaultButton(btn_no)

            # Bloquea la aplicación hasta que el usuario responda
            msg.exec()

            # Verificamos cuál botón se presionó realmente
            if msg.clickedButton() == btn_si:
                # 1. Limpiamos sesión en Supabase
                self.cerrar_sesion_supabase()
                
                # 2. Abrimos el Login y cerramos esta ventana
                try:
                    from modulos.login import VentanaLogin
                    self.v_login = VentanaLogin()
                    self.v_login.show()
                    self.close() 
                except Exception as e:
                    print(f"Error al volver al login: {e}")
                    self.close()
            else:
                # Si presionó "No" o cerró la ventana, regresamos a la pestaña anterior
                # Desconectamos temporalmente para no entrar en un bucle infinito
                self.pestañas.blockSignals(True)
                self.pestañas.setCurrentIndex(0) # aca se define que pestaña mostrar
                self.pestañas.blockSignals(False)

    def cerrar_sesion_supabase(self):
        """Limpia la sesión y el dispositivo localmente y luego en la nube"""
        import sqlite3
        import os
        
        # Como este archivo (main.py) está en la raíz, la base de datos está en la misma carpeta
        ruta_bd_local = os.path.join(os.path.dirname(__file__), "lemon_blue.db")

        # --- 1. PRIMERO ACTUALIZAMOS LA BASE DE DATOS LOCAL (SQLite) ---
        try:
            conexion = sqlite3.connect(ruta_bd_local)
            cursor = conexion.cursor()
            
            # Ponemos sesionActiva en 0, dispositivoActual en NULL, y marcamos sincronizado = 0
            cursor.execute("""
                UPDATE usuarios 
                SET sesionActiva = 0, dispositivoActual = NULL, sincronizado = 0 
                WHERE idUsuario = ?
            """, (self.id_usuario,))
            
            conexion.commit()
            conexion.close()
        except Exception as e:
            print(f"Error al limpiar sesión en BD local: {e}")

        # --- 2. LUEGO ACTUALIZAMOS LA NUBE (Supabase) ---
        try:
            url_update = f"{CONFIG_URL}/usuarios?idUsuario=eq.{self.id_usuario}"
            
            # Enviamos None para que en SQL de la nube el campo quede como NULL (vacío)
            datos = {
                "sesionActiva": False,
                "dispositivoActual": None 
            }
            
            resp = requests.patch(url_update, headers=CONFIG_HEADERS, json=datos)
            
            # --- 3. SI LA NUBE SE ACTUALIZÓ BIEN, MARCAMOS COMO SINCRONIZADO LOCALMENTE ---
            if resp.status_code in [200, 204]:
                conexion = sqlite3.connect(ruta_bd_local)
                cursor = conexion.cursor()
                cursor.execute("UPDATE usuarios SET sincronizado = 1 WHERE idUsuario = ?", (self.id_usuario,))
                conexion.commit()
                conexion.close()
            else:
                print(f"Error de Supabase al cerrar sesión: {resp.text}")
                
        except Exception as e:
            print(f"Error de red al limpiar sesión (se sincronizará después): {e}")
           

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ventana = VentanaPrincipal()
    ventana.show()
    ventana.showMaximized() 
    sys.exit(app.exec())