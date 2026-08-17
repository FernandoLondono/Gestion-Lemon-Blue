import sqlite3
import requests
import uuid
from config import URL_BASE, HEADERS
from modulos.dataBaseManager import LocalDB
from datetime import datetime, timezone

# ================= NUEVO MANEJO DE FECHAS =================
def obtener_fecha_utc_estandar():
    """
    Genera la fecha en UTC absoluto pero formateada exactamente 
    Salida: '2026-05-15 14:46:22+00'
    """
    ahora = datetime.now(timezone.utc)
    return ahora.strftime("%Y-%m-%d %H:%M:%S+00")

def normalizar_fecha(fecha):
    """
    Garantiza que cualquier fecha leída (de SQLite o Supabase)
    quede en el formato estandarizado 'YYYY-MM-DD HH:MM:SS+00'
    """
    if not fecha:
        return "1900-01-01 00:00:00+00"
    
    # Reemplazamos la "T" por un espacio (para las fechas que vienen de la nube)
    fecha_str = str(fecha).strip().replace("T", " ")
    
    # Extraemos solo los primeros 19 caracteres "YYYY-MM-DD HH:MM:SS"
    # y le pegamos tu terminación "+00" forzosamente.
    if len(fecha_str) >= 19:
        return f"{fecha_str[:19]}+00"
        
    return "1900-01-01 00:00:00+00"

def obtener_fecha_nube_tabla(nombre_tabla):
    """Consulta en la nube cuándo fue la última vez que se modificó la tabla."""
    params = {"nombreTabla": f"eq.{nombre_tabla}"}
    try:
        resp = requests.get(f"{URL_BASE}/actualizacionTablas", headers=HEADERS, params=params)
        if resp.status_code == 200 and resp.json():
            return normalizar_fecha(resp.json()[0].get("fechaUltimaActualizacion"))
    except Exception as e:
        print(f"Error consultando fecha en nube para {nombre_tabla}: {e}")
    return "1900-01-01 00:00:00+00"

def obtener_estructura_tabla(cursor, nombre_tabla):
    """Consulta dinámicamente a SQLite las columnas y la llave primaria de una tabla."""
    cursor.execute(f"PRAGMA table_info({nombre_tabla})")
    columnas_info = cursor.fetchall()
    
    columnas = []
    llave_primaria = None
    
    for col in columnas_info:
        columnas.append(col['name'])
        if col['pk'] > 0:
            llave_primaria = col['name']
            
    return columnas, llave_primaria

