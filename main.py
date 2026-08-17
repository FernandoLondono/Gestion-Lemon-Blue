
from PyQt6.QtCore import Qt, pyqtSignal # Añade pyqtSignal
from modulos.coordinador import CoordinadorSistema
import sys
from PyQt6.QtWidgets import QPushButton,QFrame, QToolBar,QStyle, QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QLabel,QMessageBox
from modulos.clientes import PestañaClientes
from modulos.pedidosGenerar import PestañaPedidosGenerar 
from modulos.pedidosAdministrar import PestañaPedidosAdministrar
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
from modulos.pagosRegistrar import PestañaPagosRegistrar
import requests
from modulos.sincronizacion import sincronizar_nube_local
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtCore import Qt
from requests.exceptions import ConnectionError, Timeout

class VentanaPrincipal(QMainWindow):
    # Señal para avisarle al Gestor que cierre la ventana principal y abra el login
    cerrar_sesion_signal = pyqtSignal()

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
                self.cerrar_sesion_signal.emit()

            else:
                self.pestañas.blockSignals(True)
                self.pestañas.setCurrentIndex(0) 
                self.pestañas.blockSignals(False)
                
                
     

class GestorAplicacion:
    """Clase maestra que controla qué ventana se muestra."""
    def __init__(self):
        self.coordinador = CoordinadorSistema()
        self.v_login = None
        self.v_principal = None
        self.v_admin = None
        self.v_cambio_clave = None
        self.v_registro = None

    def iniciar(self):
        # 1. Intento de sincronización al arrancar
        try:
            from modulos.sincronizacion import sincronizar_nube_local
            print("Sincronizando datos de inicio...")
            sincronizar_nube_local()
        except Exception as e:
            print(f"No se pudo sincronizar al iniciar: {e}")
            
        # 2. Mostramos el login
        self.mostrar_login()

    def mostrar_login(self):
        from modulos.login import VentanaLogin
        
        
        if self.v_principal is not None:
            self.v_principal.close()
            self.v_principal = None

        if hasattr(self, 'v_recuperar') and self.v_recuperar is not None:
            self.v_recuperar.close()
            self.v_recuperar = None

        if hasattr(self, 'v_cambio_clave') and self.v_cambio_clave is not None:
            self.v_cambio_clave.close()
            self.v_cambio_clave = None
            
        self.v_login = VentanaLogin()
        self.v_login.login_exitoso.connect(self.iniciar_sesion)
        self.v_login.abrir_registro_signal.connect(self.mostrar_registro)
        self.v_login.abrir_recuperacion_signal.connect(self.mostrar_recuperacion)
        self.v_login.show()

    def mostrar_registro(self):
        from modulos.registroUsuario import RegistroUsuario
        
        # Cerramos el login temporalmente
        if self.v_login is not None:
            self.v_login.close()
            
        self.v_registro = RegistroUsuario()
        # Conectamos la señal de "Salir" del registro para que vuelva a mostrar el login
        self.v_registro.cerrar_registro_signal.connect(self.mostrar_login)
        self.v_registro.show()

    def iniciar_sesion(self, user, es_offline):
        
        id_u = user.get("idUsuario") or user.get("idusuario")
        nombre_completo = f"{user.get('nombre', '')} {user.get('apellidos', '')}".strip()
        es_superadmin = (user.get("usuario") == "superadmin")

        if es_offline:
            QMessageBox.information(None, "Modo Local", "Estás ingresando de forma local, sin conexión a internet.")

        # --- 1. PRIMERO CREAMOS Y MOSTRAMOS LA NUEVA VENTANA ---
        if user.get("claveTemporal"):
            from modulos.cambioClave import VentanaCambioClave
            self.v_cambio_clave = VentanaCambioClave(id_u, nombre_completo)
            self.v_cambio_clave.regresar_login_signal.connect(self.mostrar_login)
            self.v_cambio_clave.show()
            
        elif es_superadmin:
            from modulos.administracion import VentanaAdministracion
            self.v_admin = VentanaAdministracion(id_u, nombre_completo)
            self.v_admin.cerrar_sesion_signal.connect(lambda: self.cerrar_sesion(id_u))
            self.v_admin.showMaximized()
            
        else:
            # Como VentanaPrincipal está en este mismo archivo, no hace falta importarla
            self.v_principal = VentanaPrincipal(id_u, nombre_completo)
            self.v_principal.cerrar_sesion_signal.connect(lambda: self.cerrar_sesion(id_u))
            self.v_principal.showMaximized()

        # --- 2. FINALMENTE, CERRAMOS EL LOGIN ---
        # (Ahora PyQt no cerrará el programa porque ya vio que hay otra ventana abierta)
        if self.v_login is not None:
            self.v_login.close()
    def cerrar_sesion(self, id_u):
        # 1. Limpiamos la base de datos a través del coordinador
        self.coordinador.cerrar_sesion(id_u)
        # 2. Volvemos a mostrar el login
        self.mostrar_login()

    def mostrar_recuperacion(self):
        from modulos.recuperarContraseña import VentanaRecuperar
        
        if self.v_login is not None:
            self.v_login.close()
            self.v_login=None
            
        self.v_recuperar = VentanaRecuperar()
        self.v_recuperar.regresar_login_signal.connect(self.mostrar_login)
        self.v_recuperar.show()

# PUNTO DE ENTRADA ÚNICO DE LA APLICACIÓN
if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Instanciamos el Gestor y arrancamos el ciclo de vida
    gestor = GestorAplicacion()
    gestor.iniciar()
    
    sys.exit(app.exec())