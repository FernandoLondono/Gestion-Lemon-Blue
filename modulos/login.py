import sys
import os
import platform
import requests
import hashlib  
import sqlite3  
from requests.exceptions import ConnectionError, Timeout 
import subprocess
from datetime import datetime, timedelta, timezone

# Ajuste de rutas para importar desde la carpeta raíz
ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ruta_raiz not in sys.path:
    sys.path.append(ruta_raiz)

from modulos.sincronizacion import sincronizar_nube_local
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QFormLayout, 
                             QLineEdit, QPushButton, QMessageBox, QLabel, QHBoxLayout)
from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS
from recuperarContraseña import VentanaRecuperar
from cambioClave import VentanaCambioClave
from registroUsuario import RegistroUsuario 


# NOTA: No importamos VentanaPrincipal aquí arriba para evitar el error de importación circular.
# Lo haremos dentro de procesar_login_final.

def obtener_id_unico():
    try:
        if sys.platform == "win32":
            # Método 1: Leer el MachineGuid del Registro de Windows 
            import winreg
            try:
                registry = winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE)
                key = winreg.OpenKey(registry, r"SOFTWARE\Microsoft\Cryptography")
                machine_guid, _ = winreg.QueryValueEx(key, "MachineGuid")
                winreg.CloseKey(key)
                if machine_guid:
                    return machine_guid
            except Exception as e:
                print(f"No se pudo leer el registro del pc: {e}")
            
            # Método 2: Alternativa usando WMIC si el registro falla
            try:
                cmd = "wmic csproduct get uuid"
                resultado = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()
                lineas = [linea.strip() for linea in resultado.split('\n') if linea.strip()]
                
                if len(lineas) > 1:
                    return lineas[1]
            except Exception as e:
                print(f"Fallo WMIC: {e}")
                
        elif sys.platform == "linux":
            # En Linux se lee directamente del sistema de archivos del hardware
            resultado = subprocess.check_output('cat /sys/class/dmi/id/product_uuid', shell=True, stderr=subprocess.DEVNULL).decode().strip()
            return resultado
            
    except Exception as e:
        print(f"Fallo general obteniendo UUID del Equipo: {e}")
    
    return "00000000-0000-0000-0000-000000000000"

