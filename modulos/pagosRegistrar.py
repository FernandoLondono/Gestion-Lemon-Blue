import sqlite3
import uuid
import os
import sys
import requests
import subprocess
import webbrowser
from datetime import datetime, timezone
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, 
                             QLineEdit, QPushButton, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QLabel, QGroupBox, 
                             QDateEdit)
from PyQt6.QtCore import Qt, QDate
from .generarReciboPago import generar_pdf_recibo

if getattr(sys, 'frozen', False):
     ruta_raiz = os.path.dirname(sys.executable)
else:
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Importamos la configuración de Supabase
try:
    from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
except ImportError:
    CONFIG_URL = ""
    CONFIG_HEADERS = {}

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

    def text(self): return self.campo.text()
    def setText(self, t): self.campo.setText(t)
    def clear(self): self.campo.clear()
    def setFocus(self): self.campo.setFocus()
    def setEnabled(self, state): self.campo.setEnabled(state)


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
        # Mostrar formato visual dd-mm-yyyy en la UI
        self.campo.setDisplayFormat("dd-MM-yyyy")
        self.campo.setDate(QDate.currentDate())
        
        self.layout.addWidget(self.etiqueta)
        self.layout.addWidget(self.campo)


    def date(self): return self.campo.date()
    def setDate(self, d): self.campo.setDate(d)
    def resetToCurrent(self): self.campo.setDate(QDate.currentDate())


# =========================================================
# CLASE PRINCIPAL: REGISTRAR PAGOS
# =========================================================

