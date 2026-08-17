import sqlite3
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                             QLineEdit, QPushButton, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QLabel, QCompleter, 
                             QGroupBox, QDateEdit,QDialog)
from PyQt6.QtCore import Qt, QStringListModel, QDate
from PyQt6.QtGui import QIntValidator, QFont, QIcon
import os
import sys
import uuid
from datetime import datetime, timezone, timedelta,date
import requests
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
from datetime import datetime, timezone, timedelta
from modulos.generarPdfReciboPedidos import crear_pdf_pedido
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtCore import pyqtSignal
#from enviarMensajeWhatsapp import enviar_whatsapp_con_pdf

if getattr(sys, 'frozen', False):
    # Si es el .exe, la ruta real es la carpeta donde está alojado el ejecutable
    ruta_raiz = os.path.dirname(sys.executable)
else:
    # Si es VS Code, usa tu lógica original basada en el archivo actual
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class EntradaFlotante(QWidget):
    
    def __init__(self, titulo, con_boton=False, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2)

        # --- 1. Nuevo layout horizontal para el título y el botón ---
        self.layout_titulo = QHBoxLayout()
        self.layout_titulo.setContentsMargins(0, 0, 0, 0)
        self.layout_titulo.setSpacing(5) # Espacio entre el texto y el botón

        self.etiqueta = QLabel(titulo)
        self.etiqueta.setStyleSheet("""
            font-size: 10px; 
            color: #007bff; 
            font-weight: bold; 
            margin-left: 2px;
            text-transform: uppercase;
        """)
        
        # Añadimos la etiqueta al layout horizontal
        self.layout_titulo.addWidget(self.etiqueta)

        self.btn_mas = None
        if con_boton:
            # 2. Creamos el botón (ya no recibe 'self.campo' como padre)
            self.btn_mas = QPushButton("+")
            self.btn_mas.setFixedSize(16, 16) # tamaño del círculo del +
            self.btn_mas.setCursor(Qt.CursorShape.PointingHandCursor)
            self.btn_mas.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            
            self.btn_mas.setStyleSheet("""
                QPushButton {
                    background-color: #e9ecef;
                    color: black; 
                    border: 1px solid #ced4da;
                    border-radius: 8px; /* Mitad de 16 para que sea redondo */
                    font-weight: bold;
                    font-size: 10px; 
                    padding: 0px; 
                    text-align: center;
                }
                QPushButton:hover {
                    background-color: #007bff;
                    color: white; 
                    border-color: #007bff;
                }
            """)
            # Añadimos el botón justo al lado del título
            self.layout_titulo.addWidget(self.btn_mas)

        # 3. Añadimos un "resorte" para empujar el título y el botón a la izquierda
        self.layout_titulo.addStretch()

        # El campo de texto vuelve a ser un QLineEdit normal sin padding extra
        self.campo = QLineEdit()

        # 4. Ensamblamos todo en el layout vertical principal
        self.layout.addLayout(self.layout_titulo)
        self.layout.addWidget(self.campo)

    def text(self): return self.campo.text()
    def setText(self, t): self.campo.setText(t)
    def clear(self): self.campo.clear()
    def setFocus(self): self.campo.setFocus()