class VentanaLogin(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sistema de Gestión Lemon Blue")
        self.setFixedSize(380, 280)

        self.url_base = CONFIG_URL
        self.headers = CONFIG_HEADERS

        self.id_hardware = obtener_id_unico()
        self.mi_dispositivo = f"{platform.node()} ({self.id_hardware})"
        
        self.ruta_bd_local = os.path.join(ruta_raiz, "lemon_blue.db")
        self.registrar_actualizar_dispositivo(self.id_hardware)
        
        self.configurar_interfaz()

    def obtener_fecha_utc_estandar(self):
        """
        Genera la fecha en UTC absoluto pero formateada exactamente 
        Salida: '2026-05-15 14:46:22+00'
        """
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")


    def registrar_actualizar_dispositivo(self, id_h):
        fecha_utc = self.obtener_fecha_utc_estandar()

        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            
            # 1. Contamos los equipos actuales para saber qué número le toca
            cursor.execute("SELECT COUNT(*) FROM dispositivosAutorizados")
            total_dispositivos = cursor.fetchone()[0]
            
            # 2. Comprobar si ya existe
            cursor.execute("SELECT idDispositivo FROM dispositivosAutorizados WHERE idDispositivo = ?", (id_h,))
            existe = cursor.fetchone()

            if existe:
                print(f"🖥️ Actualizando dispositivo local: {self.mi_dispositivo}")
                cursor.execute("""
                    UPDATE dispositivosAutorizados 
                    SET fechaUltimaActualizacion = ?, nombre = ?, sincronizado = 0 
                    WHERE idDispositivo = ?
                """, (fecha_utc, self.mi_dispositivo, id_h))
            else:
                print(f"🖥️ Registrando nuevo dispositivo local: {self.mi_dispositivo}")
                cursor.execute("""
                    INSERT INTO dispositivosAutorizados (idDispositivo, fechaUltimaActualizacion, nombre, sincronizado, habilitado)
                    VALUES (?, ?, ?, 0, 0)
                """, (id_h, fecha_utc, self.mi_dispositivo))
                
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error en BD local de dispositivos: {e}")
            return 

        # --- 2. INTENTAR SINCRONIZAR A LA NUBE (SUPABASE) ---
        try:
            datos_nube = {
                "idDispositivo": id_h,
                "nombre": self.mi_dispositivo,
                "fechaUltimaActualizacion": fecha_utc
            }

            # MAGIA AQUÍ: Solo si es nuevo, le asignamos equipo1, equipo2, etc.
            if not existe:
                datos_nube["nombreComercial"] = f"equipo{total_dispositivos + 1}"

            headers_upsert = self.headers.copy()
            headers_upsert["Prefer"] = "resolution=merge-duplicates"

            url = f"{self.url_base}/dispositivosAutorizados"
            resp = requests.post(url, headers=headers_upsert, json=datos_nube, timeout=3)

            if resp.status_code in [200, 201, 204]:
                conn = sqlite3.connect(self.ruta_bd_local)
                conn.cursor().execute("UPDATE dispositivosAutorizados SET sincronizado = 1 WHERE idDispositivo = ?", (id_h,))
                conn.commit()
                conn.close()
                print("☁️ Dispositivo sincronizado con la nube exitosamente.")
            else:
                print(f"⚠️ Error de Supabase al sincronizar dispositivo: {resp.text}")

        except (ConnectionError, Timeout):
            print("📡 Sin conexión a internet. El dispositivo se sincronizará luego.")
        except Exception as e:
            print(f"⚠️ Error inesperado al sincronizar dispositivo: {e}")

    def configurar_interfaz(self):
        layout_principal = QVBoxLayout()
        
        # Título Estético
        titulo = QLabel("Bienvenido al Sistema")
        titulo.setStyleSheet("font-size: 20px; font-weight: bold; margin-bottom: 10px; color: #0277BD;")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_principal.addWidget(titulo)

        # Formulario
        formulario = QFormLayout()
        self.entrada_usuario = QLineEdit()
        self.entrada_usuario.setPlaceholderText("Nombre de usuario")
        
        self.entrada_contrasena = QLineEdit()
        self.entrada_contrasena.setPlaceholderText("Tu contraseña")
        self.entrada_contrasena.setEchoMode(QLineEdit.EchoMode.Password) 

        self.entrada_contrasena.returnPressed.connect(self.intentar_login)

        formulario.addRow("Usuario:", self.entrada_usuario)
        formulario.addRow("Contraseña:", self.entrada_contrasena)
        layout_principal.addLayout(formulario)

        # --- BOTONES DE ACCIÓN ---
        layout_botones = QHBoxLayout()
        
        self.btn_ingresar = QPushButton("Ingresar")
        self.btn_ingresar.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #66BB6A; }
        """)
        self.btn_ingresar.clicked.connect(self.intentar_login)

        self.btn_salir = QPushButton("Salir")
        self.btn_salir.setStyleSheet("""
            QPushButton {
                background-color: #F44336; color: white; padding: 10px; 
                font-weight: bold; border-radius: 5px;
            }
            QPushButton:hover { background-color: #EF5350; }
        """)
        self.btn_salir.clicked.connect(self.close)

        layout_botones.addWidget(self.btn_ingresar)
        layout_botones.addWidget(self.btn_salir)
        layout_principal.addLayout(layout_botones)

        # --- ENLACES ---
        layout_enlaces = QVBoxLayout()
        layout_enlaces.setSpacing(5)
        layout_enlaces.setContentsMargins(0, 10, 0, 0)

        self.lbl_registrar = QPushButton("Regístrarse")
        self.lbl_registrar.setStyleSheet("""
            QPushButton { color: #0277BD; text-decoration: underline; border: none; background: none; }
            QPushButton:hover { color: #29B6F6; }
        """)
        self.lbl_registrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_registrar.clicked.connect(self.abrir_registro)

        self.lbl_recuperar = QPushButton("Olvidé mi contraseña")
        self.lbl_recuperar.setStyleSheet("""
            QPushButton { color: #0277BD; text-decoration: underline; border: none; background: none; font-size: 11px; }
            QPushButton:hover { color: #29B6F6; }
        """)    
        self.lbl_recuperar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_recuperar.clicked.connect(self.recuperar_password)

        layout_enlaces.addWidget(self.lbl_registrar)
        layout_enlaces.addWidget(self.lbl_recuperar)
        layout_principal.addLayout(layout_enlaces)

        self.setLayout(layout_principal)

    def abrir_registro(self):
        self.close()
        self.ventana_reg = RegistroUsuario()
        self.ventana_reg.show()

    def recuperar_password(self):
        self.ventana_recu = VentanaRecuperar()
        self.ventana_recu.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.close()
        self.ventana_recu.show()

    def intentar_login(self):
        usuario_escrito = self.entrada_usuario.text().strip()
        contrasena_plana = self.entrada_contrasena.text().strip()

        if not usuario_escrito or not contrasena_plana:
            QMessageBox.warning(self, "Error", "Por favor llena todos los campos.")
            return
        
        self.btn_ingresar.setEnabled(False)
        self.btn_ingresar.setText("Procesando...")
        QApplication.processEvents() 

        password_encriptada = hashlib.sha256(contrasena_plana.encode()).hexdigest()

        try:
            # 1. INTENTAMOS LA NUBE
            url_busqueda = f"{self.url_base}/usuarios?usuario=ilike.{usuario_escrito}"
            respuesta = requests.get(url_busqueda, headers=self.headers, timeout=3)
            respuesta.raise_for_status()
            usuarios = respuesta.json()

            if not usuarios:
                QMessageBox.critical(self, "Acceso Denegado", "Por favor revisa las credenciales.")
                self.restaurar_boton_login()
                return

            user = usuarios[0]
            self.procesar_login_final(user, password_encriptada, es_offline=False)

        except (ConnectionError, Timeout):
            # 2. SI FALLA EL INTERNET, VAMOS A LA BASE DE DATOS LOCAL
            print("Sin internet detectado, intentando login local...")
            self.login_local(usuario_escrito, password_encriptada)

        except Exception as e:
            QMessageBox.critical(self, "Error Técnico", f"Ocurrió un error en la nube: {str(e)}")
            self.restaurar_boton_login()

    def login_local(self, usuario_escrito, password_encriptada):
        try:
            conexion = sqlite3.connect(self.ruta_bd_local)
            conexion.row_factory = sqlite3.Row 
            cursor = conexion.cursor()
            
            cursor.execute("SELECT * FROM usuarios WHERE usuario = ?", (usuario_escrito,))
            usuario_db = cursor.fetchone()
            conexion.close()

            if not usuario_db:
                QMessageBox.critical(self, "Acceso Denegado", "Usuario no encontrado en la base de datos local.")
                self.restaurar_boton_login()
                return

            user = dict(usuario_db)
            self.procesar_login_final(user, password_encriptada, es_offline=True)

        except Exception as e:
            QMessageBox.critical(self, "Error Local", f"Error al intentar leer la base de datos local: {str(e)}")
            self.restaurar_boton_login()

    def dispositivo_esta_autorizado(self):
        try:
            url = f"{self.url_base}/dispositivosAutorizados?idDispositivo=eq.{self.id_hardware}&select=habilitado"
            respuesta = requests.get(url, headers=self.headers, timeout=3)
            respuesta.raise_for_status()
            datos_nube = respuesta.json()

            if datos_nube:
                esta_habilitado_nube = datos_nube[0].get("habilitado", False)
                try:
                    conn = sqlite3.connect(self.ruta_bd_local)
                    cursor = conn.cursor()
                    valor_sqlite = 1 if esta_habilitado_nube else 0
                    cursor.execute("""
                        UPDATE dispositivosAutorizados 
                        SET habilitado = ?, sincronizado = 1 
                        WHERE idDispositivo = ?
                    """, (valor_sqlite, self.id_hardware))
                    conn.commit()
                    conn.close()
                    print(f"☁️ Estado del dispositivo actualizado desde la nube: Habilitado = {esta_habilitado_nube}")
                except Exception as e_local:
                    print(f"Error actualizando estado local desde la nube: {e_local}")

                return esta_habilitado_nube
            else:
                return False

        except (ConnectionError, Timeout):
            print("📡 Sin internet para verificar dispositivo en la nube. Consultando en local...")
            try:
                conn = sqlite3.connect(self.ruta_bd_local)
                cursor = conn.cursor()
                cursor.execute("SELECT habilitado FROM dispositivosAutorizados WHERE idDispositivo = ?", (self.id_hardware,))
                resultado = cursor.fetchone()
                conn.close()
                
                if resultado and resultado[0] in [1, '1', True, 'true']:
                    print("🖥️ Equipo autorizado verificado localmente.")
                    return True
                
                print("🖥️ Equipo NO autorizado según registro local.")
                return False
            except Exception as e:
                print(f"Error al verificar autorización local del dispositivo: {e}")
                return False
        except Exception as e:
            print(f"⚠️ Error inesperado al consultar dispositivo en la nube: {e}")
            return False

    def autorizar_dispositivo_actual(self):
        fecha_utc = self.obtener_fecha_utc_estandar()

        es_nuevo = False # Bandera para saber si debemos asignarle nombre comercial

        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            
            # Contamos los equipos actuales 
            cursor.execute("SELECT COUNT(*) FROM dispositivosAutorizados")
            total_dispositivos = cursor.fetchone()[0]
            
            cursor.execute("SELECT habilitado FROM dispositivosAutorizados WHERE idDispositivo = ?", (self.id_hardware,))
            resultado = cursor.fetchone()

            if resultado: 
                esta_habilitado = resultado[0] in [1, '1', True, 'true']
                if not esta_habilitado:
                    print("🖥️ Equipo encontrado en local pero no habilitado. Habilitando...")
                    cursor.execute("""
                        UPDATE dispositivosAutorizados 
                        SET habilitado = 1, fechaUltimaActualizacion = ?, sincronizado = 0 
                        WHERE idDispositivo = ?
                    """, (fecha_utc, self.id_hardware))
            else: 
                es_nuevo = True
                print("🖥️ Equipo no encontrado en local. Agregándolo y habilitándolo...")
                cursor.execute("""
                    INSERT INTO dispositivosAutorizados (idDispositivo, fechaUltimaActualizacion, nombre, sincronizado, habilitado)
                    VALUES (?, ?, ?, 0, 1)
                """, (self.id_hardware, fecha_utc, self.mi_dispositivo))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error en BD local al autorizar dispositivo: {e}")

        try:
            datos_nube = {
                "idDispositivo": self.id_hardware,
                "nombre": self.mi_dispositivo,
                "fechaUltimaActualizacion": fecha_utc,
                "habilitado": True
            }
            
            # MAGIA AQUÍ: Si lo acabamos de crear en local, le ponemos su nombreComercial
            if es_nuevo:
                datos_nube["nombreComercial"] = f"equipo{total_dispositivos + 1}"
                
            headers_upsert = self.headers.copy()
            headers_upsert["Prefer"] = "resolution=merge-duplicates"
            url = f"{self.url_base}/dispositivosAutorizados"
            resp = requests.post(url, headers=headers_upsert, json=datos_nube, timeout=3)
            
            if resp.status_code in [200, 201, 204]:
                conn = sqlite3.connect(self.ruta_bd_local)
                conn.cursor().execute("UPDATE dispositivosAutorizados SET sincronizado = 1 WHERE idDispositivo = ?", (self.id_hardware,))
                conn.commit()
                conn.close()
                print("☁️ Dispositivo autorizado en Supabase por el superadmin.")
        except (ConnectionError, Timeout):
            print("📡 Sin internet. El equipo se autorizó localmente.")
        except Exception as e:
            print(f"⚠️ Error inesperado al autorizar dispositivo en la nube: {e}")
            
    def procesar_login_final(self, user, password_encriptada, es_offline):
        id_u = user.get("idUsuario") or user.get("idusuario")
        ahora_utc = datetime.now(timezone.utc)
        fecha_actual_str = self.obtener_fecha_utc_estandar()
        es_superadmin = (user.get("usuario") == "superadmin")

        # --- PASO A: VERIFICAR BLOQUEO POR TIEMPO ---
        if not es_superadmin and user.get("habilitado") in [False, 0, '0']:
            bloqueo_str = user.get("bloqueadoHasta")
            
            if bloqueo_str:
                bloqueo_str_limpio = bloqueo_str.replace('Z', '+00:00')
                if bloqueo_str_limpio.endswith('+00'):
                    bloqueo_str_limpio += ':00'

                h_bloqueo = datetime.fromisoformat(bloqueo_str_limpio)
                if h_bloqueo.tzinfo is None:
                    h_bloqueo = h_bloqueo.replace(tzinfo=timezone.utc)

                if ahora_utc < h_bloqueo:
                    dif = h_bloqueo - ahora_utc
                    mins = int(dif.total_seconds() // 60)
                    segs = int(dif.total_seconds() % 60)
                    QMessageBox.critical(self, "Usuario Bloqueado", 
                        f"Acceso restringido.\n\nFaltan {mins}:{segs:02d} minutos para el desbloqueo.")
                    self.restaurar_boton_login()
                    return
            else:
                QMessageBox.warning(self, "Acceso Denegado", "Usuario inhabilitado por el Administrador.")
                self.restaurar_boton_login()
                return

        # --- PASO B: VALIDAR CONTRASEÑA ---
        if user.get("contrasena") == password_encriptada:
            if es_superadmin:
                self.autorizar_dispositivo_actual()
            else:
                if not self.dispositivo_esta_autorizado():
                    QMessageBox.critical(self, "Equipo no autorizado", 
                        "Este equipo no está autorizado para ingresar al sistema.\nContacte al administrador.")
                    self.restaurar_boton_login()
                    return

            self.actualizar_seguridad(id_u, {
                "habilitado": True, "intentosFallidos": 0, 
                "horaPrimerFallido": None, "bloqueadoHasta": None,
                "sesionActiva": True, "dispositivoActual": self.mi_dispositivo
            })

            if not es_offline: 
                self.verificar_y_asignar_rangos()

            if not es_offline:
                try:
                    sincronizar_nube_local() 
                    print("Tabla usuarios sincronizada silenciosamente.")
                except Exception as e:
                    print(f"Sincronización silenciosa falló: {e}")
            else:
                QMessageBox.information(self, "Modo Local", "Estás ingresando de forma local, sin conexión a internet.")
            
            nombre_completo = f"{user.get('nombre', '')} {user.get('apellidos', '')}".strip()
            
            if user.get("claveTemporal"):
                self.ventana_cambio = VentanaCambioClave(id_u, nombre_completo)
                self.ventana_cambio.show()
                self.close()
            elif es_superadmin:
                from modulos.administracion import VentanaAdministracion
                self.ventana_admin = VentanaAdministracion(id_u, nombre_completo)
                self.ventana_admin.show()
                self.close()
            else:
                # AQUÍ SE IMPORTA LOCALMENTE PARA EVITAR ERROR CIRCULAR
                from main import VentanaPrincipal
                self.ventana_principal = VentanaPrincipal(id_u, nombre_completo)
                self.ventana_principal.showMaximized()
                self.close()

        else:
            # --- PASO C: TRATAMIENTO DE INTENTOS FALLIDOS ---
            intentos_actuales = user.get("intentosFallidos") or user.get("intentosfallidos") or 0
            h_primer_fallo_str = user.get("horaPrimerFallido") or user.get("horaprimerfallido")
            
            reiniciar_ventana = True
            
            if h_primer_fallo_str:
                h_primer_limpio = h_primer_fallo_str.replace('Z', '+00:00')
                if h_primer_limpio.endswith('+00'):
                    h_primer_limpio += ':00'

                h_primer = datetime.fromisoformat(h_primer_limpio)
                if h_primer.tzinfo is None:
                    h_primer = h_primer.replace(tzinfo=timezone.utc)

                if ahora_utc - h_primer < timedelta(minutes=5):
                    reiniciar_ventana = False

            if reiniciar_ventana:
                # Utilizamos la variable con el string estandarizado
                nueva_data = {"intentosFallidos": 1, "horaPrimerFallido": fecha_actual_str, "habilitado": True, "bloqueadoHasta": None}
                self.actualizar_seguridad(id_u, nueva_data)
                QMessageBox.warning(self, "Error", "Contraseña incorrecta. Intento 1 de 3.")
            else:
                conteo = intentos_actuales + 1
                if conteo >= 3:
                    # Calculamos el tiempo en UTC y lo formateamos con tu estándar
                    fecha_liberacion = (ahora_utc + timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S+00")
                    nueva_data = {"intentosFallidos": conteo, "habilitado": False, "bloqueadoHasta": fecha_liberacion}
                    self.actualizar_seguridad(id_u, nueva_data)
                    QMessageBox.critical(self, "Bloqueo", "3 intentos fallidos. Usuario inhabilitado por 15 minutos.")
                else:
                    nueva_data = {"intentosFallidos": conteo}
                    self.actualizar_seguridad(id_u, nueva_data)
                    QMessageBox.warning(self, "Error", f"Contraseña incorrecta. Intento {conteo} de 3.")
            
            self.restaurar_boton_login()

    def restaurar_boton_login(self):
        self.btn_ingresar.setEnabled(True)
        self.btn_ingresar.setText("Ingresar")
        self.entrada_contrasena.clear()

    def actualizar_seguridad(self, id_usuario, datos):
        if id_usuario is None: return
        try:
            conexion = sqlite3.connect(self.ruta_bd_local)
            cursor = conexion.cursor()
            
            datos_locales = datos.copy()
            for key, value in datos_locales.items():
                if isinstance(value, bool):
                    datos_locales[key] = 1 if value else 0

            campos_sql = ", ".join([f"{k} = ?" for k in datos_locales.keys()])
            valores_sql = list(datos_locales.values())
            
            query = f"UPDATE usuarios SET {campos_sql}, sincronizado = 0 WHERE idUsuario = ?"
            valores_sql.append(id_usuario)
            
            cursor.execute(query, valores_sql)
            conexion.commit()
            conexion.close()
        except Exception as e:
            print(f"Error al actualizar BD local: {e}")

        try:
            url = f"{self.url_base}/usuarios?idUsuario=eq.{id_usuario}"
            resp = requests.patch(url, headers=self.headers, json=datos)
            
            if resp.status_code in [200, 204]:
                conexion = sqlite3.connect(self.ruta_bd_local)
                conexion.cursor().execute("UPDATE usuarios SET sincronizado = 1 WHERE idUsuario = ?", (id_usuario,))
                conexion.commit()
                conexion.close()
            else:
                print(f"Detalle del error de Supabase: {resp.text}")
        except Exception as e:
            print(f"Error al guardar en la nube: {e}")

    def verificar_y_asignar_rangos(self):
        """Verifica si el equipo tiene rangos de facturación/pedidos. Si no, los pide a la nube."""
        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            fecha_utc = self.obtener_fecha_utc_estandar()

            # --- 1. VERIFICAR FACTURAS ---
            cursor.execute("SELECT facturaActual FROM asignacionFacturas WHERE idDispositivo = ?", (self.id_hardware,))
            if not cursor.fetchone():
                print("Solicitando rango de Facturas a la nube...")
                url_rpc_facturas = f"{self.url_base}/rpc/asignar_rango_facturas"
                resp_f = requests.post(url_rpc_facturas, headers=self.headers, json={"p_id_dispositivo": self.id_hardware}, timeout=5)
                
                if resp_f.status_code == 200:
                    datos_rango = resp_f.json()
                    inicio = datos_rango.get("inicioRango")
                    fin = datos_rango.get("finRango")
                    actual_para_db = inicio - 1
                    
                    cursor.execute("""
                        INSERT INTO asignacionFacturas (facturaActual, fechaCreacion, inicioRango, finRango, idDispositivo, fechaUltimaActualizacion)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (actual_para_db, fecha_utc, inicio, fin, self.id_hardware, fecha_utc))
                    print(f"✅ Rango de facturas asignado: {inicio} al {fin}.")
                else:
                    print(f"❌ Error de la nube al pedir Facturas: {resp_f.text}")

            # --- 2. VERIFICAR PEDIDOS ---
            cursor.execute("SELECT pedidoActual FROM asignacionPedidos WHERE idDispositivo = ?", (self.id_hardware,))
            if not cursor.fetchone():
                print("Solicitando rango de Pedidos a la nube...")
                url_rpc_pedidos = f"{self.url_base}/rpc/asignar_rango_pedidos"
                resp_p = requests.post(url_rpc_pedidos, headers=self.headers, json={"p_id_dispositivo": self.id_hardware}, timeout=5)
                
                if resp_p.status_code == 200:
                    datos_rango = resp_p.json()
                    inicio = datos_rango.get("inicioRango")
                    fin = datos_rango.get("finRango")
                    actual_para_db = inicio - 1
                    
                    cursor.execute("""
                        INSERT INTO asignacionPedidos (pedidoActual, fechaCreacion, inicioRango, finRango, idDispositivo, fechaUltimaActualizacion)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (actual_para_db, fecha_utc, inicio, fin, self.id_hardware, fecha_utc))
                    print(f"✅ Rango de pedidos asignado: {inicio} al {fin}.")
                else:
                    print(f"❌ Error de la nube al pedir Pedidos: {resp_p.text}")

            conn.commit()
            conn.close()
            
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            print("📡 No hay internet para asignar nuevos rangos.")
        except Exception as e:
            print(f"⚠️ Error en Python al verificar/asignar rangos: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    try:
        from modulos.sincronizacion import sincronizar_nube_local
        print("Sincronizando datos de inicio...")
        sincronizar_nube_local()
    except Exception as e:
        print(f"No se pudo sincronizar al iniciar: {e}")
    ventana_login = VentanaLogin()
    ventana_login.show()
    sys.exit(app.exec())