import os
import sys
import platform
import sqlite3
import subprocess
import requests
from requests.exceptions import ConnectionError, Timeout
from datetime import datetime, timezone, timedelta

if getattr(sys, 'frozen', False):
     ruta_raiz = os.path.dirname(sys.executable)
else:
    ruta_raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

from config import URL_BASE as CONFIG_URL, HEADERS as CONFIG_HEADERS


class CoordinadorSistema:
    

    def __init__(self):
        self.url_base = CONFIG_URL
        self.headers = CONFIG_HEADERS
        self.ruta_bd_local = os.path.join(ruta_raiz, "lemon_blue.db")
        self.id_hardware = self._obtener_id_unico()
        self.mi_dispositivo = f"{platform.node()} ({self.id_hardware})"

    # ───────────────────────────────────────────────
    # DISPOSITIVOS
    # ───────────────────────────────────────────────

    def _obtener_id_unico(self):
        try:
            if sys.platform == "win32":
                import winreg
                try:
                    registry = winreg.ConnectRegistry(None, winreg.HKEY_LOCAL_MACHINE)
                    key = winreg.OpenKey(registry, r"SOFTWARE\Microsoft\Cryptography")
                    machine_guid, _ = winreg.QueryValueEx(key, "MachineGuid")
                    winreg.CloseKey(key)
                    if machine_guid:
                        return machine_guid
                except Exception as e:
                    print(f"No se pudo leer el registro: {e}")

                try:
                    cmd = "wmic csproduct get uuid"
                    resultado = subprocess.check_output(cmd, shell=True, stderr=subprocess.DEVNULL).decode().strip()
                    lineas = [l.strip() for l in resultado.split('\n') if l.strip()]
                    if len(lineas) > 1:
                        return lineas[1]
                except Exception as e:
                    print(f"Fallo WMIC: {e}")

            elif sys.platform == "linux":
                resultado = subprocess.check_output(
                    'cat /sys/class/dmi/id/product_uuid', shell=True, stderr=subprocess.DEVNULL
                ).decode().strip()
                return resultado

        except Exception as e:
            print(f"Fallo general obteniendo UUID: {e}")

        return "00000000-0000-0000-0000-000000000000"

    def obtener_fecha_utc_estandar(self):
        ahora = datetime.now(timezone.utc)
        return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

    def registrar_dispositivo(self):
        fecha_utc = self.obtener_fecha_utc_estandar()

        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM dispositivosAutorizados")
            total_dispositivos = cursor.fetchone()[0]

            cursor.execute("SELECT idDispositivo FROM dispositivosAutorizados WHERE idDispositivo = ?", (self.id_hardware,))
            existe = cursor.fetchone()

            if existe:
                cursor.execute("""
                    UPDATE dispositivosAutorizados
                    SET fechaUltimaActualizacion = ?, nombre = ?, sincronizado = 0
                    WHERE idDispositivo = ?
                """, (fecha_utc, self.mi_dispositivo, self.id_hardware))
            else:
                cursor.execute("""
                    INSERT INTO dispositivosAutorizados (idDispositivo, fechaUltimaActualizacion, nombre, sincronizado, habilitado)
                    VALUES (?, ?, ?, 0, 0)
                """, (self.id_hardware, fecha_utc, self.mi_dispositivo))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error en BD local de dispositivos: {e}")
            return

        # Sincronizar a nube
        try:
            datos_nube = {
                "idDispositivo": self.id_hardware,
                "nombre": self.mi_dispositivo,
                "fechaUltimaActualizacion": fecha_utc
            }
            if not existe:
                datos_nube["nombreComercial"] = f"equipo{total_dispositivos + 1}"

            headers_upsert = self.headers.copy()
            headers_upsert["Prefer"] = "resolution=merge-duplicates"

            resp = requests.post(f"{self.url_base}/dispositivosAutorizados",
                                 headers=headers_upsert, json=datos_nube, timeout=3)

            if resp.status_code in [200, 201, 204]:
                conn = sqlite3.connect(self.ruta_bd_local)
                conn.cursor().execute(
                    "UPDATE dispositivosAutorizados SET sincronizado = 1 WHERE idDispositivo = ?",
                    (self.id_hardware,))
                conn.commit()
                conn.close()
                print("☁️ Dispositivo sincronizado con la nube.")
            else:
                print(f"⚠️ Error Supabase dispositivo: {resp.text}")

        except (ConnectionError, Timeout):
            print("📡 Sin internet. Dispositivo se sincronizará luego.")
        except Exception as e:
            print(f"⚠️ Error inesperado sincronizando dispositivo: {e}")

    def dispositivo_esta_autorizado(self):
        try:
            url = f"{self.url_base}/dispositivosAutorizados?idDispositivo=eq.{self.id_hardware}&select=habilitado"
            resp = requests.get(url, headers=self.headers, timeout=3)
            resp.raise_for_status()
            datos = resp.json()

            if datos:
                habilitado = datos[0].get("habilitado", False)
                self._actualizar_estado_local(habilitado)
                return habilitado
            return False

        except (ConnectionError, Timeout):
            print("📡 Sin internet. Consultando localmente...")
            return self._verificar_autorizacion_local()

        except Exception as e:
            print(f"⚠️ Error consultando dispositivo en nube: {e}")
            return False

    def _actualizar_estado_local(self, habilitado):
        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE dispositivosAutorizados
                SET habilitado = ?, sincronizado = 1
                WHERE idDispositivo = ?
            """, (1 if habilitado else 0, self.id_hardware))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error actualizando estado local: {e}")

    def _verificar_autorizacion_local(self):
        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            cursor.execute("SELECT habilitado FROM dispositivosAutorizados WHERE idDispositivo = ?", (self.id_hardware,))
            resultado = cursor.fetchone()
            conn.close()
            if resultado and resultado[0] in [1, '1', True, 'true']:
                print("🖥️ Equipo autorizado localmente.")
                return True
            print("🖥️ Equipo NO autorizado localmente.")
            return False
        except Exception as e:
            print(f"Error verificando autorización local: {e}")
            return False

    def autorizar_dispositivo_actual(self):
        fecha_utc = self.obtener_fecha_utc_estandar()
        es_nuevo = False

        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM dispositivosAutorizados")
            total_dispositivos = cursor.fetchone()[0]

            cursor.execute("SELECT habilitado FROM dispositivosAutorizados WHERE idDispositivo = ?", (self.id_hardware,))
            resultado = cursor.fetchone()

            if resultado:
                if resultado[0] not in [1, '1', True, 'true']:
                    cursor.execute("""
                        UPDATE dispositivosAutorizados
                        SET habilitado = 1, fechaUltimaActualizacion = ?, sincronizado = 0
                        WHERE idDispositivo = ?
                    """, (fecha_utc, self.id_hardware))
            else:
                es_nuevo = True
                cursor.execute("""
                    INSERT INTO dispositivosAutorizados (idDispositivo, fechaUltimaActualizacion, nombre, sincronizado, habilitado)
                    VALUES (?, ?, ?, 0, 1)
                """, (self.id_hardware, fecha_utc, self.mi_dispositivo))

            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error en BD local al autorizar: {e}")

        try:
            datos_nube = {
                "idDispositivo": self.id_hardware,
                "nombre": self.mi_dispositivo,
                "fechaUltimaActualizacion": fecha_utc,
                "habilitado": True
            }
            if es_nuevo:
                datos_nube["nombreComercial"] = f"equipo{total_dispositivos + 1}"

            headers_upsert = self.headers.copy()
            headers_upsert["Prefer"] = "resolution=merge-duplicates"

            resp = requests.post(f"{self.url_base}/dispositivosAutorizados",
                                 headers=headers_upsert, json=datos_nube, timeout=3)

            if resp.status_code in [200, 201, 204]:
                conn = sqlite3.connect(self.ruta_bd_local)
                conn.cursor().execute(
                    "UPDATE dispositivosAutorizados SET sincronizado = 1 WHERE idDispositivo = ?",
                    (self.id_hardware,))
                conn.commit()
                conn.close()
                print("☁️ Dispositivo autorizado en Supabase.")
        except (ConnectionError, Timeout):
            print("📡 Sin internet. Equipo autorizado localmente.")
        except Exception as e:
            print(f"⚠️ Error autorizando dispositivo en nube: {e}")

    # ───────────────────────────────────────────────
    # SEGURIDAD (bloqueos, intentos fallidos)
    # ───────────────────────────────────────────────

    def verificar_bloqueo(self, user):
        """Retorna (bloqueado: bool, mensaje: str)"""
        es_superadmin = (user.get("usuario") == "superadmin")
        if es_superadmin:
            return False, ""

        if user.get("habilitado") in [False, 0, '0']:
            bloqueo_str = user.get("bloqueadoHasta")
            ahora_utc = datetime.now(timezone.utc)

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
                    return True, f"Acceso restringido.\n\nFaltan {mins}:{segs:02d} minutos para el desbloqueo."
            else:
                return True, "Usuario inhabilitado por el Administrador."

        return False, ""

    def manejar_intento_fallido(self, user):
        """Retorna (bloqueado: bool, mensaje: str, conteo: int)"""
        ahora_utc = datetime.now(timezone.utc)
        fecha_actual_str = self.obtener_fecha_utc_estandar()

        intentos_actuales = user.get("intentosFallidos") or user.get("intentosfallidos") or 0
        h_primer_fallo_str = user.get("horaPrimerFallido") or user.get("horaprimerfallido")

        reiniciar = True
        if h_primer_fallo_str:
            h_primer_limpio = h_primer_fallo_str.replace('Z', '+00:00')
            if h_primer_limpio.endswith('+00'):
                h_primer_limpio += ':00'
            h_primer = datetime.fromisoformat(h_primer_limpio)
            if h_primer.tzinfo is None:
                h_primer = h_primer.replace(tzinfo=timezone.utc)
            if ahora_utc - h_primer < timedelta(minutes=5):
                reiniciar = False

        id_u = user.get("idUsuario") or user.get("idusuario")

        if reiniciar:
            self.actualizar_seguridad(id_u, {
                "intentosFallidos": 1,
                "horaPrimerFallido": fecha_actual_str,
                "habilitado": True,
                "bloqueadoHasta": None
            })
            return False, "Combinacion usuario y contraseña incorrecta.", 1
        else:
            conteo = intentos_actuales + 1
            if conteo >= 3:
                fecha_liberacion = (ahora_utc + timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S+00")
                self.actualizar_seguridad(id_u, {
                    "intentosFallidos": conteo,
                    "habilitado": False,
                    "bloqueadoHasta": fecha_liberacion
                })
                return True, "3 intentos fallidos. Usuario inhabilitado por 15 minutos.", conteo
            else:
                self.actualizar_seguridad(id_u, {"intentosFallidos": conteo})
                return False, f"Combinacion usuario y contraseña incorrecta.", conteo

    def actualizar_seguridad(self, id_usuario, datos):
        if id_usuario is None:
            return
        # Local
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
            print(f"Error actualizando BD local: {e}")

        # Nube
        try:
            url = f"{self.url_base}/usuarios?idUsuario=eq.{id_usuario}"
            resp = requests.patch(url, headers=self.headers, json=datos)
            if resp.status_code in [200, 204]:
                conexion = sqlite3.connect(self.ruta_bd_local)
                conexion.cursor().execute(
                    "UPDATE usuarios SET sincronizado = 1 WHERE idUsuario = ?", (id_usuario,))
                conexion.commit()
                conexion.close()
            else:
                print(f"Error Supabase: {resp.text}")
        except Exception as e:
            print(f"Error guardando en nube: {e}")

    def limpiar_seguridad_exitosa(self, id_usuario):
        self.actualizar_seguridad(id_usuario, {
            "habilitado": True,
            "intentosFallidos": 0,
            "horaPrimerFallido": None,
            "bloqueadoHasta": None,
            "sesionActiva": True,
            "dispositivoActual": self.mi_dispositivo
        })

    # ───────────────────────────────────────────────
    # RANGOS (Facturas y Pedidos)
    # ───────────────────────────────────────────────

    def verificar_y_asignar_rangos(self):
        try:
            conn = sqlite3.connect(self.ruta_bd_local)
            cursor = conn.cursor()
            fecha_utc = self.obtener_fecha_utc_estandar()

            # Facturas
            cursor.execute("SELECT facturaActual FROM asignacionFacturas WHERE idDispositivo = ?", (self.id_hardware,))
            if not cursor.fetchone():
                print("Solicitando rango de Facturas a la nube...")
                url_rpc = f"{self.url_base}/rpc/asignar_rango_facturas"
                resp = requests.post(url_rpc, headers=self.headers,
                                     json={"p_id_dispositivo": self.id_hardware}, timeout=5)
                if resp.status_code == 200:
                    datos = resp.json()
                    inicio = datos.get("inicioRango")
                    fin = datos.get("finRango")
                    cursor.execute("""
                        INSERT INTO asignacionFacturas (facturaActual, fechaCreacion, inicioRango, finRango, idDispositivo, fechaUltimaActualizacion)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (inicio - 1, fecha_utc, inicio, fin, self.id_hardware, fecha_utc))
                    print(f"✅ Rango facturas: {inicio} al {fin}.")
                else:
                    print(f"❌ Error nube Facturas: {resp.text}")

            # Pedidos
            cursor.execute("SELECT pedidoActual FROM asignacionPedidos WHERE idDispositivo = ?", (self.id_hardware,))
            if not cursor.fetchone():
                print("Solicitando rango de Pedidos a la nube...")
                url_rpc = f"{self.url_base}/rpc/asignar_rango_pedidos"
                resp = requests.post(url_rpc, headers=self.headers,
                                     json={"p_id_dispositivo": self.id_hardware}, timeout=5)
                if resp.status_code == 200:
                    datos = resp.json()
                    inicio = datos.get("inicioRango")
                    fin = datos.get("finRango")
                    cursor.execute("""
                        INSERT INTO asignacionPedidos (pedidoActual, fechaCreacion, inicioRango, finRango, idDispositivo, fechaUltimaActualizacion)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (inicio - 1, fecha_utc, inicio, fin, self.id_hardware, fecha_utc))
                    print(f"✅ Rango pedidos: {inicio} al {fin}.")
                else:
                    print(f"❌ Error nube Pedidos: {resp.text}")

            conn.commit()
            conn.close()

        except (ConnectionError, Timeout):
            print("📡 Sin internet para asignar rangos.")
        except Exception as e:
            print(f"⚠️ Error verificando/asignando rangos: {e}")

    # ───────────────────────────────────────────────
    # CIERRE DE SESIÓN
    # ───────────────────────────────────────────────

    def cerrar_sesion(self, id_usuario):
        import os
        ruta_bd = os.path.join(ruta_raiz, "lemon_blue.db")

        # Local
        try:
            conexion = sqlite3.connect(ruta_bd)
            cursor = conexion.cursor()
            cursor.execute("""
                UPDATE usuarios
                SET sesionActiva = 0, dispositivoActual = NULL, sincronizado = 0
                WHERE idUsuario = ?
            """, (id_usuario,))
            conexion.commit()
            conexion.close()
        except Exception as e:
            print(f"Error limpiando sesión local: {e}")

        # Nube
        try:
            url_update = f"{self.url_base}/usuarios?idUsuario=eq.{id_usuario}"
            datos = {"sesionActiva": False, "dispositivoActual": None}
            resp = requests.patch(url_update, headers=self.headers, json=datos)
            if resp.status_code in [200, 204]:
                conexion = sqlite3.connect(ruta_bd)
                conexion.cursor().execute(
                    "UPDATE usuarios SET sincronizado = 1 WHERE idUsuario = ?", (id_usuario,))
                conexion.commit()
                conexion.close()
            else:
                print(f"Error Supabase cerrar sesión: {resp.text}")
        except Exception as e:
            print(f"Error red al cerrar sesión: {e}")