class EntradaFlotanteFecha(QWidget):
    def __init__(self, titulo, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(2)

        self.etiqueta = QLabel(titulo)
        self.etiqueta.setStyleSheet("""
            font-size: 8pt; 
            color: #007bff; 
            font-weight: bold; 
            margin-left: 2px;
            text-transform: uppercase;
        """)

        # Aquí usamos QDateEdit en lugar de QLineEdit
        self.campo = QDateEdit()
        self.campo.setCalendarPopup(True) 
        
        self.layout.addWidget(self.etiqueta)
        self.layout.addWidget(self.campo)

    def date(self): return self.campo.date()
    def setDate(self, d): self.campo.setDate(d)

class FormularioMantenimiento(QDialog):
    def __init__(self, tabla_nombre, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Gestionar {tabla_nombre}")
        self.setFixedSize(320, 150)
        self.setModal(True) # Bloquea la ventana principal hasta que se cierre esta

        # Se eliminaron los estilos y referencias al botón de eliminar
        self.setStyleSheet("""
            QDialog { background-color: #f8f9fa; }
            QLabel { font-weight: bold; color: #2c3e50; font-size: 11pt; }
            QLineEdit { padding: 6px; border: 1px solid #ced4da; border-radius: 4px; }
            QPushButton { padding: 6px; font-weight: bold; border-radius: 4px; color: white; }
            QPushButton#btn_guardar { background-color: #28a745; }
            QPushButton#btn_guardar:hover { background-color: #218838; }
            QPushButton#btn_salir { background-color: #6c757d; }
            QPushButton#btn_salir:hover { background-color: #5a6268; }
        """)

        layout = QVBoxLayout(self)

        # Campo para ingresar el nuevo dato
        layout.addWidget(QLabel(f"Nuevo registro para: {tabla_nombre}"))
        self.input_nuevo = QLineEdit()
        self.input_nuevo.setPlaceholderText(f"Escriba aquí...")
        layout.addWidget(self.input_nuevo)

        layout.addStretch()

        # Botones
        layout_botones = QHBoxLayout()
        
        self.btn_guardar = QPushButton("Guardar")
        self.btn_guardar.setObjectName("btn_guardar")
        self.btn_guardar.clicked.connect(self.accept)
        
        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setObjectName("btn_salir")
        self.btn_salir.clicked.connect(self.close) 

        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_salir)

        layout.addLayout(layout_botones)

class PestañaPedidosGenerar(QWidget):
    datos_actualizados = pyqtSignal()
    cliente_creado_signal = pyqtSignal()
    def __init__(self, id_usuario, nombre_usuario):
        
        super().__init__()
        

        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        
        # Diccionario para mapear la selección del buscador a los datos reales
        self.mapeo_clientes = {}
        
        self.ruta_db_local = os.path.join(ruta_raiz, "lemon_blue.db")

        self.configurar_interfaz()
        self.configurar_estilos()
        
        # Inicializar datos
        self.cargar_numero_pedido()
        self.actualizar_buscador_clientes()
        print(f">>> Diccionario de mapeo listo con {len(self.mapeo_clientes)} llaves.")
        self.actualizar_buscador_generico("articulos", self.completer_articulo)
        self.actualizar_buscador_generico("institucion", self.completer_institucion)
        self.actualizar_buscador_generico("talla", self.completer_talla)
        self.actualizar_buscador_generico("color", self.completer_color)       # *Verifica si tu tabla se llama 'color' o 'colores'
        self.actualizar_buscador_generico("material", self.completer_material) # *Verifica si tu tabla se llama 'material' o 'materiales'

    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        layout_principal.setSpacing(15)
        layout_principal.setContentsMargins(20, 20, 20, 20)

        # =========================================================
        # 1. SECCIÓN: INFORMACIÓN DEL PEDIDO (Fila superior)
        # =========================================================
        grupo_pedido = QGroupBox("Detalles del Pedido")
        layout_pedido = QHBoxLayout()

        # Número de pedido
        layout_pedido.addWidget(QLabel("N° Pedido:"))
        self.entrada_id_pedido = QLineEdit()
        self.entrada_id_pedido.setReadOnly(True)
        self.entrada_id_pedido.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_pedido.addWidget(self.entrada_id_pedido)

        # Fecha de Emisión (Hoy, editable y con calendario)
        layout_pedido.addWidget(QLabel("Fecha de Emisión:"))
        self.fecha_emision = QDateEdit()
        self.fecha_emision.setCalendarPopup(True) # Muestra el calendario
        self.fecha_emision.setDate(QDate.currentDate())
        layout_pedido.addWidget(self.fecha_emision)

        # Fecha de Entrega (Hoy + 30 días, editable y con calendario)
        layout_pedido.addWidget(QLabel("Fecha de Entrega:"))
        self.fecha_entrega = QDateEdit()
        self.fecha_entrega.setCalendarPopup(True) # Muestra el calendario
        self.fecha_entrega.setDate(QDate.currentDate().addDays(30))
        layout_pedido.addWidget(self.fecha_entrega)

        grupo_pedido.setLayout(layout_pedido)
        layout_principal.addWidget(grupo_pedido)

        # =========================================================
        # 2. SECCIÓN: DATOS DEL CLIENTE
        # =========================================================
        # Dejamos el GroupBox sin texto para crear nuestro propio encabezado
        grupo_cliente = QGroupBox() 
        layout_cliente_principal = QVBoxLayout() # Este layout agrupará el título arriba y los campos abajo
        layout_cliente_principal.setContentsMargins(10, 5, 10, 10)

        # --- NUEVO ENCABEZADO: Título "Información del Cliente" + Botón "+" ---
        layout_titulo = QHBoxLayout()
        
        lbl_titulo = QLabel("Información del Cliente")
        lbl_titulo.setStyleSheet("font-weight: bold; color: #2c3e50; font-size: 13pt; border: none;")
        
        self.btn_nuevo_cliente = QPushButton("+")
        self.btn_nuevo_cliente.setFixedSize(16, 16)
        self.btn_nuevo_cliente.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_nuevo_cliente.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn_nuevo_cliente.setStyleSheet("""
            QPushButton {
                background-color: #e9ecef; color: black; border: 1px solid #ced4da;
                border-radius: 8px; font-weight: bold; font-size: 10px; padding: 0px; text-align: center;
            }
            QPushButton:hover { background-color: #007bff; color: white; border-color: #007bff; }
        """)
        self.btn_nuevo_cliente.clicked.connect(self.abrir_formulario_nuevo_cliente)
        
        layout_titulo.addWidget(lbl_titulo)
        layout_titulo.addWidget(self.btn_nuevo_cliente)
        layout_titulo.addStretch() # Empuja el título y el botón hacia la izquierda
        
        layout_cliente_principal.addLayout(layout_titulo)

        # --- CAMPOS ORIGINALES (Se mantienen intactos como pediste) ---
        layout_cliente_campos = QHBoxLayout()
        
        layout_cliente_campos.addWidget(QLabel("Buscar (Cédula/Nombre/Celular):"))
        self.entrada_busqueda_cliente = QLineEdit()
        self.entrada_busqueda_cliente.setPlaceholderText("Escriba para buscar...")
        
        self.completer = QCompleter()
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.entrada_busqueda_cliente.setCompleter(self.completer)
        self.completer.activated.connect(self.autocompletar_cliente)
        
        layout_cliente_campos.addWidget(self.entrada_busqueda_cliente,30)

        layout_cliente_campos.addWidget(QLabel("Cédula:"))
        self.entrada_cedula = QLineEdit()
        self.entrada_cedula.setReadOnly(True)
        layout_cliente_campos.addWidget(self.entrada_cedula, 15)

        layout_cliente_campos.addWidget(QLabel("Nombre:"))
        self.entrada_nombre = QLineEdit()
        self.entrada_nombre.setReadOnly(True)
        layout_cliente_campos.addWidget(self.entrada_nombre,35)

        layout_cliente_campos.addWidget(QLabel("Celular:"))
        self.entrada_celular = QLineEdit()
        self.entrada_celular.setReadOnly(True)
        layout_cliente_campos.addWidget(self.entrada_celular,20)

        # Agregamos la fila de campos justo debajo de nuestro nuevo título
        layout_cliente_principal.addLayout(layout_cliente_campos)
        
        # Asignamos todo al GroupBox
        grupo_cliente.setLayout(layout_cliente_principal)
        layout_principal.addWidget(grupo_cliente)

        # =========================================================
        # 3. SECCIÓN: AGREGAR PRODUCTOS 
        # =========================================================
        self.grupo_productos = QGroupBox("Productos") 
        layout_productos = QHBoxLayout()
        layout_productos.setAlignment(Qt.AlignmentFlag.AlignBottom) 

        # Creamos los campos (Añadiendo con_boton=True a los que lo necesitan)
        self.prod_cantidad = EntradaFlotante("Cant.")
        self.prod_cantidad.setText("1")
        self.prod_cantidad.campo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.prod_cantidad.campo.setValidator(QIntValidator(1, 99999))
        
        # Activamos el botón en estos campos
        self.prod_articulo = EntradaFlotante("Artículo", con_boton=True)
        self.prod_articulo = EntradaFlotante("Artículo", con_boton=True)
        self.completer_articulo = QCompleter()
        self.completer_articulo.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer_articulo.setFilterMode(Qt.MatchFlag.MatchContains)
        self.prod_articulo.campo.setCompleter(self.completer_articulo)

        self.prod_institucion = EntradaFlotante("Institución", con_boton=True)
        self.completer_institucion = QCompleter()
        self.completer_institucion.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer_institucion.setFilterMode(Qt.MatchFlag.MatchContains)
        self.prod_institucion.campo.setCompleter(self.completer_institucion)

        self.prod_talla = EntradaFlotante("Talla", con_boton=True)
        self.completer_talla = QCompleter()
        self.completer_talla.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer_talla.setFilterMode(Qt.MatchFlag.MatchContains)
        self.prod_talla.campo.setCompleter(self.completer_talla)

        self.prod_color = EntradaFlotante("Color", con_boton=True)
        self.completer_color = QCompleter()
        self.completer_color.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer_color.setFilterMode(Qt.MatchFlag.MatchContains)
        self.prod_color.campo.setCompleter(self.completer_color)

        self.prod_material = EntradaFlotante("Material", con_boton=True)
        self.completer_material = QCompleter()
        self.completer_material.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer_material.setFilterMode(Qt.MatchFlag.MatchContains)
        self.prod_material.campo.setCompleter(self.completer_material)
        
        self.prod_descripcion = EntradaFlotante("Descripción")
        self.prod_fecha_entrega_item = EntradaFlotanteFecha("Fecha Ent.")
        self.prod_fecha_entrega_item.setDate(self.fecha_entrega.date())
        self.prod_valor = EntradaFlotante("Precio")
        validador_precio = QIntValidator(0, 100000000) 
        self.prod_valor.campo.setValidator(validador_precio)
        self.prod_valor.campo.textEdited.connect(lambda: self.formatear_moneda_en_linea(self.prod_valor.campo))

        # CONECTAR LOS BOTONES "+"
        self.prod_articulo.btn_mas.clicked.connect(lambda: self.abrir_formulario_mantenimiento("Artículo"))
        self.prod_institucion.btn_mas.clicked.connect(lambda: self.abrir_formulario_mantenimiento("Institución"))
        self.prod_talla.btn_mas.clicked.connect(lambda: self.abrir_formulario_mantenimiento("Talla"))
        self.prod_color.btn_mas.clicked.connect(lambda: self.abrir_formulario_mantenimiento("Color"))
        self.prod_material.btn_mas.clicked.connect(lambda: self.abrir_formulario_mantenimiento("Material"))

        # Añadimos los widgets al layout
        layout_productos.addWidget(self.prod_cantidad, 15)
        layout_productos.addWidget(self.prod_articulo, 45)    
        layout_productos.addWidget(self.prod_institucion, 45) 
        layout_productos.addWidget(self.prod_talla, 22)
        layout_productos.addWidget(self.prod_color, 45)        
        layout_productos.addWidget(self.prod_material, 30)     
        layout_productos.addWidget(self.prod_descripcion,150) 
        layout_productos.addWidget(self.prod_fecha_entrega_item, 39)
        layout_productos.addWidget(self.prod_valor, 27)        

        self.btn_agregar = QPushButton("Agregar")
        self.btn_agregar.setProperty("clase", "btn_secundario")
        self.btn_agregar.clicked.connect(self.agregar_a_tabla)
        layout_productos.addWidget(self.btn_agregar, 0)

        self.grupo_productos.setLayout(layout_productos) 
        layout_principal.addWidget(self.grupo_productos)

        # =========================================================
        # 4. SECCIÓN: TABLA DE PRODUCTOS (7 Columnas)
        # =========================================================
        self.tabla_productos = QTableWidget()
        self.tabla_productos.setColumnCount(9) 
        self.tabla_productos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_productos.cellDoubleClicked.connect(self.cargar_producto_a_formulario)
        self.tabla_productos.setHorizontalHeaderLabels([
            "Cant.", "Artículo", "Institución", "Talla", 
            "Color", "Material", "Descripción", "F. Ent.", "SubTotal"
        ])
        self.tabla_productos.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft)

        header = self.tabla_productos.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)

        # Ajuste de anchos manuales
        header.resizeSection(0, 20)   # Cantidad
        header.resizeSection(1, 100)  # Artículo
        header.resizeSection(2, 100)  # Institución
        header.resizeSection(3, 22)   # Talla
        header.resizeSection(4, 100)   # Color
        header.resizeSection(5, 80)   # Material
        header.resizeSection(6, 700)#QHeaderView.ResizeMode.Stretch) # Descripción toma el resto
        header.resizeSection(7, 80)  # Fecha de Entrega
        header.resizeSection(8, 70)   # Subtotal

        # La DESCRIPCIÓN (índice 5) se lleva el resto del espacio
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)

        layout_principal.addWidget(self.tabla_productos)

        # =========================================================
        # 5. SECCIÓN: INFERIOR (Totales y Botones)
        # =========================================================
        layout_inferior = QHBoxLayout()

        # --- ZONA DE TOTALES (Izquierda) ---
        layout_inferior.addWidget(QLabel("<b>Total:</b>"))
        self.lbl_total = QLabel("$0")
        self.lbl_total.setStyleSheet("font-size: 16px; color: #2c3e50; font-weight: bold;")
        layout_inferior.addWidget(self.lbl_total)

        # Separador visual
        layout_inferior.addSpacing(20)

        layout_inferior.addWidget(QLabel("<b>Abono ($):</b>"))
        self.entrada_abono = QLineEdit()
        self.entrada_abono.setPlaceholderText("0")
        self.entrada_abono.setFixedWidth(120)
        self.entrada_abono.textEdited.connect(lambda: self.formatear_moneda_en_linea(self.entrada_abono))
        self.entrada_abono.textChanged.connect(self.calcular_totales) # Calcula al escribir
        layout_inferior.addWidget(self.entrada_abono)

        layout_inferior.addSpacing(20)

        layout_inferior.addWidget(QLabel("<b>Debe:</b>"))
        self.lbl_debe = QLabel("$0")
        self.lbl_debe.setStyleSheet("font-size: 16px; color: #d9534f; font-weight: bold;") # Rojo para la deuda
        layout_inferior.addWidget(self.lbl_debe)

        # Empuja los botones hacia la derecha
        layout_inferior.addStretch() 

        # --- ZONA DE BOTONES (Derecha) ---
        self.btn_limpiar = QPushButton("Limpiar Todo")
        self.btn_limpiar.setProperty("clase", "btn_limpiar")
        self.btn_limpiar.clicked.connect(self.limpiar_formulario)
        
        # NUEVO BOTÓN: Solo Guardar
        self.btn_solo_guardar = QPushButton("Solo Guardar")
        self.btn_solo_guardar.setProperty("clase", "btn_secundario")
        self.btn_solo_guardar.clicked.connect(self.solo_guardar)
        
        # NUEVO BOTÓN: Enviar
        self.btn_enviar = QPushButton("Enviar")
        self.btn_enviar.setProperty("clase", "btn_secundario")
        self.btn_enviar.clicked.connect(self.enviar_por_whatsapp)
        
        # BOTÓN MODIFICADO: Imprimir (Antes Guardar Pedido)
        self.btn_imprimir = QPushButton("Imprimir")
        self.btn_imprimir.setProperty("clase", "btn_primario")
        self.btn_imprimir.clicked.connect(self.accion_imprimir)

        layout_inferior.addWidget(self.btn_limpiar)
        layout_inferior.addWidget(self.btn_solo_guardar)
        layout_inferior.addWidget(self.btn_enviar)
        layout_inferior.addWidget(self.btn_imprimir)
        
        layout_principal.addLayout(layout_inferior)

        # --- CONTROL DE FOCO Y ENTER ---
        # 1. Definir orden de Tabulación
        self.setTabOrder(self.entrada_busqueda_cliente, self.prod_cantidad.campo)
        self.setTabOrder(self.prod_cantidad.campo, self.prod_articulo.campo)
        self.setTabOrder(self.prod_articulo.campo, self.prod_institucion.campo)
        self.setTabOrder(self.prod_institucion.campo, self.prod_talla.campo)
        self.setTabOrder(self.prod_talla.campo, self.prod_color.campo)
        self.setTabOrder(self.prod_color.campo, self.prod_material.campo)
        self.setTabOrder(self.prod_material.campo, self.prod_descripcion.campo)
        self.setTabOrder(self.prod_descripcion.campo, self.prod_valor.campo)
        # 2. Configurar saltos con ENTER
        self.entrada_busqueda_cliente.returnPressed.connect(self.prod_cantidad.campo.setFocus)
        self.prod_cantidad.campo.returnPressed.connect(self.prod_articulo.campo.setFocus)
        self.prod_articulo.campo.returnPressed.connect(self.prod_institucion.campo.setFocus)
        self.prod_institucion.campo.returnPressed.connect(self.prod_talla.campo.setFocus)
        self.prod_talla.campo.returnPressed.connect(self.prod_color.campo.setFocus)
        self.prod_color.campo.returnPressed.connect(self.prod_material.campo.setFocus)
        self.prod_material.campo.returnPressed.connect(self.prod_descripcion.campo.setFocus)
        self.prod_descripcion.campo.returnPressed.connect(self.prod_valor.campo.setFocus)
        
        # Al dar enter en el precio, ejecuta tu función de agregar
        self.prod_valor.campo.returnPressed.connect(self.agregar_a_tabla)


        self.setLayout(layout_principal)
        self.configurar_paso_con_enter

    def accion_imprimir(self):
        """Ejecuta el guardado normal y activa la impresión automática del PDF"""
        self.solo_guardar(imprimir=True)
        

    
    def configurar_estilos(self):
        """Configuración centralizada de la apariencia de la interfaz"""
        self.setStyleSheet("""
            /* 1. Estilos Globales */
            QWidget {
                background-color: #f8f9fa;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13pt;
                color: #333;
            }

            /* 2. Contenedores (Tarjetas) */
            QGroupBox {
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                margin-top: 15px;
                font-weight: bold;
                color: #2c3e50;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 5px;
                left: 10px;
            }

            /* 3. Campos de Entrada (General) */
            QLineEdit, QDateEdit {
                padding: 8px;
                font-size: 12pt;
                border: 1px solid #ced4da;
                border-radius: 4px;
                background-color: #ffffff;
            }
            QLineEdit:focus, QDateEdit:focus {
                border: 1px solid #4dabf7;
                background-color: #f0f7ff;
            }
            QLineEdit[readOnly="true"] {
                background-color: #e9ecef;
                color: #495057;
                font-weight: bold;
            }

            /* 4. Estilos para la Entrada Flotante (Etiqueta fija arriba) */
            EntradaFlotante, EntradaFlotanteFecha {
                margin-bottom: 2px;
            }
            EntradaFlotante QLineEdit, EntradaFlotanteFecha QDateEdit {
                font-size: 10pt; /* <--- AQUÍ CAMBIAS EL TAMAÑO DE LA LETRA/NÚMEROS */
                padding: 6px;
                border: 1px solid #ced4da;
                border-radius: 4px;
                background-color: #ffffff;
                min-height: 20px;
            }
            EntradaFlotante QLineEdit:focus {
                border: 1px solid #007bff;
                background-color: #ffffff;
            }

            /* 5. Tabla de Productos */
            QTableWidget {
                font-size: 8pt;
                background-color: #ffffff;
                border: 1px solid #dee2e6;
                gridline-color: #f1f3f5;
            }
            QHeaderView::section {
                background-color: #f1f3f5;
                font-size: 9pt;
                padding: 6px;
                border: none;
                border-bottom: 1px solid #dee2e6;
                font-weight: bold;
            }

            /* 6. Botones Personalizados */
            QPushButton {
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton[clase="btn_primario"] {
                background-color: #28a745; 
                color: white;
            }
            QPushButton[clase="btn_primario"]:hover {
                background-color: #218838;
            }
            QPushButton[clase="btn_secundario"] {
                background-color: #007bff; 
                color: white;
            }
            QPushButton[clase="btn_secundario"]:hover {
                background-color: #0069d9;
            }
            QPushButton[clase="btn_limpiar"] {
                background-color: #6c757d; 
                color: white;
            }
        """) 

    # =========================================================
    # LÓGICA Y FUNCIONALIDADES
    # =========================================================

    def cargar_numero_pedido(self):
        """Consulta segura a la BD para obtener el siguiente ID"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            cursor.execute("SELECT MAX(pedidoActual) FROM asignacionPedidos")
            resultado = cursor.fetchone()
            
            if resultado and resultado[0] is not None:
                siguiente_pedido = resultado[0] + 1
            else:
                siguiente_pedido = 1 
                
            self.entrada_id_pedido.setText(str(siguiente_pedido))
            conexion.close()
        except sqlite3.Error as e:
            print(f"Error BD en pedido: {e}")
            self.entrada_id_pedido.setText("Error BD")

    def actualizar_buscador_clientes(self):
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            conexion.row_factory = sqlite3.Row 
            cursor = conexion.cursor()
            
            # 1. CAMBIO AQUÍ: Usamos los nombres reales que vimos en tu imagen
            cursor.execute("SELECT numeroCedula, nombre, numeroCelular FROM clientes")
            clientes = cursor.fetchall()
            
            opciones_busqueda = []
            self.mapeo_clientes.clear()
            
            for cli in clientes:
                # 2. CAMBIO AQUÍ: Accedemos con los nombres correctos
                # Usamos .get() o el nombre exacto para evitar errores si hay nulos
                cedula = str(cli["numeroCedula"] if cli["numeroCedula"] else "").strip()
                nombre = str(cli["nombre"] if cli["nombre"] else "").strip()
                celular = str(cli["numeroCelular"] if cli["numeroCelular"] else "").strip()
                
                texto_mostrar = f"{cedula} | {nombre} | {celular}"
                opciones_busqueda.append(texto_mostrar)
                
                # Guardamos para el autocompletado posterior
                self.mapeo_clientes[texto_mostrar] = {
                    "cedula": cedula,  # Aquí puedes dejar la llave como "cedula" para no cambiar todo el código
                    "nombre": nombre,
                    "celular": celular
                }

            modelo = QStringListModel(opciones_busqueda)
            self.completer.setModel(modelo)
            
            conexion.close()
            print(f">>> Buscador actualizado: {len(opciones_busqueda)} clientes cargados con éxito.")
            
        except sqlite3.Error as e:
            print(f"!!! Error crítico al cargar clientes: {e}")

    def actualizar_buscador_generico(self, tabla_local, completer_widget):
        """Consulta una tabla específica y actualiza su autocompletador (QCompleter)."""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            # Insertamos el nombre de la tabla dinámicamente en la consulta
            cursor.execute(f"SELECT nombre FROM {tabla_local} WHERE nombre IS NOT NULL")
            resultados = cursor.fetchall()
            
            # Convertimos a lista
            opciones = [str(item[0]) for item in resultados]
            
            # Asignamos al completer que nos enviaron por parámetro
            modelo = QStringListModel(opciones)
            completer_widget.setModel(modelo)
            
            conexion.close()
        except sqlite3.Error as e:
            print(f"Error al cargar la tabla {tabla_local} para el buscador: {e}")

    def autocompletar_cliente(self, texto_seleccionado):
        datos = self.mapeo_clientes.get(texto_seleccionado)
        if datos:
            self.entrada_cedula.setText(datos["cedula"])
            self.entrada_nombre.setText(datos["nombre"])
            self.entrada_celular.setText(datos["celular"])
            self.entrada_busqueda_cliente.clear()
            self.prod_articulo.setFocus()

    def agregar_a_tabla(self):
        cant = self.prod_cantidad.text().strip()
        articulo = self.prod_articulo.text().strip()
        institucion = self.prod_institucion.text().strip()
        talla = self.prod_talla.text().strip()
        color = self.prod_color.text().strip()
        material = self.prod_material.text().strip()
        descripcion = self.prod_descripcion.text().strip()
        valor_raw = self.prod_valor.text().strip()

        fecha_obj = self.prod_fecha_entrega_item.date()
        fecha_emision_obj = self.fecha_emision.date()
        fecha_entrega_item_obj = self.prod_fecha_entrega_item.date()

        
        fecha_iso = fecha_obj.toString("yyyy-MM-dd") # Para SQL
        fecha_visual = fecha_obj.toString("dd/MM/yyyy") # Para la Tabla
        
        # QDateEdit ya asegura que la fecha sea una fecha de calendario válida
        fecha_ent = self.prod_fecha_entrega_item.date().toString("dd/MM/yyyy")

        # Variable booleana que controla si todo está correcto
        es_valido = True
        mensajes_error = []

        if fecha_entrega_item_obj < fecha_emision_obj:
            mensajes_error.append(f"- La fecha de entrega ({fecha_entrega_item_obj.toString('dd/MM/yyyy')}) "
                                  f"no puede ser anterior a la fecha de emisión ({fecha_emision_obj.toString('dd/MM/yyyy')}).")
            es_valido = False


        # --- 1. Validar Cantidad (entero y mayor a cero) ---
        if not cant.isdigit() or int(cant) <= 0:
            mensajes_error.append("- La cantidad debe ser un número entero mayor a 0.")
            es_valido = False

        # --- 2. Validar Descripción (no puede estar vacía) ---
        if not descripcion:
            mensajes_error.append("- La descripción no puede estar vacía.")
            es_valido = False

        # --- 3. Validar Precio (entero y mayor a cero) ---
        texto_limpio = valor_raw.replace("$", "").replace(".", "").replace(" ", "")
        if not texto_limpio.isdigit() or int(texto_limpio) <= 0:
            mensajes_error.append("- El precio debe ser un número mayor a $0.")
            es_valido = False

        # --- 4. Validar Existencia en BD (solo si se ingresó texto) ---
        if not articulo:
            mensajes_error.append("- El artículo es obligatorio.")
            es_valido = False
        elif not self.verificar_existe_db("articulos", articulo):
            mensajes_error.append(f"- El artículo '{articulo}' no existe. Presione '+' para agregarlo.")
            es_valido = False

        if not institucion:
            mensajes_error.append("- La institucion es obligatoria.")
            es_valido = False
        elif not self.verificar_existe_db("institucion", institucion):
            mensajes_error.append(f"- La institucion '{institucion}' no existe. Presione '+' para agregarla.")
            es_valido = False

        if not talla:
            mensajes_error.append("- La talla es obligatoria.")
            es_valido = False
        elif not self.verificar_existe_db("talla", talla):
            mensajes_error.append(f"- La talla '{talla}' no existe. Presione '+' para agregarla.")
            es_valido = False

        if not color:
            mensajes_error.append("- El color es obligatorio.")
            es_valido = False
        elif not self.verificar_existe_db("color", color):
            mensajes_error.append(f"- El color '{color}' no existe. Presione '+' para agregarla.")
            es_valido = False

        if not material:
            mensajes_error.append("- el material es obligatorio.")
            es_valido = False
        elif not self.verificar_existe_db("material", material):
            mensajes_error.append(f"- El material '{material}' no existe. Presione '+' para agregarla.")
            es_valido = False

        
        # ===============================================================
        # COMPROBACIÓN FINAL: ¿La variable booleana sigue siendo True?
        # ===============================================================
        if not es_valido:
            # Si hay errores, mostramos la lista y abortamos el guardado
            QMessageBox.warning(self, "Errores de Validación", "\n".join(mensajes_error))
            return

        # ===============================================================
        # SI TODO ES CORRECTO, SE AGREGA A LA TABLA
        # ===============================================================
        precio_unitario = int(texto_limpio)
        cant_numero = int(cant)
        subtotal = precio_unitario * cant_numero
        subtotal_formateado = f"${subtotal:,}".replace(",", ".")

        valores = [
            cant,
            articulo,
            institucion,
            talla,
            color,
            material,
            descripcion,
            fecha_visual,
            subtotal_formateado 
        ]

        fila_actual = self.tabla_productos.rowCount()
        self.tabla_productos.insertRow(fila_actual)

        for columna, valor in enumerate(valores):
            item = QTableWidgetItem(str(valor))

            if columna == 7:
                item.setData(Qt.ItemDataRole.UserRole, fecha_iso)

            if columna in [0, 3, 7, 8]: 
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_productos.setItem(fila_actual, columna, item)

        self.limpiar_campos_producto()
        self.calcular_totales()
        self.prod_articulo.setFocus()

    def verificar_existe_db(self, tabla, valor):
        """Verifica si un texto dado existe en la tabla local indicada."""
        # Si el campo está vacío, retornamos True para no arrojar error de existencia
        if not valor: 
            return True 
            
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            # Usamos LOWER para comparar sin importar mayúsculas/minúsculas
            cursor.execute(f"SELECT COUNT(*) FROM {tabla} WHERE LOWER(nombre) = LOWER(?)", (valor,))
            existe = cursor.fetchone()[0] > 0
            conexion.close()
            return existe
        except sqlite3.Error as e:
            print(f"Error al verificar en la tabla {tabla}: {e}")
            return False

    def calcular_totales(self):
        """Calcula el Total sumando la columna de la tabla, y resta el Abono para sacar el Debe"""
        total_suma = 0
        
        for fila in range(self.tabla_productos.rowCount()):
            item_valor = self.tabla_productos.item(fila, 8) # Columna SubTotal
            
            if item_valor:
                valor_texto = item_valor.text().replace("$", "").replace(".", "").strip()
                
                if valor_texto.isdigit():
                    # --- MODIFICACIÓN: Ya no multiplicamos por cantidad aquí porque ya es el Subtotal
                    total_suma += int(valor_texto) 

        abono = 0
        texto_abono = self.entrada_abono.text().replace("$", "").replace(".", "").strip()
        
        if texto_abono.isdigit():
            abono = int(texto_abono)

        debe = total_suma - abono

        self.lbl_total.setText(f"${total_suma:,}".replace(",", "."))
        self.lbl_debe.setText(f"${debe:,}".replace(",", "."))

    def limpiar_campos_producto(self):
        """Limpia específicamente los campos de la fila de productos"""
        campos = [self.prod_articulo, self.prod_institucion, self.prod_talla, 
                  self.prod_color, self.prod_material, 
                  self.prod_descripcion, self.prod_valor]
        for c in campos:
            c.clear()
            
        self.prod_cantidad.setText("1")
        self.prod_fecha_entrega_item.setDate(self.fecha_entrega.date())

    def limpiar_formulario(self):
        self.entrada_busqueda_cliente.clear()
        self.entrada_cedula.clear()
        self.entrada_nombre.clear()
        self.entrada_celular.clear()
        self.limpiar_campos_producto()
        self.tabla_productos.setRowCount(0)
        self.entrada_abono.clear()
        self.cargar_numero_pedido()
        self.calcular_totales()
    
    def formatear_moneda_en_linea(self, edit_widget):
        """Aplica formato de miles y signo pesos, eliminando caracteres no deseados."""
        # 1. Extraer solo los números del texto actual
        texto_original = edit_widget.text()
        texto_limpio = "".join(filter(str.isdigit, texto_original))
        
        if not texto_limpio:
            # Si el usuario borra todo, dejamos el campo limpio o vacío
            edit_widget.blockSignals(True)
            edit_widget.clear()
            edit_widget.blockSignals(False)
            return

        try:
            # 2. Convertir a entero y formatear
            valor = int(texto_limpio)
            # Formato: $ 1.234.567
            formateado = f"$ {valor:,}".replace(",", ".")
            
            # 3. Actualizar el widget bloqueando señales para evitar bucles infinitos
            edit_widget.blockSignals(True)
            edit_widget.setText(formateado)
            edit_widget.blockSignals(False)
            
        except ValueError:
            pass
    
    def cargar_producto_a_formulario(self, fila, columna):
        """Carga los datos al formulario, calcula el precio unitario y elimina la fila"""
        # Extraer los datos de la fila seleccionada
        cant = self.tabla_productos.item(fila, 0).text()
        articulo = self.tabla_productos.item(fila, 1).text()
        institucion = self.tabla_productos.item(fila, 2).text()
        talla = self.tabla_productos.item(fila, 3).text()
        color = self.tabla_productos.item(fila, 4).text()
        material = self.tabla_productos.item(fila, 5).text()
        descripcion = self.tabla_productos.item(fila, 6).text()
        fecha_ent = self.tabla_productos.item(fila, 7).text()
        
        subtotal_str = self.tabla_productos.item(fila, 8).text()

        # Volver a poner los datos en los campos de texto
        self.prod_cantidad.setText(cant)
        self.prod_articulo.setText(articulo)
        self.prod_institucion.setText(institucion)
        self.prod_talla.setText(talla)
        self.prod_color.setText(color)
        self.prod_material.setText(material)
        self.prod_descripcion.setText(descripcion)

        # Cargar la fecha al calendario
        fecha_qdate = QDate.fromString(fecha_ent, "dd/MM/yyyy")
        if fecha_qdate.isValid():
            self.prod_fecha_entrega_item.setDate(fecha_qdate)

        # LÓGICA DEL PRECIO: Dividir Subtotal entre Cantidad
        try:
            subtotal_num = int(subtotal_str.replace("$", "").replace(".", "").replace(" ", ""))
            cant_num = int(cant) if cant.isdigit() and int(cant) > 0 else 1
            
            precio_unitario = subtotal_num // cant_num  # División entera
            
            # Poner el precio formateado en su campo
            self.prod_valor.setText(f"$ {precio_unitario:,}".replace(",", "."))
        except ValueError:
            self.prod_valor.clear()

        # Eliminar la fila de la tabla para evitar duplicados al volver a guardar
        self.tabla_productos.removeRow(fila)
        
        # Actualizar el Total y el Debe ya que quitamos un producto
        self.calcular_totales()
        self.prod_articulo.setFocus()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def obtener_fecha_utc_iso(self):
        """
        Genera la fecha y hora en UTC absoluto (Cero diferencia).
        Este es el valor que se guarda en SQLite y se envía a Supabase.
        Retorna algo como: '2026-05-15T13:03:53.123456+00:00'
        """
        return datetime.now(timezone.utc).isoformat()

    # 2. FUNCIÓN PARA LA INTERFAZ GRÁFICA (Visualización)
    def convertir_utc_a_colombia(self, fecha_utc_str):
        """
        Toma el texto UTC de la base de datos y lo convierte a la 
        hora de Colombia para mostrarlo al usuario en la tabla de PyQt6.
        """
        if not fecha_utc_str:
            return ""
        
        # Convierte el string ISO a un objeto datetime
        fecha_utc = datetime.fromisoformat(fecha_utc_str)
        
        # Define la zona horaria de Colombia (UTC-5)
        zona_colombia = timezone(timedelta(hours=-5))
        
        # Aplica la zona y formatea para mostrar (Ej: '15/05/2026 08:03 AM')
        fecha_local = fecha_utc.astimezone(zona_colombia)
        return fecha_local.strftime("%d/%m/%Y %I:%M %p")

    def obtener_fecha_colombia(self):
        """Genera y devuelve la fecha/hora actual de Colombia (UTC-5) en formato ISO para la BD."""
        zona_colombia = timezone(timedelta(hours=-5))
        return datetime.now(zona_colombia).isoformat()
    
    def obtener_fechas_registro(self):
        """
        Retorna (fecha_creado, fecha_actualizacion) en formato UTC para que
        coincida con Supabase.
        """
        # Para la fecha corta (YYYY-MM-DD), la de hoy está bien si solo es visual.
        fecha_creado = date.today().isoformat()          
        
        # CAMBIO AQUÍ: Usamos datetime.now con timezone.utc
        fecha_actualizacion = self.obtener_fecha_utc_estandar() 
        
        return fecha_creado, fecha_actualizacion
    
    def guardar_dato_mantenimiento(self, tabla_local, endpoint_api, columna_id, nuevo_nombre, widget_ui, columna_id_nube=None):
        """Método genérico para guardar en cualquier tabla de mantenimiento (Local y Nube)."""
        
        # Si no le decimos un nombre distinto para la nube,es el mismo que el local
        if columna_id_nube is None:
            columna_id_nube = columna_id
            
        # ===================================================================
        # VERIFICACIÓN DE DUPLICADOS EN LA BASE DE DATOS LOCAL
        # ===================================================================
        try:
            conexion_check = sqlite3.connect(self.ruta_db_local)
            cursor_check = conexion_check.cursor()
            # Usamos LOWER para comparar sin importar mayúsculas o minúsculas
            consulta_check = f"SELECT COUNT(*) FROM {tabla_local} WHERE LOWER(nombre) = LOWER(?)"
            cursor_check.execute(consulta_check, (nuevo_nombre,))
            existe = cursor_check.fetchone()[0]
            conexion_check.close()

            if existe > 0:
                QMessageBox.warning(self, "Registro Duplicado", f"El valor '{nuevo_nombre}' ya existe.")
                return # Abortamos la operación, no se ejecuta el código de abajo
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error BD", f"Error al verificar duplicados: {e}")
            return
        # ===================================================================

        # 1. Generar UUID y Fechas
        nuevo_uuid = str(uuid.uuid4())
        fecha_creado, fecha_actualizacion = self.obtener_fechas_registro()

        try:
            # --- 1. GUARDAR EN SQLITE LOCAL ---
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            # Usamos el nombre local (ej. idInstitucion)
            query_insert = f"""
                INSERT INTO {tabla_local} ({columna_id}, creado, creadoPor, nombre, fechaUltimaActualizacion, sincronizado)
                VALUES (?, ?, ?, ?, ?, 0)
            """
            cursor.execute(query_insert, (nuevo_uuid, fecha_creado, self.id_usuario, nuevo_nombre, fecha_actualizacion))
            conexion.commit()

            # --- 2. INTENTAR GUARDAR EN SUPABASE (CON REQUESTS) ---
            guardado_en_nube = False
            try:
                from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
                
                url_endpoint = f"{CONFIG_URL}/{endpoint_api}"
                headers_api = {str(k): str(v) for k, v in CONFIG_HEADERS.items()}
                
                # Armamos el diccionario dinámicamente usando el nombre para la nube
                datos_api = {
                    columna_id_nube: nuevo_uuid, 
                    "creado": fecha_actualizacion,
                    "creadoPor": self.id_usuario,
                    "nombre": nuevo_nombre,
                    "fechaUltimaActualizacion": fecha_actualizacion
                }

                respuesta = requests.post(url_endpoint, headers=headers_api, json=datos_api, timeout=3)
                
                if respuesta.status_code == 201:
                    guardado_en_nube = True 
                else:
                    mensaje_error = f"Error Supabase ({respuesta.status_code}):\n{respuesta.text}"
                    print(mensaje_error)
                    QMessageBox.warning(self, "Error de Nube", mensaje_error)

            except (requests.ConnectionError, requests.Timeout):
                print(f"Sin internet: Guardado en Supabase pospuesto ({tabla_local}).")
            except Exception as e_supa:
                print(f"Error inesperado de red en {tabla_local}: {e_supa}")
            
            # --- 3. SI SE GUARDÓ EN LA NUBE, ACTUALIZAR LOCAL sincronizado A 1 ---
            if guardado_en_nube:
                query_update = f"UPDATE {tabla_local} SET sincronizado = 1 WHERE {columna_id} = ?"
                cursor.execute(query_update, (nuevo_uuid,))
                conexion.commit()

            conexion.close()

            # --- 4. ACTUALIZAR LA INTERFAZ ---
            widget_ui.setText(nuevo_nombre) 
            # Recargar el buscador correspondiente según lo que se acaba de guardar
            if tabla_local == "articulos":
                self.actualizar_buscador_generico("articulos", self.completer_articulo)
            elif tabla_local == "institucion":           
                self.actualizar_buscador_generico("institucion", self.completer_institucion)
            elif tabla_local == "talla":           
                self.actualizar_buscador_generico("talla", self.completer_talla)
            elif tabla_local == "color":           
                self.actualizar_buscador_generico("color", self.completer_color)
            elif tabla_local == "material":           
                self.actualizar_buscador_generico("material", self.completer_material)
            
            estado_sync = "y sincronizado en la nube." if guardado_en_nube else "(guardado localmente, pendiente de sincronizar)."
            QMessageBox.information(self, "Éxito", f"Registro '{nuevo_nombre}' creado {estado_sync}")
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error BD Local", f"No se pudo guardar en la tabla {tabla_local}: {e}")

        self.datos_actualizados.emit()


    def abrir_formulario_mantenimiento(self, tabla_nombre):
        """Abre el formulario, valida el nombre y llama al método genérico de guardado."""
        formulario = FormularioMantenimiento(tabla_nombre, self)
        
        if formulario.exec() == QDialog.DialogCode.Accepted:
            nuevo_nombre = formulario.input_nuevo.text().strip()
            
            if not nuevo_nombre:
                QMessageBox.warning(self, "Atención", "El nombre no puede estar vacío.")
                return

            # Dirigir el guardado según la opción seleccionada
            if tabla_nombre == "Artículo":
                self.guardar_dato_mantenimiento(
                    tabla_local="articulos",
                    endpoint_api="articulos",
                    columna_id="idArticulo",
                    nuevo_nombre=nuevo_nombre,
                    widget_ui=self.prod_articulo 
                )
            
            elif tabla_nombre == "Institución":
                self.guardar_dato_mantenimiento(
                    tabla_local="institucion",
                    endpoint_api="institucion",
                    columna_id="idInstitucion",       
                    nuevo_nombre=nuevo_nombre,
                    widget_ui=self.prod_institucion,
                    columna_id_nube="idInstitucion"   
                )
                
            elif tabla_nombre == "Talla":
                self.guardar_dato_mantenimiento(
                    tabla_local="talla",
                    endpoint_api="talla",
                    columna_id="idTalla",       
                    nuevo_nombre=nuevo_nombre,
                    widget_ui=self.prod_talla,
                    columna_id_nube="idTalla"  
                )

            elif tabla_nombre == "Color":
                self.guardar_dato_mantenimiento(
                    tabla_local="color",
                    endpoint_api="color",
                    columna_id="idColor",      
                    nuevo_nombre=nuevo_nombre,
                    widget_ui=self.prod_color,
                    columna_id_nube="idColor"   
                )

            elif tabla_nombre == "Material":
                self.guardar_dato_mantenimiento(
                    tabla_local="material",
                    endpoint_api="material",
                    columna_id="idMaterial",       
                    nuevo_nombre=nuevo_nombre,
                    widget_ui=self.prod_material,
                    columna_id_nube="idMaterial"   
                )


    def obtener_id_cliente_por_cedula(self, cedula):
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT idCliente FROM clientes WHERE numeroCedula = ?", (cedula,))
            resultado = cursor.fetchone()
            conexion.close()
            return resultado[0] if resultado else None
        except sqlite3.Error as e:
            print(f"Error al obtener cliente: {e}")
            return None
        

    def obtener_id_por_nombre(self, tabla, columna_id, nombre):
        """Busca el UUID de un elemento basado en su nombre para las llaves foráneas"""
        if not nombre: return None
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute(f"SELECT {columna_id} FROM {tabla} WHERE LOWER(nombre) = LOWER(?) LIMIT 1", (nombre,))
            resultado = cursor.fetchone()
            conexion.close()
            return resultado[0] if resultado else None
        except sqlite3.Error as e:
            print(f"Error al obtener ID de {tabla}: {e}")
            return None


    def obtener_ruta_pdf(self):
        """Consulta la tabla rutaAlmacenamiento para encontrar dónde guardar el PDF"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT ruta FROM rutaAlmacenamiento WHERE LOWER(nombre) = 'pedidos'")
            resultado = cursor.fetchone()
            conexion.close()
            
            if resultado and resultado[0]:
                ruta = resultado[0]
                if not os.path.exists(ruta):
                    os.makedirs(ruta) # Crea la carpeta si no existe
                return ruta
        except sqlite3.Error:
            pass
        
        # Ruta por defecto si no existe en la BD
        ruta_defecto = os.path.join(ruta_raiz, "pedidos")
        if not os.path.exists(ruta_defecto):
            os.makedirs(ruta_defecto)
        return ruta_defecto
    
    def solo_guardar(self, imprimir=False): 
        if self.tabla_productos.rowCount() == 0:
            QMessageBox.warning(self, "Atención", "No hay productos en el pedido.")
            return False
            
        cedula_cliente = self.entrada_cedula.text().strip()
        if not cedula_cliente:
            QMessageBox.warning(self, "Atención", "Debe seleccionar un cliente.")
            return False

        # --- NUEVA LÓGICA DE VALIDACIÓN DE ABONOS (40%) ---
        total_num = self.limpiar_monto(self.lbl_total.text())
        abono_num = self.limpiar_monto(self.entrada_abono.text())
        
        if abono_num > total_num:
            QMessageBox.warning(
                self, 
                "Error en el Abono", 
                f"El valor del abono (${abono_num:,.0f}) no puede ser mayor al valor total de la factura (${total_num:,.0f}).".replace(",", ".")
            )
            return False

        abono_minimo = total_num * 0.40
        self.pedido_autorizado = False  # Bandera para controlar la fecha y el WhatsApp
        
        if abono_num < abono_minimo:
            # 1. Creamos un QDialog en lugar de QMessageBox
            dialog = QDialog(self)
            dialog.setWindowTitle("Abono Insuficiente")
            dialog.setMinimumWidth(400) # Un poco de ancho para que se note la separación
            
            # 2. Layout principal (Vertical)
            layout_principal = QVBoxLayout(dialog)
            
            # Texto del mensaje
            texto_msg = f"El abono registrado (${abono_num:,.0f}) es inferior al 50% requerido (${abono_minimo:,.0f}).\n\n¿Desea continuar?"
            lbl_texto = QLabel(texto_msg)
            layout_principal.addWidget(lbl_texto)
            
            # 3. Layout para los botones (Horizontal)
            layout_botones = QHBoxLayout()
            
            # Crear los 3 botones
            btn_si = QPushButton("Sí")
            btn_no = QPushButton("No")
            btn_autorizado = QPushButton("Autorizado")
            
            # --- MODIFICACIÓN DE TAMAÑOS ---
            estilo_grande = "QPushButton { font-size: 16px; font-weight: bold; padding: 10px; min-width: 80px; }"
            btn_si.setStyleSheet(estilo_grande)
            btn_no.setStyleSheet(estilo_grande)
            
            estilo_pequeno = "QPushButton { font-size: 10px; padding: 4px; min-width: 60px; }"
            btn_autorizado.setStyleSheet(estilo_pequeno)
            # -------------------------------
            
            # 4. ACOMODAR LOS BOTONES: Izquierda y Derecha
            layout_botones.addWidget(btn_si)         # Izquierda
            layout_botones.addWidget(btn_no)         # Izquierda
            layout_botones.addStretch()              # ESPACIADOR INVISIBLE que empuja el resto a la derecha
            layout_botones.addWidget(btn_autorizado) # Derecha
            
            layout_principal.addLayout(layout_botones)
            
            # 5. Capturar la respuesta
            self._respuesta_dialogo = "no" # Por defecto "no" (por si cierran con la X de la ventana)
            
            def on_si():
                self._respuesta_dialogo = "si"
                dialog.accept()
                
            def on_no():
                self._respuesta_dialogo = "no"
                dialog.reject()
                
            def on_autorizado():
                self._respuesta_dialogo = "autorizado"
                dialog.accept()
                
            btn_si.clicked.connect(on_si)
            btn_no.clicked.connect(on_no)
            btn_autorizado.clicked.connect(on_autorizado)
            
            btn_no.setFocus() # Seleccionar 'No' por defecto
            
            # Ejecutar y esperar respuesta
            dialog.exec()
            
            # 6. Lógica de validación
            if self._respuesta_dialogo == "no":
                return False  # Se cancela el guardado
            elif self._respuesta_dialogo == "autorizado":
                self.pedido_autorizado = True  # Tratar como si tuviera abono completo
            elif self._respuesta_dialogo == "si":
                self.pedido_autorizado = False # Proceder pero ocultando fechas

        print(f"*** DEBUG: Intentando guardar Abono: {abono_num} (Tipo: {type(abono_num)})")
        
        # 1. Obtener ID del cliente y Rutas
        id_cliente = self.obtener_id_cliente_por_cedula(cedula_cliente)
        ruta_guardado = self.obtener_ruta_pdf()
        
        # 2. Generar UUIDs y Fechas
        id_pedido_uuid = str(uuid.uuid4())
        fecha_actual_col = self.obtener_fecha_colombia() # Formato ISO con UTC-5
        fecha_creado_iso = date.today().isoformat()      # Formato YYYY-MM-DD
       
        id_estado_inicial = self.obtener_id_por_nombre("estado", "idEstado", "Generado")
        if not id_estado_inicial:
            QMessageBox.critical(self, "Error de Datos", 
                "No se encontró el estado 'Generado' en la tabla local.\n"
                "Asegúrate de haber sincronizado la tabla de estados primero.")
            return False

        # Variable para controlar si guardamos la fecha basándonos en abono >= 40% o si fue autorizado
        abono_suficiente = (abono_num >= abono_minimo) or self.pedido_autorizado

        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()

            # --- A. CREAR EL NÚMERO DE PEDIDO REAL (CONSECUTIVO LOCAL) ---
            cursor.execute("""
                INSERT INTO asignacionPedidos (fechaCreacion, fechaUltimaActualizacion)
                VALUES (?, ?)
            """, (fecha_actual_col, fecha_actual_col))
            
            numero_pedido_real = cursor.lastrowid

            # --- B. GUARDAR EN TABLA PEDIDOS LOCAL ---
            cursor.execute("""
                INSERT INTO pedidos 
                (idPedido, creado, creadoPor, cliente, total, abono, fechaUltimaActualizacion, sincronizado, numeroPedido)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)
            """, (id_pedido_uuid, fecha_creado_iso, self.id_usuario, id_cliente, total_num, abono_num, fecha_actual_col, numero_pedido_real))

            # --- C. GUARDAR DETALLES (LOCAL Y PREPARAR NUBE) ---
            detalles_para_nube = []
            detalles_pdf = [] 
            
            for fila in range(self.tabla_productos.rowCount()):
                id_detalle_uuid = str(uuid.uuid4())
                cant = self.tabla_productos.item(fila, 0).text()
                articulo = self.tabla_productos.item(fila, 1).text()
                institucion = self.tabla_productos.item(fila, 2).text()
                talla = self.tabla_productos.item(fila, 3).text()
                color = self.tabla_productos.item(fila, 4).text()
                material = self.tabla_productos.item(fila, 5).text()
                desc = self.tabla_productos.item(fila, 6).text()
                
                item_fecha = self.tabla_productos.item(fila, 7)
                fecha_visual_tabla = item_fecha.text()
                
                # 1. Obtener la fecha ISO guardada internamente en la celda
                fecha_iso_celda = item_fecha.data(Qt.ItemDataRole.UserRole)
                
                # 2. Si por algún motivo no existe, la convertimos desde el texto visual
                if not fecha_iso_celda:
                    try:
                        fecha_dt = datetime.strptime(fecha_visual_tabla, "%d/%m/%Y")
                        fecha_iso_celda = fecha_dt.strftime("%Y-%m-%d")
                    except:
                        fecha_iso_celda = fecha_visual_tabla

                # 3. LÓGICA DE ABONOS Y FECHAS ACTUALIZADA
                if not abono_suficiente:
                    fecha_para_bd = None  # NULL en base de datos
                    fecha_para_pdf = ""   # Espacio en blanco en PDF
                else:
                    fecha_para_bd = fecha_iso_celda
                    fecha_para_pdf = fecha_visual_tabla

                # 4. Cálculos e IDs foráneos
                subtotal_str = self.tabla_productos.item(fila, 8).text()
                precio_u = float(subtotal_str.replace("$", "").replace(".", "")) / int(cant)
                
                id_art = self.obtener_id_por_nombre("articulos", "idArticulo", articulo)
                id_inst = self.obtener_id_por_nombre("institucion", "idInstitucion", institucion)
                id_talla = self.obtener_id_por_nombre("talla", "idTalla", talla)
                id_color = self.obtener_id_por_nombre("color", "idColor", color)
                id_mat = self.obtener_id_por_nombre("material", "idMaterial", material)

                # 5. Insertar detalle localmente
                cursor.execute("""
                    INSERT INTO detallePedidos 
                    (idDetallePedido, articulo, precio, institucion, talla, color, material, descripcion, nota, fechaUltimaActualizacion, fechaEntrega, pedido, estado, sincronizado)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """, (id_detalle_uuid, id_art, precio_u, id_inst, id_talla, id_color, id_mat, desc, "", fecha_actual_col, fecha_para_bd, id_pedido_uuid, id_estado_inicial))

                # 6. Preparar datos para Supabase
                detalles_para_nube.append({
                    "idDetallePedido": id_detalle_uuid, 
                    "articulo": id_art, 
                    "precio": precio_u,
                    "institucion": id_inst, 
                    "talla": id_talla, 
                    "color": id_color, 
                    "material": id_mat,
                    "descripcion": desc, 
                    "nota": "", 
                    "fechaUltimaActualizacion": fecha_actual_col, 
                    "fechaEntrega": fecha_para_bd, 
                    "pedido": id_pedido_uuid, 
                    "estado": id_estado_inicial 
                })

                # 7. Datos para el PDF
                detalles_pdf.append({
                    "cantidad": cant, "articulo": articulo, "institucion": institucion,
                    "talla": talla, "color": color, "material": material, 
                    "descripcion": desc, "precio": subtotal_str, 
                    "fecha_entrega": fecha_para_pdf
                })

            # --- D. INTENTAR GUARDAR EN LA NUBE (SUPABASE) ---
            guardado_nube = False
            
            # Preparamos el payload de la cabecera
            payload_pedido = {
                "idPedido": id_pedido_uuid, 
                "creado": fecha_creado_iso, 
                "creadoPor": self.id_usuario,
                "cliente": id_cliente, 
                "total": total_num, 
                "abono": abono_num, 
                "fechaUltimaActualizacion": fecha_actual_col,
                "numeroPedido": numero_pedido_real
            }

            try:
                # 1. Intentar enviar la Cabecera
                print("Enviando cabecera del pedido...")
                res_p = requests.post(f"{CONFIG_URL}/pedidos", headers=CONFIG_HEADERS, json=payload_pedido, timeout=5)
                
                if res_p.status_code not in [200, 201,204]:
                    print(f"❌ Error en Cabecera: Código {res_p.status_code}")
                else:
                    print("✅ Cabecera guardada correctamente.")

                # 2. Intentar enviar los Detalles
                print("Enviando detalles del pedido...")
                res_d = requests.post(f"{CONFIG_URL}/detallePedidos", headers=CONFIG_HEADERS, json=detalles_para_nube, timeout=7)
                
                if res_d.status_code not in [200, 201,204]:
                    print(f"❌ Error en Detalles: Código {res_d.status_code}")
                else:
                    print("✅ Detalles guardados correctamente.")

                # 3. Validar si AMBOS fueron exitosos
                if res_p.status_code in [200, 201, 204] and res_d.status_code in [200, 201,204]:
                    guardado_nube = True

            except requests.exceptions.Timeout:
                print("❌ Error: La conexión con la nube agotó el tiempo de espera (Timeout).")
            except requests.exceptions.ConnectionError:
                print("❌ Error: No se pudo establecer conexión. Revisa tu internet o la URL de la API.")
            except Exception as e:
                print(f"❌ Error inesperado en la nube: {type(e).__name__} - {e}")

            # --- E. ACTUALIZAR ESTADO DE SINCRONIZACIÓN SI ÉXITO ---
            if guardado_nube:
                cursor.execute("UPDATE pedidos SET sincronizado = 1 WHERE idPedido = ?", (id_pedido_uuid,))
                cursor.execute("UPDATE detallePedidos SET sincronizado = 1 WHERE pedido = ?", (id_pedido_uuid,))

            conexion.commit()
            conexion.close()

            # --- F. GENERAR PDF ---
            crear_pdf_pedido(
                ruta_guardado, str(numero_pedido_real), fecha_creado_iso, 
                self.entrada_nombre.text(), cedula_cliente, detalles_pdf, 
                self.lbl_total.text(), self.entrada_abono.text(), self.lbl_debe.text()
            )

            if imprimir:
                nombre_archivo = f"Pedido_{numero_pedido_real}.pdf" 
                ruta_pdf_completa = os.path.join(ruta_guardado, nombre_archivo)
                
                if os.path.exists(ruta_pdf_completa):
                    impresion_exitosa = False
                    
                    # Bucle que se repite hasta que el usuario confirme que se imprimió bien
                    while not impresion_exitosa:
                        try:
                            # 1. Enviar el documento a la impresora
                            if os.name == 'nt': 
                                os.startfile(ruta_pdf_completa, "print")
                            else:
                                import subprocess
                                subprocess.run(["lpr", ruta_pdf_completa])
                                
                            # 2. Mostrar el cuadro de diálogo personalizado en español
                            msg_box = QMessageBox(self)
                            msg_box.setWindowTitle("Confirmar Impresión")
                            msg_box.setText("¿El recibo se imprimió correctamente?")
                            msg_box.setIcon(QMessageBox.Icon.Question)
                            
                            # Crear botones con texto manual
                            btn_si = msg_box.addButton("Sí", QMessageBox.ButtonRole.YesRole)
                            btn_no = msg_box.addButton("No", QMessageBox.ButtonRole.NoRole)
                            
                            # Seleccionar el botón "Sí" por defecto
                            msg_box.setDefaultButton(btn_si)
                            
                            # Mostrar la ventana
                            msg_box.exec()
                            
                            # 3. Evaluar la respuesta del usuario
                            if msg_box.clickedButton() == btn_si:
                                impresion_exitosa = True  # Rompe el bucle y continúa al mensaje final
                            # Si es 'No', la variable sigue siendo False y el bucle vuelve a imprimir
                                
                        except Exception as e:
                            QMessageBox.warning(self, "Error de Impresión", f"Ocurrió un error al intentar mandar a la impresora: {e}")
                            break  # Salir del bucle si hay un error del sistema
                else:
                    QMessageBox.warning(self, "Error de Impresión", f"No se encontró el archivo PDF para imprimir en:\n{ruta_pdf_completa}")

            # --- G. MENSAJE FINAL Y LIMPIEZA ---
            msg_exito = f"Pedido N° {numero_pedido_real} guardado localmente."
            if guardado_nube:
                msg_exito += "\nSincronizado correctamente con la nube."
            else:
                msg_exito += "\nSin conexión: Pendiente por sincronizar."
                
            QMessageBox.information(self, "Éxito", f"{msg_exito}\n\nPDF generado en:\n{ruta_guardado}")
            self.limpiar_formulario()
            return True

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error BD", f"Error al guardar el pedido: {e}")
            return False

    def showEvent(self, event):
        """Este método se ejecuta automáticamente cada vez que la pestaña se muestra."""
        super().showEvent(event)
        # Llamamos a las funciones que recargan los datos de la BD
        self.actualizar_buscador_clientes()
        print("Datos de pedidos actualizados desde la base de datos.")

    def limpiar_monto(self, texto):
        """Elimina $, puntos, espacios y comas para dejar solo el número."""
        if not texto:
            return 0.0
        # filter(str.isdigit) se encarga de ignorar cualquier símbolo no numérico
        solo_numeros = "".join(filter(str.isdigit, texto))
        return float(solo_numeros) if solo_numeros else 0.0
    
    def configurar_paso_con_enter(self):
        # Lista de tus campos en orden
        campos = [
            self.entrada_busqueda_cliente,
            self.prod_cantidad.campo,
            self.prod_articulo.campo,
            self.prod_institucion.campo,
            self.prod_talla.campo,
            self.prod_color.campo,
            self.prod_material.campo,
            self.prod_descripcion.campo,
            self.prod_valor.campo
        ]

        for i in range(len(campos) - 1):
            # Conectamos cada campo al foco del siguiente
            campos[i].returnPressed.connect(campos[i+1].setFocus)
        
        # El último campo (Precio) al presionar Enter puede activar el botón Agregar
        self.prod_valor.campo.returnPressed.connect(self.agregar_a_tabla)

    def abrir_formulario_nuevo_cliente(self):
        """Abre la ventana flotante, guarda el nuevo cliente en BD (Local y Nube) y actualiza la pantalla."""
        formulario = FormularioNuevoCliente(self)
        
        if formulario.exec() == QDialog.DialogCode.Accepted:
            # Extraer los datos ya validados
            cedula = formulario.input_cedula.text().strip()
            nombre = formulario.input_nombre.text().strip().upper() # Guardar en mayúsculas (opcional)
            celular = formulario.input_celular.text().strip()

            try:
                conexion = sqlite3.connect(self.ruta_db_local)
                cursor = conexion.cursor()
                
                # Prevenir duplicados por número de cédula localmente
                cursor.execute("SELECT COUNT(*) FROM clientes WHERE numeroCedula = ?", (cedula,))
                if cursor.fetchone()[0] > 0:
                    QMessageBox.warning(self, "Duplicado", f"El cliente con cédula {cedula} ya está registrado.")
                    conexion.close()
                    return

                # Generar UUID y fechas para el cliente
                nuevo_uuid = str(uuid.uuid4())
                fecha_creado, fecha_actualizacion = self.obtener_fechas_registro()

                # --- 1. GUARDAR EN SQLITE LOCAL (Sincronizado = 0 por defecto) ---
                cursor.execute("""
                    INSERT INTO clientes (idCliente, numeroCedula, nombre, numeroCelular, creado, fechaUltimaActualizacion, sincronizado)
                    VALUES (?, ?, ?, ?, ?, ?, 0)
                """, (nuevo_uuid, cedula, nombre, celular, fecha_creado, fecha_actualizacion))
                
                conexion.commit()

                # --- 2. INTENTAR GUARDAR EN LA NUBE (SUPABASE) ---
                guardado_en_nube = False
                try:
                    url_endpoint = f"{CONFIG_URL}/clientes"
                    headers_api = {str(k): str(v) for k, v in CONFIG_HEADERS.items()}
                    
                    # Armamos el payload (Convertimos a int porque tu BD dice que son 'numeric')
                    datos_api = {
                        "idCliente": nuevo_uuid,
                        "numeroCedula": int(cedula), 
                        "numeroCelular": int(celular) if celular else None,
                        "nombre": nombre,
                        "fechaUltimaActualizacion": fecha_actualizacion,
                        "creadoPor": self.id_usuario,
                        "creado": fecha_actualizacion
                    }

                    respuesta = requests.post(url_endpoint, headers=headers_api, json=datos_api, timeout=3)
                    
                    if respuesta.status_code == 201:
                        guardado_en_nube = True 
                    else:
                        print(f"Error Supabase ({respuesta.status_code}):\n{respuesta.text}")

                except (requests.ConnectionError, requests.Timeout):
                    print("Sin internet: Guardado de cliente en Supabase pospuesto.")
                except Exception as e_supa:
                    print(f"Error inesperado de red en cliente: {e_supa}")
                
                # --- 3. SI SE GUARDÓ EN LA NUBE, ACTUALIZAR LOCAL A 1 ---
                if guardado_en_nube:
                    cursor.execute("UPDATE clientes SET sincronizado = 1 WHERE idCliente = ?", (nuevo_uuid,))
                    conexion.commit()

                conexion.close()

                # --- 4. ACTUALIZAR LA INTERFAZ ---
                estado_sync = "y sincronizado en la nube." if guardado_en_nube else "(guardado localmente, pendiente de sincronizar)."
                QMessageBox.information(self, "Éxito", f"Cliente '{nombre}' guardado correctamente {estado_sync}")
                
                # 1. Recargar el buscador de clientes
                self.actualizar_buscador_clientes()
                
                # 2. Autocompletar automáticamente las cajas de texto de la pantalla de pedidos
                self.entrada_cedula.setText(cedula)
                self.entrada_nombre.setText(nombre)
                self.entrada_celular.setText(celular)
                self.entrada_busqueda_cliente.clear()
                
                # 3. Pasar el foco al primer campo de producto
                self.prod_cantidad.setFocus()
                self.cliente_creado_signal.emit()

            except sqlite3.Error as e:
                QMessageBox.critical(self, "Error BD Local", f"No se pudo guardar el cliente: {e}")

    def enviar_por_whatsapp(self):
        # 1. Guardar variables ANTES de llamar a solo_guardar 
        nombre = self.entrada_nombre.text().strip()
        celular = self.entrada_celular.text().strip()
        num_pedido = self.entrada_id_pedido.text().strip()
        
        # Extraer montos para saber cómo formular el mensaje
        total_num = self.limpiar_monto(self.lbl_total.text())
        abono_num = self.limpiar_monto(self.entrada_abono.text())
        abono_minimo = total_num * 0.40
        
        # 2. Llamar a la función guardar (genera el PDF en BD e imprime)
        guardado_exitoso = self.solo_guardar()

        # 3. Si se guardó con éxito, formulamos el mensaje y abrimos WhatsApp
        if guardado_exitoso:
            # 1. Determinamos si pagó lo suficiente o si se pulsó el botón "Autorizado"
            abono_suficiente = (abono_num >= abono_minimo) or getattr(self, 'pedido_autorizado', False)

            # 2. Definimos el mensaje según el estado del abono
            if not abono_suficiente:
                mensaje = (f"Hola {nombre} tu pedido {num_pedido} ya fue generado.\n"
                           f"NOTA: el pedido se entregará 30 días después de realizar el abono correspondiente al 50%.")
            else:
                mensaje = f"Hola {nombre} tu pedido {num_pedido} ya fue generado, te estaremos informando cuando este disponible para la entrega."
            
            # 3. Validamos que exista el celular antes de continuar
            if not celular:
                QMessageBox.warning(self, "Sin celular", "El cliente no tiene un número de celular registrado.")
                return

            # 4. Limpiar el número y asegurar que tenga el código de país (57)
            celular_limpio = celular.replace("+", "").replace(" ", "").strip()
            if not celular_limpio.startswith("57"):
                celular_limpio = f"57{celular_limpio}"

            import urllib.parse
            from PyQt6.QtGui import QDesktopServices
            from PyQt6.QtCore import QUrl

            # 5. Codificar el texto para la URL
            mensaje_codificado = urllib.parse.quote(mensaje)

            # 6. Preparar las rutas: Protocolo nativo (App) y web (Respaldo)
            url_app = QUrl(f"whatsapp://send?phone={celular_limpio}&text={mensaje_codificado}")
            url_web = QUrl(f"https://wa.me/{celular_limpio}?text={mensaje_codificado}")

            # 7. Intentamos abrir primero la aplicación instalada
            exito_app = QDesktopServices.openUrl(url_app)

            # 8. Si el sistema operativo no encuentra la app instalada (devuelve False), usamos la web
            if not exito_app:
                QDesktopServices.openUrl(url_web)
                QMessageBox.information(self, "WhatsApp", "No se detectó la aplicación de escritorio. Se abrió WhatsApp Web.")