class PestañaPagosRegistrar(QWidget):
    def __init__(self, id_usuario, nombre_usuario):
        super().__init__()
        self.id_usuario = id_usuario
        self.nombre_usuario = nombre_usuario
        self.ruta_db_local = os.path.join(ruta_raiz, "lemon_blue.db")
        
        # Variables de estado
        self.id_pedido_seleccionado = None
        self.saldo_pendiente = 0.0
        self.total_pedido = 0.0

        self.configurar_interfaz()
        self.configurar_estilos()

    
    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        layout_principal.setSpacing(15) 
        layout_principal.setContentsMargins(15, 15, 15, 15)

        # =========================================================
        # 1. SECCIÓN: BÚSQUEDA
        # =========================================================
        self.input_busqueda = EntradaFlotante("Buscar por Nombre, Teléfono o Cédula")
        self.input_busqueda.campo.setPlaceholderText("Escriba para buscar...")
        self.input_busqueda.campo.textChanged.connect(self.buscar_pedidos)
        
        # Se agrega primero al layout principal para que quede arriba de todo
        layout_principal.addWidget(self.input_busqueda)

        # =========================================================
        # 2. SECCIÓN: FORMULARIO DE PAGO (Parte Superior)
        # =========================================================
        grupo_formulario = QGroupBox("Datos del Pago")
        layout_formulario = QGridLayout()
        layout_formulario.setSpacing(10)

        # Controlar anchos proporcionales de columnas (0=Pedido, 1=Cédula, 2=Cliente, 3=Saldo)
        layout_formulario.setColumnStretch(0, 1) # Más pequeño
        layout_formulario.setColumnStretch(1, 2) # Intermedio
        layout_formulario.setColumnStretch(2, 4) # Más grande
        layout_formulario.setColumnStretch(3, 2) # Intermedio

        self.info_pedido = EntradaFlotante("Pedido N°")
        self.info_pedido.setEnabled(False)
        self.info_cedula = EntradaFlotante("Cédula")
        self.info_cedula.setEnabled(False)
        self.info_cliente = EntradaFlotante("Cliente")
        self.info_cliente.setEnabled(False)
        self.info_saldo = EntradaFlotante("Saldo Pendiente ($)")
        self.info_saldo.setEnabled(False)
        self.info_saldo.campo.setStyleSheet("color: red; font-weight: bold;")

        self.input_valor = EntradaFlotante("Valor a Pagar ($)")
        self.input_valor.campo.textEdited.connect(self.formatear_moneda_cop)
        
        self.input_fecha = EntradaFlotanteFecha("Fecha del Pago")
        
        # Botones de Acción
        self.btn_limpiar = QPushButton("Limpiar Todo")
        self.btn_limpiar.setProperty("clase", "btn_secundario")
        self.btn_limpiar.clicked.connect(self.limpiar_formulario)

        self.btn_guardar = QPushButton("Solo Guardar")
        self.btn_guardar.setProperty("clase", "btn_primario")
        self.btn_guardar.clicked.connect(lambda: self.procesar_pago(accion="guardar"))
        self.btn_guardar.setEnabled(False) 

        self.btn_enviar = QPushButton("Enviar")
        self.btn_enviar.setProperty("clase", "btn_primario")
        self.btn_enviar.clicked.connect(lambda: self.procesar_pago(accion="enviar"))
        self.btn_enviar.setEnabled(False) 

        self.btn_imprimir = QPushButton("Imprimir")
        self.btn_imprimir.setProperty("clase", "btn_accion")
        self.btn_imprimir.clicked.connect(lambda: self.procesar_pago(accion="imprimir"))
        self.btn_imprimir.setEnabled(False)

        # Layout para los botones (Fila 2)
        layout_botones = QHBoxLayout()
        layout_botones.setSpacing(10)
        layout_botones.addWidget(self.btn_limpiar)
        layout_botones.addWidget(self.btn_guardar)
        layout_botones.addWidget(self.btn_enviar)
        layout_botones.addWidget(self.btn_imprimir)
        layout_botones.addStretch() # Empuja todos los botones hacia la izquierda para que queden juntos

        # Ubicación en la cuadrícula
        layout_formulario.addWidget(self.info_pedido, 0, 0)
        layout_formulario.addWidget(self.info_cedula, 0, 1)
        layout_formulario.addWidget(self.info_cliente, 0, 2)
        layout_formulario.addWidget(self.info_saldo, 0, 3)

        layout_formulario.addWidget(self.input_valor, 1, 0, 1, 2)
        layout_formulario.addWidget(self.input_fecha, 1, 2, 1, 2)
        
        layout_formulario.addLayout(layout_botones, 2, 0, 1, 4)

        grupo_formulario.setLayout(layout_formulario)
        layout_principal.addWidget(grupo_formulario)

        # =========================================================
        # 3. SECCIÓN: tabla de pedidos (Parte Inferior)
        # =========================================================
        grupo_busqueda = QGroupBox("Buscar Pedidos")
        layout_busqueda = QVBoxLayout()

        # Tabla de resultados (7 columnas)
        self.tabla_resultados = QTableWidget()
        self.tabla_resultados.setColumnCount(7)
        self.tabla_resultados.setHorizontalHeaderLabels(["N° Pedido", "Cédula", "Cliente", "Teléfono", "Total", "Abonado", "Saldo"])
        self.tabla_resultados.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabla_resultados.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tabla_resultados.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_resultados.cellDoubleClicked.connect(self.seleccionar_pedido)

        header = self.tabla_resultados.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch) # El nombre del cliente toma el espacio restante
        
        layout_busqueda.addWidget(self.tabla_resultados)
        grupo_busqueda.setLayout(layout_busqueda)
        
        layout_principal.addWidget(grupo_busqueda)
        self.setLayout(layout_principal)


    def configurar_estilos(self):
        self.setStyleSheet("""
            QWidget { background-color: #f8f9fa; font-family: 'Segoe UI', Arial, sans-serif; font-size: 10pt; color: #333; }
            QGroupBox { background-color: #ffffff; border: 1px solid #dee2e6; border-radius: 6px; margin-top: 10px; padding-top: 15px; font-weight: bold; color: #2c3e50; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top left; padding: 0 5px; left: 10px; }
            QLineEdit, QDateEdit { padding: 5px; font-size: 9pt; border: 1px solid #ced4da; border-radius: 4px; background-color: #ffffff; min-height: 25px; }
            QLineEdit:focus, QDateEdit:focus { border: 1px solid #4dabf7; background-color: #f0f7ff; }
            QLineEdit:disabled { background-color: #e9ecef; color: #6c757d; font-weight: bold; }
            QTableWidget { font-size: 9pt; background-color: #ffffff; border: 1px solid #dee2e6; gridline-color: #f1f3f5; }
            QTableWidget::item:selected { background-color: #cce5ff; color: #004085; }
            QHeaderView::section { background-color: #f1f3f5; padding: 4px; border: none; border-bottom: 1px solid #dee2e6; font-weight: bold; }
            
            /* Estilos de botones */
           QPushButton[clase="btn_accion"] { background-color: #28a745; color: white; border: none; padding: 8px 16px; border-radius: 4px; font-weight: bold; }
            QPushButton[clase="btn_accion"]:hover { background-color: #218838; }
            QPushButton[clase="btn_accion"]:disabled { background-color: #6c757d; }
            
            QPushButton[clase="btn_primario"] { background-color: #007bff; color: white; border: none; padding: 8px 16px; border-radius: 4px; font-weight: bold; }
            QPushButton[clase="btn_primario"]:hover { background-color: #0069d9; }
            QPushButton[clase="btn_primario"]:disabled { background-color: #6c757d; }
            
            QPushButton[clase="btn_secundario"] { background-color: #6c757d; color: white; border: none; padding: 8px 16px; border-radius: 4px; font-weight: bold; }
            QPushButton[clase="btn_secundario"]:hover { background-color: #5a6268; }
            QPushButton[clase="btn_secundario"]:disabled { background-color: #ced4da; }
        """)

    def formatear_moneda_cop(self, texto):
        numeros = ''.join(filter(str.isdigit, texto))
        
        if not numeros:
            self.input_valor.campo.blockSignals(True)
            self.input_valor.campo.clear()
            self.input_valor.campo.blockSignals(False)
            return

        valor_entero = int(numeros)
        texto_formateado = f"$ {valor_entero:,}".replace(",", ".")

        self.input_valor.campo.blockSignals(True)
        self.input_valor.campo.setText(texto_formateado)
        self.input_valor.campo.blockSignals(False)

    def buscar_pedidos(self):
        texto = self.input_busqueda.text().strip()
        self.tabla_resultados.setRowCount(0)

        if not texto:
            return

        # Se agregó cl.numeroCedula a la consulta SELECT
        query = """
            SELECT p.idPedido, p.numeroPedido, cl.numeroCedula, cl.nombre, cl.numeroCelular, p.total, p.abono
            FROM pedidos p
            LEFT JOIN clientes cl ON p.cliente = cl.idCliente
            WHERE (cl.nombre LIKE ? OR cl.numeroCelular LIKE ? OR cl.numeroCedula LIKE ?)
            ORDER BY p.numeroPedido DESC LIMIT 50
        """
        texto_like = f"%{texto}%"
        parametros = [texto_like, texto_like, texto_like]

        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute(query, parametros)
            filas = cursor.fetchall()
            conexion.close()

            for datos in filas:
                id_pedido, num_pedido, cedula, cliente, telefono, total, abono = datos
                
                total = float(total) if total else 0.0
                abono = float(abono) if abono else 0.0
                saldo = total - abono

                if saldo <= 0:
                    continue

                row = self.tabla_resultados.rowCount()
                self.tabla_resultados.insertRow(row)

                item_num = QTableWidgetItem(str(num_pedido))
                item_num.setData(Qt.ItemDataRole.UserRole, str(id_pedido)) 
                
                self.tabla_resultados.setItem(row, 0, item_num)
                self.tabla_resultados.setItem(row, 1, QTableWidgetItem(str(cedula or "")))
                self.tabla_resultados.setItem(row, 2, QTableWidgetItem(str(cliente or "")))
                self.tabla_resultados.setItem(row, 3, QTableWidgetItem(str(telefono or "")))
                self.tabla_resultados.setItem(row, 4, QTableWidgetItem(f"{total:,.2f}"))
                self.tabla_resultados.setItem(row, 5, QTableWidgetItem(f"{abono:,.2f}"))
                self.tabla_resultados.setItem(row, 6, QTableWidgetItem(f"{saldo:,.2f}"))

        except sqlite3.Error as e:
            QMessageBox.critical(self, "Error BD", f"No se pudo realizar la búsqueda: {e}")

    def seleccionar_pedido(self, row, column):
        item_num = self.tabla_resultados.item(row, 0)
        self.id_pedido_seleccionado = item_num.data(Qt.ItemDataRole.UserRole)
        
        num_pedido = item_num.text()
        cedula = self.tabla_resultados.item(row, 1).text()
        cliente = self.tabla_resultados.item(row, 2).text()
        
        # OJO: Los índices de total y saldo se desplazaron +1 por la nueva columna Cédula
        total_str = self.tabla_resultados.item(row, 4).text().replace(',', '')
        saldo_str = self.tabla_resultados.item(row, 6).text().replace(',', '')
        
        self.total_pedido = float(total_str)
        self.saldo_pendiente = float(saldo_str)
        self.telefono_cliente = self.tabla_resultados.item(row, 3).text()

        self.info_pedido.setText(num_pedido)
        self.info_cedula.setText(cedula)
        self.info_cliente.setText(cliente)
        self.info_saldo.setText(f"{self.saldo_pendiente:,.2f}")
        
        self.input_valor.clear()
        self.input_fecha.resetToCurrent()
        
        self.btn_guardar.setEnabled(True)
        self.btn_enviar.setEnabled(True)
        self.btn_imprimir.setEnabled(True)
        self.input_valor.setFocus()

    def procesar_pago(self, accion="guardar"):
        if not self.id_pedido_seleccionado:
            return

        valor_texto = self.input_valor.text().strip()
        valor_limpio = ''.join(filter(str.isdigit, valor_texto))
        
        if not valor_limpio:
            QMessageBox.warning(self, "Error", "Ingrese un valor numérico válido para el pago.")
            return

        try:
            valor_pago = float(valor_limpio)
        except ValueError:
            QMessageBox.warning(self, "Error", "Ingrese un valor numérico válido para el pago.")
            return

        if valor_pago <= 0:
            QMessageBox.warning(self, "Error", "El pago debe ser mayor a cero.")
            return

        if valor_pago > self.saldo_pendiente:
            QMessageBox.warning(self, "Error", f"El valor ingresado excede el saldo pendiente.\nSaldo máximo a pagar: ${self.saldo_pendiente:,.2f}")
            return

        # ==========================================
        # 1. GUARDADO EN BASE DE DATOS (Local)
        # ==========================================
        nuevo_id_pago = str(uuid.uuid4())
        fecha_auditoria = self.obtener_fecha_utc_estandar()
        fecha_db = self.input_fecha.date().toString("yyyy-MM-dd") 
        fecha_recibo = self.input_fecha.date().toString("dd-MM-yyyy") # Para el PDF

        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            
            cursor.execute("""
                INSERT INTO pagos (idPago, creado, creadoPor, valor, fechaPago, pedido, fechaUltimaActualizacion)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (nuevo_id_pago, fecha_auditoria, self.id_usuario, valor_pago, fecha_db, self.id_pedido_seleccionado, fecha_auditoria))

            cursor.execute("""
                UPDATE pedidos 
                SET abono = COALESCE(abono, 0) + ?, 
                    fechaUltimaActualizacion = ?, 
                    sincronizado = 0 
                WHERE idPedido = ?
            """, (valor_pago, fecha_auditoria, self.id_pedido_seleccionado))

            conexion.commit()
            conexion.close()

            # Intentar sincronizar a la nube
            self.sincronizar_pago_nube(nuevo_id_pago, valor_pago, fecha_db, fecha_auditoria)

            # ==========================================
            # 2. GENERACIÓN DEL PDF
            # ==========================================
            # Cálculos financieros para el recibo (ya incluyen el pago actual)
            abono_historico_sin_pago_actual = self.total_pedido - self.saldo_pendiente
            abono_total_actualizado = abono_historico_sin_pago_actual + valor_pago
            saldo_restante_actualizado = self.total_pedido - abono_total_actualizado
            
            ruta_logo_empresa = os.path.join(ruta_raiz, "logo.png") # Ajusta esto si tu logo se llama diferente

            ruta_pdf_generado = generar_pdf_recibo(
                num_pedido=self.info_pedido.text(),
                fecha=fecha_recibo,
                cliente=self.info_cliente.text(),
                cedula=self.info_cedula.text(),
                total=self.total_pedido,
                abono_actual=valor_pago,                 # <--- Pago ingresado hoy
                total_abonado=abono_total_actualizado,   # <--- Suma total de abonos
                debe=saldo_restante_actualizado,
                ruta_logo=ruta_logo_empresa
                
            )

            # ==========================================
            # 3. EJECUTAR ACCIÓN ESPECÍFICA
            # ==========================================
            if accion == "guardar":
                QMessageBox.information(self, "Éxito", f"Pago de ${valor_pago:,.2f} guardado correctamente.")
            
            elif accion == "imprimir":
                try:
                    # Comando nativo de Windows para mandar a imprimir el archivo asociado
                    if os.name == 'nt':
                        os.startfile(ruta_pdf_generado, "print")
                        #QMessageBox.information(self, "Impresión", "El recibo se ha enviado a la impresora predeterminada.")
                except Exception as e:
                    QMessageBox.warning(self, "Error de Impresión", f"No se pudo iniciar la impresión: {e}")
            
            elif accion == "enviar":
                # Limpiar teléfono para WhatsApp (ej: quitar espacios y agregar prefijo Colombia si no tiene)
                tel_ws = self.telefono_cliente.replace(" ", "").replace("+", "")
                if not tel_ws.startswith("57"):
                    tel_ws = f"57{tel_ws}"
                
                msj = f"Hola {self.info_cliente.text()}, adjuntamos el recibo de pago de tu pedido N° {self.info_pedido.text()}. ¡Gracias por elegir Lemon Blue!"
                
                # Protocolo 'whatsapp://' para forzar la aplicación nativa de escritorio
                url_ws_app = f"whatsapp://send?phone={tel_ws}&text={requests.utils.quote(msj)}"
                
                try:
                    # Intenta abrir la app de escritorio de WhatsApp directamente (solo en Windows)
                    if os.name == 'nt':
                        os.startfile(url_ws_app)
                    else:
                        webbrowser.open(url_ws_app)
                except Exception:
                    # Si falla (ej. no está instalada la app), usa WhatsApp Web como respaldo
                    url_ws_web = f"https://wa.me/{tel_ws}?text={requests.utils.quote(msj)}"
                    webbrowser.open(url_ws_web)
                
                # Abre la carpeta donde quedó el PDF y lo selecciona para que solo lo arrastres
                #if os.name == 'nt':
                    #subprocess.Popen(f'explorer /select,"{ruta_pdf_generado}"')
                
                #QMessageBox.information(self, "Enviar", "Se abrió la App de WhatsApp y la carpeta con el PDF generado.\n\n1. Revisa tu aplicación de WhatsApp.\n2. Arrastra el PDF resaltado en la carpeta hacia la ventana del chat.")

            # Limpiar y recargar independientemente de la acción
            self.limpiar_formulario()
            self.buscar_pedidos() 

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Ocurrió un error al registrar el pago: {e}")

    def sincronizar_pago_nube(self, id_pago, valor_pago, fecha_db, fecha_auditoria):
        if not CONFIG_URL:
            return False

        payload_pago = {
            "idPago": id_pago,
            "creado": fecha_auditoria,
            "creadoPor": self.id_usuario,
            "valor": valor_pago,
            "fechaPago": fecha_db,
            "pedido": self.id_pedido_seleccionado,
            "fechaUltimaActualizacion": fecha_auditoria
        }

        try:
            resp_pago = requests.post(f"{CONFIG_URL}/pagos", headers=CONFIG_HEADERS, json=payload_pago, timeout=4)
            
            if resp_pago.status_code in [200, 201, 204]:
                nuevo_abono = (self.total_pedido - self.saldo_pendiente) + valor_pago
                
                payload_pedido = {
                    "abono": nuevo_abono,
                    "fechaUltimaActualizacion": fecha_auditoria
                }
                
                resp_pedido = requests.patch(f"{CONFIG_URL}/pedidos?idPedido=eq.{self.id_pedido_seleccionado}", 
                                             headers=CONFIG_HEADERS, json=payload_pedido, timeout=4)
                
                if resp_pedido.status_code in [200, 204]:
                    conexion = sqlite3.connect(self.ruta_db_local)
                    conexion.execute("UPDATE pedidos SET sincronizado = 1 WHERE idPedido = ?", (self.id_pedido_seleccionado,))
                    conexion.commit()
                    conexion.close()
                    return True
            return False
            
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            return False
            
    def obtener_ruta_almacenamiento(self):
        """Consulta la base de datos para obtener la ruta de almacenamiento del PDF."""
        try:
            conexion = sqlite3.connect(self.ruta_db_local)
            cursor = conexion.cursor()
            cursor.execute("SELECT ruta FROM rutaAlmacenamiento LIMIT 1")
            resultado = cursor.fetchone()
            conexion.close()
            if resultado and resultado[0]:
                ruta=resultado[0]
                if not os.path.exists(ruta):
                    os.makedirs(ruta,exist_ok=True)
                return ruta    
        except sqlite3.error as e:
            print(f"Error al consultar rutaAlmacenamiento: {e}")
        
        return ruta_raiz

    
    def limpiar_formulario(self):
        self.id_pedido_seleccionado = None
        self.saldo_pendiente = 0.0
        self.info_pedido.clear()
        self.info_cedula.clear()
        self.info_cliente.clear()
        self.info_saldo.clear()
        self.input_valor.clear()
        self.input_fecha.resetToCurrent()
        
        self.btn_guardar.setEnabled(False)
        self.btn_enviar.setEnabled(False)
        self.btn_imprimir.setEnabled(False)
    
    