import sqlite3

class LocalDB:
    def __init__(self, db_name="lemon_blue.db"):
        self.db_name = db_name
        self.inicializar_tablas_base()

    def conectar(self):
        """Devuelve una conexión lista para usar."""
        return sqlite3.connect(self.db_name)

    def inicializar_tablas_base(self):
        """Crea la estructura necesaria si no existe."""
        conn = self.conectar()
        cursor = conn.cursor()
        # Aquí definimos la tabla usuarios con todos tus campos de Supabase + control
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS usuarios (
                idUsuario TEXT PRIMARY KEY,
                creado TEXT NOT NULL,
                nombre TEXT,
                apellidos TEXT,
                usuario TEXT NOT NULL UNIQUE,
                contrasena TEXT,
                correo_e TEXT,
                rol TEXT DEFAULT 'operativo1',
                habilitado INTEGER DEFAULT 0,
                claveTemporal INTEGER DEFAULT 0,
                sesionActiva INTEGER DEFAULT 0,
                dispositivoActual TEXT,
                intentosFallidos INTEGER DEFAULT 0,
                horaPrimerFallido TEXT,
                bloqueadoHasta TEXT,
                sincronizado INTEGER DEFAULT 0, 
                fechaUltimaActualizacion TEXT,
                CONSTRAINT superadmin_siempre_activo CHECK (usuario != 'superadmin' OR habilitado = 1)
            );
                CREATE TABLE IF NOT EXISTS actualizacionTablas (
                idTabla TEXT PRIMARY KEY,
                nombreTabla TEXT UNIQUE NOT NULL,
                fechaUltimaActualizacion TEXT NOT NULL 
            );
                             
                CREATE TABLE IF NOT EXISTS dispositivosAutorizados (
                idDispositivo TEXT PRIMARY KEY,
                creado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fechaUltimaActualizacion TEXT NOT NULL,
                nombre TEXT NOT NULL,
                sincronizado INTEGER DEFAULT 0,
                habilitado INTEGER DEFAULT 0
            );
                             
                CREATE TABLE IF NOT EXISTS clientes (
                idCliente TEXT PRIMARY KEY,
                creado TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                fechaUltimaActualizacion TEXT NOT NULL,
                numeroCedula INTEGER,
                numeroCelular INTEGER,
                nombre TEXT NOT NULL,
                creadoPor TEXT,
                sincronizado INTEGER DEFAULT 0,
                             
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                             
                CREATE TABLE IF NOT EXISTS asignacionFacturas (
                facturaActual INTEGER PRIMARY KEY AUTOINCREMENT,
                fechaCreacion DATETIME NOT NULL,
                idDispositivo TEXT DEFAULT (lower(hex(randomblob(4)) || '-' || hex(randomblob(2)) || '-4' || substr(hex(randomblob(2)),2) || '-' || substr('89ab',abs(random()) % 4 + 1, 1) || substr(hex(randomblob(2)),2) || '-' || hex(randomblob(6)))),
                inicioRango INTEGER,
                finRango INTEGER,
                inicioReserva INTEGER,
                finReserva INTEGER,
                fechaUltimaActualizacion DATETIME,
                FOREIGN KEY (idDispositivo) REFERENCES dispositivosAutorizados(idDispositivo)
            );

                CREATE TABLE IF NOT EXISTS asignacionPedidos (
                pedidoActual INTEGER PRIMARY KEY AUTOINCREMENT,
                fechaCreacion DATETIME NOT NULL,
                idDispositivo TEXT DEFAULT (lower(hex(randomblob(4)) || '-' || hex(randomblob(2)) || '-4' || substr(hex(randomblob(2)), 2) || '-' || substr('89ab', abs(random()) % 4 + 1, 1) || substr(hex(randomblob(2)), 2) || '-' || hex(randomblob(6)))),
                inicioRango INTEGER,
                finRango INTEGER,
                inicioReserva INTEGER,
                finReserva INTEGER,
                fechaUltimaActualizacion DATETIME,
                FOREIGN KEY(idDispositivo) REFERENCES dispositivosAutorizados(idDispositivo)
            );
            
                CREATE TABLE IF NOT EXISTS articulos (
                idArticulo TEXT PRIMARY KEY,
                creado TEXT,
                creadoPor TEXT,
                nombre TEXT UNIQUE,
                fechaUltimaActualizacion DATETIME,
                sincronizado INTEGER DEFAULT 0,
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                CREATE TABLE IF NOT EXISTS institucion (
                idInstitucion TEXT PRIMARY KEY,
                creado TEXT,
                creadoPor TEXT,
                nombre TEXT UNIQUE,
                fechaUltimaActualizacion DATETIME,
                sincronizado INTEGER DEFAULT 0,
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                CREATE TABLE IF NOT EXISTS talla (
                idTalla TEXT PRIMARY KEY,
                creado TEXT,
                creadoPor TEXT,
                nombre TEXT UNIQUE,
                fechaUltimaActualizacion DATETIME,
                sincronizado INTEGER DEFAULT 0,
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                             
                CREATE TABLE IF NOT EXISTS color (
                idColor TEXT PRIMARY KEY,
                creado TEXT,
                creadoPor TEXT,
                nombre TEXT UNIQUE,
                fechaUltimaActualizacion DATETIME,
                sincronizado INTEGER DEFAULT 0,
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                             
                CREATE TABLE IF NOT EXISTS material (
                idMaterial TEXT PRIMARY KEY,
                creado TEXT,
                creadoPor TEXT,
                nombre TEXT UNIQUE,
                fechaUltimaActualizacion DATETIME,
                sincronizado INTEGER DEFAULT 0,
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario)
            );
                
                CREATE TABLE IF NOT EXISTS rutaAlmacenamiento (
                idRuta TEXT PRIMARY KEY,
                creado TEXT,
                nombre TEXT UNIQUE,
                ruta TEXT,
                fechaUltimaActualizacion DATETIME
            );
                             
                CREATE TABLE IF NOT EXISTS pedidos (
                idPedido TEXT PRIMARY KEY,
                creado TEXT NOT NULL,
                creadoPor TEXT,
                cliente TEXT,
                total REAL,
                abono REAL,
                fechaUltimaActualizacion TEXT,
                sincronizado INTEGER DEFAULT 0,
                numeroPedido INTEGER,
                
                FOREIGN KEY (numeroPedido) REFERENCES asignacionPedidos(pedidoActual),
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario),
                FOREIGN KEY (cliente) REFERENCES clientes(idCliente)
            );
                             
                CREATE TABLE IF NOT EXISTS detallePedidos (
                idDetallePedido TEXT PRIMARY KEY,
                articulo TEXT,
                precio REAL DEFAULT 0,
                institucion TEXT,
                talla TEXT,
                color TEXT,
                material TEXT,
                descripcion TEXT,
                nota TEXT,
                fechaUltimaActualizacion TEXT,
                fechaEntrega TEXT,
                pedido TEXT,
                estado TEXT,
                sincronizado INTEGER DEFAULT 0,
                entregadoFecha TEXT,
                empacadoFecha TEXT,
                empacadoPor TEXT,
                entregadoPor TEXT,
                
                FOREIGN KEY (articulo) REFERENCES articulos(idArticulo),
                FOREIGN KEY (color) REFERENCES color(idColor),
                FOREIGN KEY (institucion) REFERENCES institucion(idInstitucion),
                FOREIGN KEY (material) REFERENCES material(idMaterial),
                FOREIGN KEY (talla) REFERENCES talla(idTalla),
                FOREIGN KEY (pedido) REFERENCES pedidos(idPedido),
                FOREIGN KEY (empacadoPor) REFERENCES usuarios(idUsuario),
                FOREIGN KEY (entregadoPor) REFERENCES usuarios(idUsuario),
                FOREIGN KEY (estado) REFERENCES estado(idEstado)
            );
                CREATE TABLE IF NOT EXISTS estado (
                idEstado TEXT PRIMARY KEY NOT NULL,
                creado TEXT NOT NULL,
                nombre TEXT,
                sincronizado INTEGER DEFAULT 0,
                fechaUltimaActualizacion TEXT,
                orden INTEGER
             );
                             
            
                CREATE TABLE IF NOT EXISTS pagos (
                idPago TEXT PRIMARY KEY NOT NULL,
                creado TEXT NOT NULL,
                creadoPor TEXT,
                valor REAL,
                fechaPago TEXT,
                pedido TEXT,
                fechaUltimaActualizacion TEXT,
                             
                FOREIGN KEY (creadoPor) REFERENCES usuarios(idUsuario),
                FOREIGN KEY (pedido) REFERENCES pedidos(idPedido)
                
             );
                             
        
                
                        
        """)
        conn.commit()
        conn.close()