class FormularioNuevoCliente(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nuevo Cliente")
        self.setFixedSize(350, 260)
        self.setModal(True)

        self.setStyleSheet("""
            QDialog { background-color: #f8f9fa; }
            QLabel { font-weight: bold; color: #2c3e50; font-size: 11pt; margin-top: 5px; }
            QLineEdit { padding: 6px; border: 1px solid #ced4da; border-radius: 4px; font-size: 11pt;}
            QPushButton { padding: 6px; font-weight: bold; border-radius: 4px; color: white; font-size: 11pt;}
            QPushButton#btn_guardar { background-color: #28a745; }
            QPushButton#btn_guardar:hover { background-color: #218838; }
            QPushButton#btn_salir { background-color: #6c757d; }
            QPushButton#btn_salir:hover { background-color: #5a6268; }
        """)

        layout = QVBoxLayout(self)

        # Campos de entrada
        self.input_cedula = QLineEdit()
        self.input_cedula.setPlaceholderText("Ej: 1000111222")
        # Validador para que solo permita números en la cédula
        self.input_cedula.setValidator(QIntValidator(1, 2147483647))

        self.input_nombre = QLineEdit()
        self.input_nombre.setPlaceholderText("Nombre completo")

        self.input_celular = QLineEdit()
        self.input_celular.setPlaceholderText("Ej: 3001234567")
        self.input_celular.setMaxLength(10) # Limitar a 10 dígitos (Formato Colombia)

        layout.addWidget(QLabel("Cédula:"))
        layout.addWidget(self.input_cedula)
        layout.addWidget(QLabel("Nombre:"))
        layout.addWidget(self.input_nombre)
        layout.addWidget(QLabel("Celular:"))
        layout.addWidget(self.input_celular)

        layout.addStretch()

        # Botones
        layout_botones = QHBoxLayout()
        self.btn_guardar = QPushButton("Guardar")
        self.btn_guardar.setObjectName("btn_guardar")
        self.btn_guardar.clicked.connect(self.validar_y_aceptar)

        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setObjectName("btn_salir")
        self.btn_salir.clicked.connect(self.close)

        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_salir)

        layout.addLayout(layout_botones)

    def validar_y_aceptar(self):
        """Valida los datos antes de permitir cerrar el modal con éxito"""
        cedula = self.input_cedula.text().strip()
        nombre = self.input_nombre.text().strip()
        celular = self.input_celular.text().strip()

        # 1. Validar campos vacíos
        if not cedula or not nombre or not celular:
            QMessageBox.warning(self, "Atención", "Todos los campos (Cédula, Nombre, Celular) son obligatorios.")
            return

        # 2. Validar que el celular sea válido (solo números y 10 dígitos)
        if not celular.isdigit() or len(celular) < 10:
            QMessageBox.warning(self, "Atención", "Ingrese un número de celular válido de 10 dígitos.")
            return

        self.accept() # Si pasa las pruebas, cerramos el dialog con estado "Accepted"