# ================= MOTOR DINÁMICO DE SINCRONIZACIÓN =================
def sincronizar_tabla_dinamica(nombre_tabla, cursor, conn):
    print(f"\n--- 🔍 INICIANDO TABLA: {nombre_tabla} ---")
    
    # 1. Leer estructura local de la tabla
    columnas_locales, pk_col = obtener_estructura_tabla(cursor, nombre_tabla)
    
    if not pk_col:
        print(f"⚠️ La tabla {nombre_tabla} no tiene Llave Primaria definida. Saltando.")
        return

    # 2. Obtener fechas de control (Tabla: actualizacionTablas)
    cursor.execute("SELECT fechaUltimaActualizacion FROM actualizacionTablas WHERE nombreTabla = ?", (nombre_tabla,))
    fila_local = cursor.fetchone()
    fecha_local = normalizar_fecha(fila_local["fechaUltimaActualizacion"] if fila_local else None)
    
    fecha_nube_control = obtener_fecha_nube_tabla(nombre_tabla)

    print(f"📅 Fecha Local (Control): {fecha_local} | ☁️ Fecha Nube (Control): {fecha_nube_control}")

    # 🚀 FRENO DE MANO: Si las fechas coinciden exactamente, no hay nada que hacer.
    if fecha_local != "1900-01-01 00:00:00+00" and fecha_local == fecha_nube_control:
        print(f"✅ Fechas de control coinciden. La tabla '{nombre_tabla}' ya está sincronizada.")
        return 

    # Base para actualizar nuestra tabla de control al finalizar
    nueva_fecha_proceso = max(fecha_local, fecha_nube_control)

    # --- 3. SUBIDA (De Local a Nube para registros sincronizado = 0) ---
    if "sincronizado" in columnas_locales:
        cursor.execute(f"SELECT * FROM {nombre_tabla} WHERE sincronizado = 0")
        pendientes = cursor.fetchall()
        print(f"⬆️ Pendientes por subir: {len(pendientes)}")
        
        if pendientes:
            payload = []
            columnas_excluir = ['sincronizado', 'claveTemporal', 'sesionActiva', 
                                'dispositivoActual', 'intentosFallidos', 'horaPrimerFallido', 'bloqueadoHasta'] 
            
            for p in pendientes:
                diccionario_fila = dict(p)
                
                # Limpieza de columnas estrictamente locales
                for col in columnas_excluir:
                    if col in diccionario_fila:
                        del diccionario_fila[col]
                
                # Excepción por sintaxis en tabla usuarios
                if 'correo_e' in diccionario_fila:
                    diccionario_fila['correo-e'] = diccionario_fila.pop('correo_e')
                    
                # 🔥 FIX DE UTC: Forzamos la hora en UTC real (ej. 23:xx) justo antes de subir
                if 'fechaUltimaActualizacion' in diccionario_fila:
                    diccionario_fila['fechaUltimaActualizacion'] = obtener_fecha_utc_estandar()
                    
                payload.append(diccionario_fila)
                
            h_post = HEADERS.copy()
            h_post["Prefer"] = "return=representation, resolution=merge-duplicates"
            res = requests.post(f"{URL_BASE}/{nombre_tabla}", headers=h_post, json=payload)
            
            if res.status_code in [200, 201]:
                print(f"✅ Subida exitosa a Supabase.")
                for reg in res.json():
                    f_act = normalizar_fecha(reg.get("fechaUltimaActualizacion"))
                    # Marcar como sincronizado a nivel local y guardar el UTC devuelto
                    cursor.execute(f"UPDATE {nombre_tabla} SET sincronizado = 1, fechaUltimaActualizacion = ? WHERE {pk_col} = ?", 
                                   (f_act, reg.get(pk_col)))
                    if f_act > nueva_fecha_proceso: 
                        nueva_fecha_proceso = f_act
            else:
                print(f"❌ ERROR EN SUBIDA: {res.status_code} - {res.text}")
    else:
        print(f"ℹ️ La tabla '{nombre_tabla}' no maneja columna 'sincronizado'.")

    # --- 4. BAJADA Y RESOLUCIÓN DE FECHAS (De Nube a Local) ---
    params = {}
    if fecha_local != "1900-01-01 00:00:00+00":
        # Descargar solo lo modificado en la nube DESPUÉS de nuestra última marca local
        # Usamos gt (greater than) en vez de gte para evitar arrastrar registros idénticos
        params = {
            "fechaUltimaActualizacion": f"gt.{fecha_local}",
            "order": "fechaUltimaActualizacion.asc"
        }
    
    res = requests.get(f"{URL_BASE}/{nombre_tabla}", headers=HEADERS, params=params)
    
    if res.status_code == 200:
        registros_nube = res.json()
        print(f"📦 Registros modificados detectados en nube: {len(registros_nube)}")
        
        if registros_nube:
            cols_str = ", ".join(columnas_locales)
            vals_str = ", ".join([f":{c}" for c in columnas_locales])
            set_str = ", ".join([f"{c}=excluded.{c}" for c in columnas_locales if c != pk_col])
            
            # 🛠️ GANA LA ÚLTIMA FECHA: La condición WHERE excluded.fechaUltimaActualizacion > ...
            # asegura que si el registro local fue editado offline (y por ende tiene fecha mayor),
            # SQLite ignorará la versión antigua que llega de la nube.
            sql_upsert = f"""
                INSERT INTO {nombre_tabla} ({cols_str}) VALUES ({vals_str})
                ON CONFLICT({pk_col}) DO UPDATE SET {set_str}
                WHERE excluded.fechaUltimaActualizacion > {nombre_tabla}.fechaUltimaActualizacion
            """
            
            for r in registros_nube:
                f_r_nube = normalizar_fecha(r.get("fechaUltimaActualizacion"))
                datos_seguros = {}
                
                for col in columnas_locales:
                    if col == 'sincronizado':
                        datos_seguros[col] = 1 
                    elif col == 'fechaUltimaActualizacion':
                        datos_seguros[col] = f_r_nube
                    elif col == 'correo_e':
                        datos_seguros[col] = r.get('correo-e') 
                    else:
                        val = r.get(col)
                        datos_seguros[col] = 1 if val is True else 0 if val is False else val
                
                try:
                    cursor.execute(sql_upsert, datos_seguros)
                    if f_r_nube > nueva_fecha_proceso: 
                        nueva_fecha_proceso = f_r_nube
                except Exception as e:
                    print(f"  ⚠️ Error insertando/actualizando registro ID {r.get(pk_col)}: {e}")
    else:
        print(f"❌ ERROR EN BAJADA: {res.status_code} - {res.text}")

    # --- 5. CIERRE Y ACTUALIZACIÓN DE LA TABLA DE CONTROL ---
    if nueva_fecha_proceso > fecha_local:
        print(f"🆙 Actualizando tabla de control local para '{nombre_tabla}' a: {nueva_fecha_proceso}")
        
        # 5.1 Actualizar SQLite Local
        cursor.execute("""
            INSERT INTO actualizacionTablas (idTabla, nombreTabla, fechaUltimaActualizacion)
            VALUES (?, ?, ?)
            ON CONFLICT(nombreTabla) DO UPDATE SET fechaUltimaActualizacion = excluded.fechaUltimaActualizacion
        """, (str(uuid.uuid4()), nombre_tabla, nueva_fecha_proceso))
        
        # 5.2 Actualizar Supabase (Nube)
        print(f"☁️ Actualizando tabla de control en la nube para '{nombre_tabla}'...")
        payload_control = {
            "nombreTabla": nombre_tabla,
            "fechaUltimaActualizacion": nueva_fecha_proceso
        }
        h_control = HEADERS.copy()
        h_control["Prefer"] = "return=minimal, resolution=merge-duplicates"
        
        # Upsert usando la restricción UNIQUE de nombreTabla
        res_control = requests.post(
            f"{URL_BASE}/actualizacionTablas", 
            headers=h_control, 
            params={"on_conflict": "nombreTabla"}, 
            json=payload_control
        )
        
        if res_control.status_code in [200, 201, 204]:
            print(f"✅ Tabla de control en nube actualizada exitosamente.")
        else:
            print(f"⚠️ Advertencia: No se pudo actualizar el control en nube. {res_control.status_code} - {res_control.text}")
    
    conn.commit()
    print(f"--- ✨ Fin tabla: {nombre_tabla} ---\n")

# ================= ORQUESTADOR =================
def sincronizar_nube_local():
    db = LocalDB()
    conn = db.conectar()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # 📋 LISTA ORDENADA JERÁRQUICAMENTE
    orden_sincronizacion = [
        "usuarios",
        "dispositivosAutorizados",
        "clientes",
        "asignacionFacturas",
        "asignacionPedidos",
        "articulos",
        "institucion",
        "talla",
        "color",
        "material",
        "rutaAlmacenamiento",
        "estado",
        "pedidos",
        "detallePedidos",
        "pagos"
    ]
    
    try:
        # Sincronizamos tabla por tabla en el orden correcto
        for nombre_tabla in orden_sincronizacion:
            sincronizar_tabla_dinamica(nombre_tabla, cursor, conn)
            
        print("\n✅ Sincronización general completada exitosamente.")
        return True
        
    except Exception as e:
        print(f"❌ Fallo crítico durante la sincronización: {e}")
        conn.rollback()
        return False
        
    finally:
        conn.close()

if __name__ == "__main__":
    sincronizar_nube_local()
