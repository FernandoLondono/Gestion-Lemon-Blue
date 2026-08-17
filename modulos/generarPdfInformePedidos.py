import os
from datetime import datetime
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def crear_pdf_documento(ruta_destino, nombre_archivo, titulo_principal, subtitulo, datos, encabezados):
    try:
        if not os.path.exists(ruta_destino):
            os.makedirs(ruta_destino, exist_ok=True)

        ruta_completa = os.path.join(ruta_destino, nombre_archivo)
        
        doc = SimpleDocTemplate(ruta_completa, pagesize=landscape(letter),
                                leftMargin=15, rightMargin=15, topMargin=20, bottomMargin=20)
        elementos = []
        estilos = getSampleStyleSheet()
        
        # 1. Crear un estilo para las celdas con ajuste de texto
        estilo_celda = ParagraphStyle(
            'EstiloCelda',
            parent=estilos['Normal'],
            fontSize=7,
            leading=8,  # Espaciado entre líneas
            alignment=1, # 0=Izquierda, 1=Centro, 2=Derecha
            wordWrap='LTR'
        )

        # 2. Convertir todos los datos (y encabezados) a objetos Paragraph
        # Esto es lo que permite el "wrap" (ajuste de línea)
        datos_procesados = []
        
        # Procesar encabezados
        encabezados_parrafo = [Paragraph(f"<b>{h}</b>", estilo_celda) for h in encabezados]
        datos_procesados.append(encabezados_parrafo)
        
        # Procesar filas de datos
        for fila in datos:
            fila_parrafo = [Paragraph(str(celda), estilo_celda) for celda in fila]
            datos_procesados.append(fila_parrafo)

        # 3. Definir anchos de columna (Opcional pero RECOMENDADO)
        # Si tienes 11 columnas en landscape (792 puntos), podrías asignar un ancho fijo a cada una.
        ancho_total = 760 # Aproximado restando márgenes
        #ancho_columna = ancho_total / len(encabezados)
        # 3. Definir anchos de columna personalizados (Total aprox 760-762 puntos)
        # Ajusta estos números según sientas que falta o sobra espacio
        
        # Ejemplo para 11 columnas basándome en tus prioridades:
        anchos = [
            30,  # 1. N° (Disminuido)
            100, # 2. Cliente (Aumentado)
            30,  # 3. Cant (Bajado)
            60,  # 4. articulo (Bajado)
            60,  # 5. institucion (Bajado)
            30, # 6. talla (Subido)
            55, # 7. color (Subido)
            150,  # 8. descripcion extra...
            150,  # 9. Columna extra...
            50,  # 10. Columna extra...
            45   # 11. Columna extra...
        ]

        # Si tienes menos o más columnas, asegúrate de que la lista 'anchos' 
        # tenga la misma longitud que tu lista de encabezados.
        t = Table(datos_procesados, repeatRows=1, colWidths=anchos)

        #t = Table(datos_procesados, repeatRows=1, colWidths=[ancho_columna] * len(encabezados))
        
        estilo_tabla = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#007bff")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 1), (-1, -1), colors.whitesmoke),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'), # Cambiado a TOP para que se vea mejor si una fila crece mucho
        ])
        t.setStyle(estilo_tabla)

        # Títulos
        fecha_actual = datetime.now().strftime("%d-%m-%Y")
        elementos.append(Paragraph(f"<b>{titulo_principal} - {fecha_actual}</b>", estilos['Title']))
        elementos.append(Paragraph(subtitulo, estilos['Normal']))
        elementos.append(Spacer(1, 20))

        elementos.append(t)
        doc.build(elementos)
        return ruta_completa
    except Exception as e:
        print(f"Error generando PDF: {e}")
        return None