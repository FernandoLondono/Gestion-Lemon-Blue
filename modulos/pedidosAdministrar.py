import sqlite3
from datetime import date, timezone
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                             QLineEdit, QPushButton, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QLabel, QComboBox, 
                             QGroupBox, QDateEdit, QRadioButton, QButtonGroup, 
                             QCompleter,QStyledItemDelegate)
from PyQt6.QtCore import Qt, QDate, QStringListModel
from PyQt6.QtCore import Qt, QDate
import os
import sys
import os
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime

class DelegadoCalendario(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QDateEdit(parent)
        editor.setCalendarPopup(True)
        editor.setDisplayFormat("dd-MM-yyyy")
        return editor

    def setModelData(self, editor, model, index):
        # Guardamos la nueva fecha como texto visual directo
        nueva_fecha = editor.date()
        model.setData(index, nueva_fecha.toString("dd-MM-yyyy"), Qt.ItemDataRole.DisplayRole)

    def setModelData(self, editor, model, index):
        nueva_fecha = editor.date()
        model.setData(index, nueva_fecha.toString("yyyy-MM-dd"), Qt.ItemDataRole.EditRole)
        model.setData(index, nueva_fecha.toString("dd-MM-yyyy"), Qt.ItemDataRole.DisplayRole)

if getattr(sys, 'frozen', False):
     ruta_raiz = os.path.dirname(sys.executable)
else:
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# =========================================================
# CLASES DE COMPONENTES VISUALES
# =========================================================

class EntradaFlotante(QWidget):
    def __init__(self, titulo, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0) 

        self.layout_titulo = QHBoxLayout()
        self.layout_titulo.setContentsMargins(0, 0, 0, 0)

        self.etiqueta = QLabel(titulo)
        self.etiqueta.setStyleSheet("""
            font-size: 9px; 
            color: #007bff; 
            font-weight: bold; 
            margin-left: 2px;
            text-transform: uppercase;
        """)
        
        self.layout_titulo.addWidget(self.etiqueta)
        self.layout_titulo.addStretch()

        self.campo = QLineEdit()

        self.layout.addLayout(self.layout_titulo)
        self.layout.addWidget(self.campo)

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def text(self): return self.campo.text()
    def setText(self, t): self.campo.setText(t)
    def clear(self): self.campo.clear()
    def setFocus(self): self.campo.setFocus()


class EntradaFlotanteFecha(QWidget):
    def __init__(self, titulo, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0) 

        self.etiqueta = QLabel(titulo)
        self.etiqueta.setStyleSheet("""
            font-size: 9px; 
            color: #007bff; 
            font-weight: bold; 
            margin-left: 2px;
            text-transform: uppercase;
        """)

        self.campo = QDateEdit()
        self.campo.setCalendarPopup(True) 
        
        self.layout.addWidget(self.etiqueta)
        self.layout.addWidget(self.campo)

    def date(self): return self.campo.date()
    def setDate(self, d): self.campo.setDate(d)


class EntradaFlotanteCombo(QWidget):
    def __init__(self, titulo, opciones=[], parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0) 

        self.etiqueta = QLabel(titulo)
        self.etiqueta.setStyleSheet("""
            font-size: 9px; 
            color: #007bff; 
            font-weight: bold; 
            margin-left: 2px;
            text-transform: uppercase;
        """)

        self.campo = QComboBox()
        self.campo.addItems(opciones)
        
        self.layout.addWidget(self.etiqueta)
        self.layout.addWidget(self.campo)

    def currentText(self): return self.campo.currentText()
    def setCurrentText(self, t): self.campo.setCurrentText(t)


# =========================================================
# CLASE PRINCIPAL: ADMINISTRAR PEDIDOS
# =========================================================

class PestañaPedidosAdministrar(QWidget):
    def __init__(self,id_usuario):
        super().__init__()
        self.id_usuario = id_usuario
        
        self.ruta_db_local = os.path.join(ruta_raiz, "lemon_blue.db")
        self.lista_estados = self.obtener_estados()

        self.configurar_interfaz()
        self.configurar_estilos()
        self.llenar_filtros_combobox()

    def obtener_lista_tabla(self, tabla):
        """Función genérica para obtener nombres de cualquier tabla paramétrica"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            # Seleccionamos el nombre de la tabla indicada
            cursor.execute(f"SELECT nombre FROM {tabla} WHERE nombre IS NOT NULL ORDER BY nombre ASC")
            datos = [fila[0] for fila in cursor.fetchall()]
            conexion.close()
            return datos
        except sqlite3.Error as e:
            print(f"Error al consultar tabla {tabla}: {e}")
            return []

    def llenar_filtros_combobox(self):
        """Carga los datos reales de la BD en los filtros de la interfaz"""
        
        # Diccionario que mapea el objeto combo con su respectiva tabla en la BD
        mapeo_combos = {
            self.filtro_articulo: "articulos",
            self.filtro_institucion: "institucion",
            self.filtro_talla: "talla",
            self.filtro_color: "color",
            self.filtro_material: "material"
        }

        for objeto_combo, nombre_tabla in mapeo_combos.items():
            # Obtener datos de la base de datos
            items_bd = self.obtener_lista_tabla(nombre_tabla)
            
            # Limpiar y recargar (agregando 'Todos' al inicio)
            objeto_combo.campo.clear()
            objeto_combo.campo.addItem("Todos")
            objeto_combo.campo.addItems(items_bd)


    def obtener_estados(self):
        """Consulta la tabla estado y retorna una lista de tuplas (idEstado, nombre)"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT idEstado, nombre FROM estado ORDER BY orden ASC")
            estados = cursor.fetchall()
            conexion.close()
            return estados
        except sqlite3.Error:
            return []
    
    def obtener_clientes(self):
        """Consulta la tabla clientes y retorna una lista de nombres"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT DISTINCT nombre FROM clientes WHERE nombre IS NOT NULL ORDER BY nombre")
            clientes = [fila[0] for fila in cursor.fetchall()]
            conexion.close()
            return clientes
        except sqlite3.Error:
            return []
        
        
    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        layout_principal.setSpacing(8) 
        layout_principal.setContentsMargins(10, 10, 10, 10) 

        # =========================================================
        # 1. SECCIÓN: FILTROS DE BÚSQUEDA
        # =========================================================
        grupo_filtros = QGroupBox("Filtros de Búsqueda")
        layout_filtros = QVBoxLayout()
        layout_filtros.setSpacing(5) 

        layout_filtros_superior = QHBoxLayout()
        
        self.filtro_cliente = EntradaFlotante("Cliente")
        self.filtro_cliente.setText("") # Lo iniciamos vacío
        self.filtro_cliente.campo.setPlaceholderText("Dejar vacío para ver Todos...")
        
        # Configurar el autocompletado
        lista_clientes = self.obtener_clientes()
        self.completer_clientes = QCompleter(lista_clientes, self)
        # Ignorar mayúsculas/minúsculas
        self.completer_clientes.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        # Que coincida si la letra está en cualquier parte del nombre (opcional, pero mejor UX)
        self.completer_clientes.setFilterMode(Qt.MatchFlag.MatchContains) 
        
        self.filtro_cliente.campo.setCompleter(self.completer_clientes)
        
        layout_filtros_superior.addWidget(self.filtro_cliente, 2)

        layout_radios = QVBoxLayout()
        layout_radios.setSpacing(2)
        self.radio_grupo = QButtonGroup(self)
        self.radio_fecha_pedido = QRadioButton("Fecha del pedido")
        self.radio_fecha_entrega = QRadioButton("Fecha de entrega")
        self.radio_fecha_pedido.setChecked(True) 
        
        self.radio_grupo.addButton(self.radio_fecha_pedido)
        self.radio_grupo.addButton(self.radio_fecha_entrega)
        
        layout_radios.addWidget(self.radio_fecha_pedido)
        layout_radios.addWidget(self.radio_fecha_entrega)
        layout_filtros_superior.addLayout(layout_radios, 1)

        layout_fechas = QVBoxLayout()
        layout_fechas.setSpacing(2)
        
        layout_desde = QHBoxLayout()
        layout_desde.addWidget(QLabel("Desde:"))
        self.filtro_fecha_desde = QDateEdit()
        self.filtro_fecha_desde.setCalendarPopup(True)
        self.filtro_fecha_desde.setDate(QDate.currentDate().addDays(-30)) 
        layout_desde.addWidget(self.filtro_fecha_desde)
        
        layout_hasta = QHBoxLayout()
        layout_hasta.addWidget(QLabel("Hasta:"))
        self.filtro_fecha_hasta = QDateEdit()
        self.filtro_fecha_hasta.setCalendarPopup(True)
        self.filtro_fecha_hasta.setDate(QDate.currentDate())
        layout_hasta.addWidget(self.filtro_fecha_hasta)
        
        layout_fechas.addLayout(layout_desde)
        layout_fechas.addLayout(layout_hasta)
        layout_filtros_superior.addLayout(layout_fechas, 1)

        layout_filtros.addLayout(layout_filtros_superior)

        layout_filtros_inferior = QHBoxLayout()
        opciones_vacias = ["Todos"]
        
        self.filtro_articulo = EntradaFlotanteCombo("Artículo", opciones_vacias)
        self.filtro_institucion = EntradaFlotanteCombo("Institución", opciones_vacias)
        self.filtro_talla = EntradaFlotanteCombo("Talla", opciones_vacias)
        self.filtro_color = EntradaFlotanteCombo("Color", opciones_vacias)
        self.filtro_material = EntradaFlotanteCombo("Material", opciones_vacias)
        nombres_estados = ["---seleccione---"] + [est[1] for est in self.lista_estados]
        self.filtro_estado = EntradaFlotanteCombo("Estado", nombres_estados)

        layout_filtros_inferior.addWidget(self.filtro_articulo)
        layout_filtros_inferior.addWidget(self.filtro_institucion)
        layout_filtros_inferior.addWidget(self.filtro_talla)
        layout_filtros_inferior.addWidget(self.filtro_color)
        layout_filtros_inferior.addWidget(self.filtro_material)
        layout_filtros_inferior.addWidget(self.filtro_estado)

        layout_filtros.addLayout(layout_filtros_inferior)
        grupo_filtros.setLayout(layout_filtros)
        layout_principal.addWidget(grupo_filtros)

        # =========================================================
        # 2. SECCIÓN: TABLA DE PEDIDOS
        # =========================================================
        self.tabla_pedidos = QTableWidget()
        # 11 Columnas en total (Sin la de acciones, sumando Institución)
        self.tabla_pedidos.setColumnCount(12) 
        
        # Encabezados actualizados
        encabezados = [
            "N° Pedido", "Nombre", "Cantidad", "Artículo", "Institución", 
            "Color", "Talla", "Material", "Descripción", "Nota","Entrega", "Estado"
        ]
        self.tabla_pedidos.setHorizontalHeaderLabels(encabezados)
        self.delegado_fecha = DelegadoCalendario()
        self.tabla_pedidos.setItemDelegateForColumn(10, self.delegado_fecha)
        self.tabla_pedidos.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla_pedidos.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        
        # Ajuste de tamaño de columnas
        header = self.tabla_pedidos.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.resizeSection(0, 70)   # N° Pedido
        header.resizeSection(1, 150)  # Nombre
        header.resizeSection(2, 60)   # Cantidad
        header.resizeSection(3, 120)  # Artículo
        header.resizeSection(4, 120)  # Institución
        header.resizeSection(5, 70)   # Color
        header.resizeSection(6, 50)   # Talla
        header.resizeSection(7, 80)   # Material
        header.setSectionResizeMode(8, QHeaderView.ResizeMode.Stretch) # Descripción (se estira)
        header.resizeSection(9, 150)  # Nota
        header.resizeSection(10, 90)
        header.resizeSection(10, 100) # Estado (ComboBox)

        layout_principal.addWidget(self.tabla_pedidos)

        # =========================================================
        # 3. SECCIÓN: BOTONES DE ACCIÓN (Debajo de la tabla)
        # =========================================================
        layout_botones = QHBoxLayout()
        layout_botones.addStretch() # Empuja los botones hacia la derecha
        
        self.btn_actualizar = QPushButton("Actualizar Cambios")
        self.btn_actualizar.setProperty("clase", "btn_actualizar")
        self.btn_actualizar.clicked.connect(self.actualizar_masivo)
        
        self.btn_imprimir = QPushButton("Imprimir Seleccionado")
        self.btn_imprimir.setProperty("clase", "btn_imprimir")
        self.btn_imprimir.clicked.connect(self.imprimir_pedido)
        
        layout_botones.addWidget(self.btn_actualizar)
        layout_botones.addWidget(self.btn_imprimir)
        
        layout_principal.addLayout(layout_botones)

        self.setLayout(layout_principal)

        # =========================================================
        # 4. CONECTAR EVENTOS DE LOS FILTROS
        # =========================================================
        # Conectar los ComboBox
        self.filtro_estado.campo.currentTextChanged.connect(self.cargar_datos_tabla)
        self.filtro_articulo.campo.currentTextChanged.connect(self.cargar_datos_tabla)
        self.filtro_institucion.campo.currentTextChanged.connect(self.cargar_datos_tabla)
        self.filtro_talla.campo.currentTextChanged.connect(self.cargar_datos_tabla)
        self.filtro_color.campo.currentTextChanged.connect(self.cargar_datos_tabla)
        self.filtro_material.campo.currentTextChanged.connect(self.cargar_datos_tabla)

        # Conectar las Fechas
        self.filtro_fecha_desde.dateChanged.connect(self.cargar_datos_tabla)
        self.filtro_fecha_hasta.dateChanged.connect(self.cargar_datos_tabla)

        # Conectar los RadioButtons
        self.radio_fecha_pedido.toggled.connect(self.ajustar_rango_fechas)
        self.radio_fecha_entrega.toggled.connect(self.ajustar_rango_fechas)

        # Conectar el campo de texto del Cliente (busca mientras escribes)
        self.filtro_cliente.campo.textChanged.connect(self.cargar_datos_tabla)

        # Cargar los datos iniciales
        self.cargar_datos_tabla()

    def cargar_datos_tabla(self):
        self.tabla_pedidos.setRowCount(0)

        estado = self.filtro_estado.currentText()

        # REGLA OBLIGATORIA: Si no se ha seleccionado un estado válido, no actualizamos
        if estado == "---seleccione---":
            return 

        cliente = self.filtro_cliente.text().strip()
        fecha_desde = self.filtro_fecha_desde.date().toString("yyyy-MM-dd")
        fecha_hasta = self.filtro_fecha_hasta.date().toString("yyyy-MM-dd")
        filtrar_por_entrega = self.radio_fecha_entrega.isChecked()
        
        articulo = self.filtro_articulo.currentText()
        institucion = self.filtro_institucion.currentText()
        talla = self.filtro_talla.currentText()
        color = self.filtro_color.currentText()
        material = self.filtro_material.currentText()

        # Usamos LEFT JOIN estado e ON d.estado = e.idEstado
        query = """
            SELECT 
                p.numeroPedido, 
                cl.nombre as cliente, 
                '1' as cantidad, 
                a.nombre as articulo, 
                i.nombre as institucion, 
                c.nombre as color, 
                t.nombre as talla, 
                m.nombre as material, 
                d.descripcion, 
                d.nota, 
                e.nombre as estado, 
                d.fechaEntrega,
                d.pedido 
            FROM detallePedidos d
            INNER JOIN pedidos p ON d.pedido = p.idPedido
            LEFT JOIN clientes cl ON p.cliente = cl.idCliente
            LEFT JOIN articulos a ON d.articulo = a.idArticulo
            LEFT JOIN institucion i ON d.institucion = i.idInstitucion
            LEFT JOIN color c ON d.color = c.idColor
            LEFT JOIN talla t ON d.talla = t.idTalla
            LEFT JOIN material m ON d.material = m.idMaterial
            LEFT JOIN estado e ON d.estado = e.idEstado
            WHERE 1=1
        """
        
        parametros = []

        if cliente: 
            query += " AND cl.nombre LIKE ?"
            parametros.append(f"%{cliente}%")

        if filtrar_por_entrega:
            query += " AND date(d.fechaEntrega) >= date(?) AND date(d.fechaEntrega) <= date(?)"
        else:
            query += " AND date(p.creado) >= date(?) AND date(p.creado) <= date(?)"
        
        parametros.extend([fecha_desde, fecha_hasta])

        if articulo and articulo != "Todos":
            query += " AND a.nombre = ?"
            parametros.append(articulo)

        if institucion and institucion != "Todos":
            query += " AND i.nombre = ?"
            parametros.append(institucion)

        if talla and talla != "Todos":
            query += " AND t.nombre = ?"
            parametros.append(talla)

        if color and color != "Todos":
            query += " AND c.nombre = ?"
            parametros.append(color)

        if material and material != "Todos":
            query += " AND m.nombre = ?"
            parametros.append(material)

        # Ahora filtramos por e.nombre en vez de d.estado
        query += " AND e.nombre = ?"
        parametros.append(estado)

        query += " ORDER BY date(d.fechaEntrega) ASC"

        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute(query, parametros)
            filas = cursor.fetchall()

            for datos in filas:
                datos_sanitizados = ["" if x is None else x for x in datos]
                self.agregar_fila_tabla(*datos_sanitizados)

            conexion.close()
            
        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error BD", f"No se pudo cargar: {e}")

    def configurar_estilos(self):
        self.setStyleSheet("""
            QWidget { 
                background-color: #f8f9fa; 
                font-family: 'Segoe UI', Arial, sans-serif; 
                font-size: 10pt; 
                color: #333; 
            }
            QGroupBox { 
                background-color: #ffffff; 
                border: 1px solid #dee2e6; 
                border-radius: 6px; 
                margin-top: 10px; 
                padding-top: 10px;
                font-weight: bold; 
                color: #2c3e50; 
            }
            QGroupBox::title { 
                subcontrol-origin: margin; 
                subcontrol-position: top left; 
                padding: 0 5px; 
                left: 10px; 
            }
            
            QLineEdit, QDateEdit, QComboBox { 
                padding: 4px; 
                font-size: 9pt; 
                border: 1px solid #ced4da; 
                border-radius: 4px; 
                background-color: #ffffff; 
                min-height: 22px;
            }
            QLineEdit:focus, QDateEdit:focus, QComboBox:focus { 
                border: 1px solid #4dabf7; 
                background-color: #f0f7ff; 
            }
            
            QRadioButton { 
                font-weight: normal; 
                font-size: 9pt; 
                color: #495057;
            }
            QRadioButton::indicator {
                width: 12px;
                height: 12px;
                border-radius: 6px;
                border: 2px solid #adb5bd;
                background-color: white;
            }
            QRadioButton::indicator:checked {
                background-color: #007bff;
                border: 2px solid #007bff;
            }
            QRadioButton:checked {
                color: #007bff;
                font-weight: bold;
            }

            QTableWidget { 
                font-size: 8pt; 
                background-color: #ffffff; 
                border: 1px solid #dee2e6; 
                gridline-color: #f1f3f5; 
            }
            QTableWidget::item:selected {
                background-color: #cce5ff;
                color: #004085;
            }
            QHeaderView::section { 
                background-color: #f1f3f5; 
                font-size: 8pt; 
                padding: 4px; 
                border: none; 
                border-bottom: 1px solid #dee2e6; 
                font-weight: bold; 
            }
            
            QPushButton { 
                padding: 8px 16px; 
                border-radius: 4px; 
                font-weight: bold; 
                font-size: 9pt;
            }
            QPushButton[clase="btn_actualizar"] { 
                background-color: #28a745; 
                color: white; 
                border: none;
            }
            QPushButton[clase="btn_actualizar"]:hover { 
                background-color: #218838; 
            }
            QPushButton[clase="btn_imprimir"] { 
                background-color: #17a2b8; 
                color: white; 
                border: none;
            }
            QPushButton[clase="btn_imprimir"]:hover { 
                background-color: #138496; 
            }
        """)

    # =========================================================
    # LÓGICA DE TABLA Y EVENTOS
    # =========================================================

    def agregar_fila_tabla(self, n_pedido, nombre, cantidad, articulo, institucion, color, talla, material, descripcion, nota, estado_actual, fecha_entrega, id_pedido_uuid):
        row = self.tabla_pedidos.rowCount()
        self.tabla_pedidos.insertRow(row)

        def crear_item_readonly(texto):
            item = QTableWidgetItem(str(texto))
            item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
            return item

        item_numero_pedido = crear_item_readonly(n_pedido)
        item_numero_pedido.setData(Qt.ItemDataRole.UserRole, id_pedido_uuid)
        self.tabla_pedidos.setItem(row, 0, item_numero_pedido)
        
        self.tabla_pedidos.setItem(row, 1, crear_item_readonly(nombre))
        self.tabla_pedidos.setItem(row, 2, crear_item_readonly(cantidad))
        self.tabla_pedidos.setItem(row, 3, crear_item_readonly(articulo))
        self.tabla_pedidos.setItem(row, 4, crear_item_readonly(institucion))
        self.tabla_pedidos.setItem(row, 5, crear_item_readonly(color))
        self.tabla_pedidos.setItem(row, 6, crear_item_readonly(talla))
        self.tabla_pedidos.setItem(row, 7, crear_item_readonly(material))
        self.tabla_pedidos.setItem(row, 8, crear_item_readonly(descripcion))

        item_nota = QTableWidgetItem(str(nota))
        item_nota.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)
        item_nota.setData(Qt.ItemDataRole.UserRole, nota)
        self.tabla_pedidos.setItem(row, 9, item_nota)

        # Columna 10: fecha de entrega
        fecha_bd = str(fecha_entrega).strip() if fecha_entrega else ""
        fecha_iso_limpia = ""
        fecha_visual = ""

        try:
            if fecha_bd:
                parte_fecha = fecha_bd.split()[0]
                partes = parte_fecha.split("-")
                if len(partes) == 3:
                    fecha_obj = QDate(int(partes[0]), int(partes[1]), int(partes[2]))
                    if fecha_obj.isValid():
                        fecha_iso_limpia = fecha_obj.toString("yyyy-MM-dd")
                        fecha_visual = fecha_obj.toString("dd-MM-yyyy")
        except Exception:
            pass

        item_fecha = QTableWidgetItem()

        if fecha_visual:
            item_fecha.setText(fecha_visual) # Fuerza a mostrar dd-MM-yyyy en la tabla
        else:
            item_fecha.setText(fecha_bd) # Fallback
            fecha_iso_limpia = fecha_bd

        # Guardamos el formato yyyy-MM-dd oculto en UserRole para actualizar_masivo
        item_fecha.setData(Qt.ItemDataRole.UserRole, fecha_iso_limpia)
        item_fecha.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable)
        self.tabla_pedidos.setItem(row, 10, item_fecha)
        # ========================================================
        
         # columna 11 :estado       
        combo_estado = QComboBox()
        # Llenamos el combo con los estados de la base de datos
        for id_estado, nombre_estado in self.lista_estados:
            # Añade el nombre visible, y guarda el UUID como dato oculto (userData)
            combo_estado.addItem(nombre_estado, id_estado) 
            
        if estado_actual:
            combo_estado.setCurrentText(estado_actual)

        # Guardamos datos originales y el ID del pedido como propiedades del widget
        combo_estado.setProperty("id_original", combo_estado.currentData())
        combo_estado.setProperty("id_pedido_uuid", id_pedido_uuid)
        
        # guarda automaticamente el estado
        #combo_estado.currentIndexChanged.connect(self.actualizar_estado_individual)

        self.tabla_pedidos.setCellWidget(row, 11, combo_estado)

    def actualizar_masivo(self):
        """Revisa toda la tabla y guarda cambios en Local y Nube. Maneja estados Empacado y Entregado."""
        import requests
        import webbrowser
        import urllib.parse
        from datetime import datetime,timezone
        from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

        cambios = []
        ahora = datetime.now()
        # Formato de fecha para auditoría
        fecha_auditoria = ahora.strftime("%Y-%m-%d %H:%M:%S")

        for row in range(self.tabla_pedidos.rowCount()):
            id_pedido_uuid = self.tabla_pedidos.item(row, 0).data(Qt.ItemDataRole.UserRole)
            numero_pedido = self.tabla_pedidos.item(row, 0).text()
            articulo = self.tabla_pedidos.item(row, 3).text()
            
            # Verificar Nota
            item_nota = self.tabla_pedidos.item(row, 9)
            nota_actual = item_nota.text()
            nota_original = item_nota.data(Qt.ItemDataRole.UserRole)
            
            # Verificar Estado
            combo = self.tabla_pedidos.cellWidget(row, 11)
            id_estado_actual = combo.currentData()
            id_estado_original = combo.property("id_original")
            estado_texto = combo.currentText().strip().lower()

            # Verificar Fecha
            item_fecha = self.tabla_pedidos.item(row, 10)
            fecha_original = item_fecha.data(Qt.ItemDataRole.UserRole)
            texto_visual = item_fecha.text()
            fecha_obj = QDate.fromString(texto_visual, "dd-MM-yyyy")
            
            fecha_actual = fecha_obj.toString("yyyy-MM-dd") if fecha_obj.isValid() else texto_visual

            if nota_actual != nota_original or id_estado_actual != id_estado_original or fecha_actual != fecha_original:
                cambios.append({
                    "id": id_pedido_uuid,
                    "numeroPedido": numero_pedido,
                    "articulo": articulo,
                    "nota": nota_actual,
                    "fechaEntrega": fecha_actual,
                    "estado": id_estado_actual,
                    "estado_texto": estado_texto,
                    "estado_cambio": id_estado_actual != id_estado_original
                })

        if not cambios:
            QMessageBox.information(self, "Sin cambios", "No se detectaron modificaciones.")
            return

        exitos_nube = 0
        errores_red = False

        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()

            for c in cambios:
                # 1. Preparar campos de auditoría según el estado
                params_local = [c['nota'], c['estado'], c['fechaEntrega'], fecha_auditoria]
                extra_query = ""
                payload_nube = {
                    "nota": c['nota'],
                    "estado": c['estado'],
                    "fechaEntrega": c['fechaEntrega'],
                    "fechaUltimaActualizacion": fecha_auditoria
                }

                if c['estado_cambio']:
                    if c['estado_texto'] == "empacado":
                        extra_query = ", empacadoFecha=?, empacadoPor=?"
                        params_local.extend([fecha_auditoria, self.id_usuario])
                        payload_nube["empacadoFecha"] = fecha_auditoria
                        payload_nube["empacadoPor"] = self.id_usuario
                    elif c['estado_texto'] == "entregado":
                        # Al entregar, la fecha de entrega oficial pasa a ser hoy
                        fecha_hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                        extra_query = ", entregadoFecha=?, entregadoPor=?, fechaEntrega=?"
                        params_local.extend([fecha_auditoria, self.id_usuario, fecha_hoy])
                        payload_nube["entregadoFecha"] = fecha_auditoria
                        payload_nube["entregadoPor"] = self.id_usuario
                        payload_nube["fechaEntrega"] = fecha_hoy

                # Guardar en Local
                query_update = f"UPDATE detallePedidos SET nota=?, estado=?, fechaEntrega=?, fechaUltimaActualizacion=?, sincronizado=0 {extra_query} WHERE pedido=?"
                params_local.append(c['id'])
                cursor.execute(query_update, params_local)

                # 2. Intentar guardar en la Nube
                try:
                    url = f"{CONFIG_URL}/detallePedidos?pedido=eq.{c['id']}"
                    resp = requests.patch(url, headers=CONFIG_HEADERS, json=payload_nube, timeout=4)
                    if resp.status_code in [200, 204]:
                        cursor.execute("UPDATE detallePedidos SET sincronizado=1 WHERE pedido=?", (c['id'],))
                        exitos_nube += 1
                except:
                    errores_red = True

                # 3. LÓGICA DE WHATSAPP
                if c['estado_cambio']:
                    # CORRECCIÓN: numeroCelular en lugar de telefono
                    cursor.execute("""
                        SELECT cl.numeroCelular, cl.nombre 
                        FROM pedidos p 
                        JOIN clientes cl ON p.cliente = cl.idCliente 
                        WHERE p.idPedido = ?
                    """, (c['id'],))
                    
                    resultado = cursor.fetchone()
                    if resultado and resultado[0]:
                        telefono = str(resultado[0])
                        nombre = resultado[1] if resultado[1] else "Cliente"
                        mensaje = ""

                        if c['estado_texto'] == "empacado":
                            mensaje = f"Hola {nombre}, tu articulo {c['articulo']} del pedido {c['numeroPedido']}, se encuentra disponible para la entrega, por favor acerquese al almacen lemon blue en la Calle 29 # 30 - 24, en el horario de lunes a viernes de 11 am a 5 pm !buen dia¡."
                        elif c['estado_texto'] == "entregado":
                            mensaje = f"Hola {nombre} tu articulo {c['articulo']} del pedido {c['numeroPedido']} ya fue entregado, !gracias por elegirnos¡"

                        if mensaje:
                            msg_codificado = urllib.parse.quote(mensaje)
                            webbrowser.open(f"whatsapp://send?phone={telefono}&text={msg_codificado}")

            conexion.commit()
            conexion.close()

            msg = f"Se procesaron {len(cambios)} cambios localmente.\n"
            msg += f"✅ {exitos_nube} sincronizados con la nube." if not errores_red else "⚠️ Algunos cambios quedaron pendientes de red."
            QMessageBox.information(self, "Proceso Completado", msg)
            self.cargar_datos_tabla()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error crítico al guardar: {e}")
            
    def actualizar_pedido(self):
        fila = self.tabla_pedidos.currentRow()
        
        if fila < 0:
            QMessageBox.warning(self, "Aviso", "Por favor, seleccione un pedido en la tabla para actualizar.")
            return

        try:
            n_pedido_visible = self.tabla_pedidos.item(fila, 0).text()
            id_pedido_uuid = self.tabla_pedidos.item(fila, 0).data(Qt.ItemDataRole.UserRole)
            nota_nueva = self.tabla_pedidos.item(fila, 9).text()
            
            combo = self.tabla_pedidos.cellWidget(fila, 11)
            estado_nuevo_nombre = combo.currentText()
            # Obtenemos el UUID oculto del estado para enviarlo al UPDATE
            estado_nuevo_id = combo.currentData() 

            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            # Guardamos usando estado_nuevo_id (el UUID), no el nombre
            cursor.execute("UPDATE detallePedidos SET nota=?, estado=? WHERE pedido=?", 
                           (nota_nueva, estado_nuevo_id, id_pedido_uuid))
            conexion.commit()
            conexion.close()

            QMessageBox.information(self, "Éxito", f"Pedido {n_pedido_visible} actualizado correctamente.\nNota: {nota_nueva}\nEstado: {estado_nuevo_nombre}")
            
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Ocurrió un error al actualizar: {e}")

    def actualizar_todo(self):
        cambios = []
        filas_afectadas = 0

        # 1. Identificar cambios
        for row in range(self.tabla_pedidos.rowCount()):
            id_detalle = self.tabla_pedidos.item(row, 0).data(Qt.ItemDataRole.UserRole)
            
            # Verificar Nota
            item_nota = self.tabla_pedidos.item(row, 9)
            nota_actual = item_nota.text()
            nota_original = item_nota.data(Qt.ItemDataRole.UserRole)

            # Verificar Estado
            combo_estado = self.tabla_pedidos.cellWidget(row, 11)
            id_estado_actual = combo_estado.currentData()
            id_estado_original = combo_estado.property("id_original")

            if nota_actual != nota_original or id_estado_actual != id_estado_original:
                cambios.append({
                    "id": id_detalle,
                    "nota": nota_actual,
                    "estado": id_estado_actual,
                    "row": row
                })

        if not cambios:
            QMessageBox.information(self, "Aviso", "No se detectaron cambios para actualizar.")
            return

        # 2. Actualizar en Local (SQLite)
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            fecha_actualizacion = self.obtener_fecha_utc_estandar()

            for cambio in cambios:
                cursor.execute("""
                    UPDATE detallePedidos 
                    SET nota = ?, estado = ?, fechaUltimaActualizacion = ?, sincronizado = 0 
                    WHERE idDetallePedido = ?
                """, (cambio['nota'], cambio['estado'], fecha_actualizacion, cambio['id']))
            
            conexion.commit()
            conexion.close()
        except Exception as e:
            QMessageBox.critical(self, "Error Local", f"Error al guardar en SQLite: {e}")
            return

        # 3. Intentar actualizar en Supabase
        # Asumiendo que tienes una variable self.supabase ya inicializada
        exito_nube = True
        try:
            for cambio in cambios:
                # Actualización en Supabase
                self.supabase.table("detallePedidos").update({
                    "nota": cambio['nota'],
                    "estado": cambio['estado'],
                    "fechaUltimaActualizacion": "now()" # O la fecha que prefieras
                }).eq("idDetallePedido", cambio['id']).execute()
                
                # Si la nube responde bien, marcamos como sincronizado en local
                self.marcar_sincronizado_local(cambio['id'])
        except Exception as e:
            exito_nube = False
            print(f"Error sincronización: {e}")

        # 4. Feedback al usuario y refrescar datos originales
        msg = f"Se actualizaron {len(cambios)} registros en local."
        if exito_nube:
            msg += "\nSincronización con la nube exitosa."
        else:
            msg += "\n⚠️ No se pudo sincronizar con la nube (se hará luego automáticamente)."
        
        QMessageBox.information(self, "Proceso Finalizado", msg)
        self.cargar_datos_tabla() # Recargar para resetear estados originales

    def marcar_sincronizado_local(self, id_detalle):
        try:
            conn = sqlite3.connect(self.ruta_db_local)
            conn.execute("UPDATE detallePedidos SET sincronizado = 1 WHERE idDetallePedido = ?", (id_detalle,))
            conn.commit()
            conn.close()
        except: pass


    def obtener_ruta_almacenamiento(self):
        """Consulta la tabla rutaAlmacenamiento para obtener el destino de los informes"""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            # Buscamos la ruta configurada para informes
            cursor.execute("SELECT ruta FROM rutaAlmacenamiento WHERE nombre = 'informes' LIMIT 1")
            resultado = cursor.fetchone()
            conexion.close()
            return resultado[0] if resultado else os.path.join(os.path.expanduser("~"), "Documents")
        except:
            return os.path.join(os.path.expanduser("~"), "Documents")

    def imprimir_pedido(self):
        # 1. IMPORTAR TU ARCHIVO INDEPENDIENTE (Asegúrate de que el nombre del archivo sea el correcto)
        # Por ejemplo, si tu archivo se llama generarPdfInformePedidos.py:
        from modulos.generarPdfInformePedidos import crear_pdf_documento
        from datetime import datetime
        
        filas = self.tabla_pedidos.rowCount()
        if filas == 0:
            QMessageBox.warning(self, "Aviso", "No hay datos en la tabla para imprimir.")
            return

        # 2. Configurar nombres y rutas
        ruta_carpeta = self.obtener_ruta_almacenamiento()
        tipo_op = "ENTREGA" if self.radio_fecha_entrega.isChecked() else "PEDIDO"
        nombre_archivo = f"Reporte_General_{tipo_op}_{datetime.now().strftime('%H%M%S')}.pdf"

        # 3. Encabezados separados (Descripción y Nota en columnas distintas)
        encabezados_pdf = [
            "N°", "Cliente", "Cant.", "Artículo", "Institución", 
            "Talla", "Color", "Descripción", "Nota", "Entrega", "Estado"
        ]

        # 4. Recolectar datos de la tabla
        datos_recolectados = []
        for row in range(filas):
            combo_estado = self.tabla_pedidos.cellWidget(row, 11)
            estado_texto = combo_estado.currentText() if combo_estado else ""

            datos_recolectados.append([
                self.tabla_pedidos.item(row, 0).text(),  # N°
                self.tabla_pedidos.item(row, 1).text(),  # Cliente
                self.tabla_pedidos.item(row, 2).text(),  # Cantidad
                self.tabla_pedidos.item(row, 3).text(),  # Artículo
                self.tabla_pedidos.item(row, 4).text(),  # Institución
                self.tabla_pedidos.item(row, 6).text(),  # Talla
                self.tabla_pedidos.item(row, 5).text(),  # Color
                self.tabla_pedidos.item(row, 8).text(),  # DESCRIPCIÓN (Col 8)
                self.tabla_pedidos.item(row, 9).text(),  # NOTA (Col 9)
                self.tabla_pedidos.item(row, 10).text(), # Entrega
                estado_texto                             # Estado
            ])

        # 5. Llamar a tu archivo independiente
        subtitulo = f"Periodo: {self.filtro_fecha_desde.date().toString('dd-MM-yyyy')} al {self.filtro_fecha_hasta.date().toString('dd-MM-yyyy')}"
        
        ruta_final = crear_pdf_documento(
            ruta_destino=ruta_carpeta, 
            nombre_archivo=nombre_archivo, 
            titulo_principal=f"REPORTE GENERAL DE {tipo_op}S", 
            subtitulo=subtitulo, 
            datos=datos_recolectados, 
            encabezados=encabezados_pdf
        )

        # 6. Abrir (Imprimir) el PDF
        if ruta_final and os.path.exists(ruta_final):
            os.startfile(ruta_final)
        else:
            QMessageBox.critical(self, "Error", "El archivo PDF no se pudo generar o localizar.")
            
    def ajustar_rango_fechas(self):
        """Ajusta los calendarios dependiendo de si buscamos pasado (pedidos) o futuro (entregas)"""
        # Desconectar temporalmente para no disparar cargar_datos_tabla dos veces
        self.filtro_fecha_desde.dateChanged.disconnect(self.cargar_datos_tabla)
        self.filtro_fecha_hasta.dateChanged.disconnect(self.cargar_datos_tabla)

        if self.radio_fecha_entrega.isChecked():
            # Si buscamos entregas, miramos desde hoy hasta 30 días en el futuro
            self.filtro_fecha_desde.setDate(QDate.currentDate())
            self.filtro_fecha_hasta.setDate(QDate.currentDate().addDays(30))
        else:
            # Si buscamos pedidos, miramos desde hace 30 días hasta hoy
            self.filtro_fecha_desde.setDate(QDate.currentDate().addDays(-30))
            self.filtro_fecha_hasta.setDate(QDate.currentDate())

        # Volver a conectar
        self.filtro_fecha_desde.dateChanged.connect(self.cargar_datos_tabla)
        self.filtro_fecha_hasta.dateChanged.connect(self.cargar_datos_tabla)
        
        # Actualizar la tabla con las nuevas fechas
        self.cargar_datos_tabla()

    def showEvent(self, event):
        """Este evento se dispara cada vez que entras a esta pestaña"""
        super().showEvent(event)
        # Recargamos los filtros (Institución, Artículo, etc.) desde la BD
        self.llenar_filtros_combobox()
        self.radio_fecha_entrega.setChecked(True)

    def actualizar_estado_individual(self):
        """Actualiza el estado de un pedido específico inmediatamente al cambiar el ComboBox"""
        import requests
        from datetime import datetime,timezone
        
        # Importamos tus credenciales globales
        from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS

        combo = self.sender()
        if not combo:
            return

        id_pedido_uuid = combo.property("id_pedido_uuid")
        estado_nuevo_id = combo.currentData()
        estado_original_id = combo.property("id_original")

        if estado_nuevo_id == estado_original_id:
            return

        # Generamos las fechas con el mismo formato de tu login
        fecha_estandar = self.obtener_fecha_utc_estandar()
        fecha_local = fecha_estandar
        fecha_nube = fecha_estandar

        # ==========================================
        # 1. ACTUALIZAR EN LOCAL (SQLite)
        # ==========================================
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            cursor.execute("""
                UPDATE detallePedidos 
                SET estado = ?, fechaUltimaActualizacion = ?, sincronizado = 0 
                WHERE pedido = ?
            """, (estado_nuevo_id, fecha_local, id_pedido_uuid))
            
            conexion.commit()
            conexion.close()
            
        except Exception as e:
            QMessageBox.critical(self, "Error Local", f"No se pudo actualizar en SQLite: {e}")
            # Si falla, devolvemos el selector a su estado anterior visualmente
            combo.blockSignals(True)
            combo.setCurrentIndex(combo.findData(estado_original_id))
            combo.blockSignals(False)
            return

        # ==========================================
        # 2. ACTUALIZAR EN LA NUBE (Vía requests)
        # ==========================================
        try:
            # Endpoint filtrado por el ID del pedido
            url = f"{CONFIG_URL}/detallePedidos?pedido=eq.{id_pedido_uuid}"
            
            datos_nube = {
                "estado": estado_nuevo_id,
                "fechaUltimaActualizacion": fecha_nube
            }

            resp = requests.patch(url, headers=CONFIG_HEADERS, json=datos_nube, timeout=3)

            if resp.status_code in [200, 204]:
                # Éxito: Actualizamos la variable interna para detectar futuros cambios
                combo.setProperty("id_original", estado_nuevo_id)
                
                # Forzamos el marcado de sincronizado en local
                try:
                    conn = sqlite3.connect(self.ruta_db_local)
                    conn.execute("UPDATE detallePedidos SET sincronizado = 1 WHERE pedido = ?", (id_pedido_uuid,))
                    conn.commit()
                    conn.close()
                except Exception:
                    pass
            else:
                QMessageBox.warning(self, "Error de Nube", f"El estado se guardó en local, pero la nube rechazó el cambio:\n{resp.text}")
                
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            # Modo offline: actualizamos la variable interna de todas formas para no trabar al usuario
            print("📡 Sin conexión. Estado guardado en local, pendiente sincronizar.")
            combo.setProperty("id_original", estado_nuevo_id)
            
        except Exception as e:
            QMessageBox.critical(self, "Error Inesperado", f"Ocurrió un problema de red: {e}")

    
    def generar_pdf_pedidos(self, nombre_archivo, titulo_informe, subtitulo, datos_tabla, encabezados):
        """
        Genera un PDF con todos los datos de la tabla.
        """
        try:
            # Configuración del documento en horizontal (landscape)
            doc = SimpleDocTemplate(nombre_archivo, pagesize=landscape(letter), 
                                leftMargin=10, rightMargin=10, topMargin=20, bottomMargin=20)
            elementos = []
            estilos = getSampleStyleSheet()

            # 1. Título con fecha actual
            fecha_actual = datetime.now().strftime("%d-%m-%Y")
            titulo_texto = f"<b>{titulo_informe} - {fecha_actual}</b>"
            elementos.append(Paragraph(titulo_texto, estilos['Title']))
            
            # 2. Subtítulo (Filtros)
            elementos.append(Paragraph(subtitulo, estilos['Normal']))
            elementos.append(Spacer(1, 15))

            # 3. Preparar Datos (Encabezados + Filas)
            tabla_data = [encabezados] + datos_tabla

            # 4. Crear Tabla de ReportLab
            # Ajustamos anchos de columnas proporcionalmente (opcional)
            t = Table(tabla_data, repeatRows=1)

            # 5. Estilo Profesional
            estilo_tabla = TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#007bff")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ])
            t.setStyle(estilo_tabla)

            elementos.append(t)
            doc.build(elementos)
            return True
        except Exception as e:
            print(f"Error al generar PDF: {e}")
            return False
        
    def actualizar_lista_clientes(self):
        """Actualiza el autocompletado cuando se crea un cliente nuevo en otra pestaña"""
        # 1. Volvemos a consultar la base de datos
        nueva_lista = self.obtener_clientes()
        
        # 2. Creamos un nuevo modelo de texto con la lista actualizada
        nuevo_modelo = QStringListModel(nueva_lista)
        
        # 3. Le pasamos el nuevo modelo al completer que ya existe en la interfaz
        self.completer_clientes.setModel(nuevo_modelo)