import os
from datetime import datetime
from reportlab.lib.pagesizes import portrait
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import Paragraph

def crear_pdf_pedido(ruta_destino, num_pedido, fecha, nombre_cliente, cedula, detalles, total, abono, debe):
    nombre_archivo = f"pedido_{num_pedido}.pdf"
    ruta_completa = os.path.join(ruta_destino, nombre_archivo)
    
    ancho_personalizado = 10 * cm
    alto_personalizado = 21 * cm 
    
    c = canvas.Canvas(ruta_completa, pagesize=(ancho_personalizado, alto_personalizado))
    ancho = ancho_personalizado
    alto = alto_personalizado
    
    y = alto - 30
    margen_izq = 15 
    margen_der = 15
    ancho_utilizable = ancho - margen_izq - margen_der

    # 1. Logo
    try:
        ruta_logo = os.path.join("imagenes", "logo.png")
        logo = ImageReader(ruta_logo) 
        c.drawImage(logo, margen_izq, y - 60, width=210, height=90, preserveAspectRatio=True)
        y -= 65 # Bajamos el cursor después del logo
    except Exception as e:
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margen_izq, y, "LEMON BLUE")
        y -= 20 # Bajamos el cursor si solo se puso texto 
    
    # Agregar Teléfono y Dirección
    c.setFont("Helvetica", 10)
    c.drawString(margen_izq, y, "Teléfono: 3122895047")
    y -= 12 # Bajamos un poco para la dirección
    c.drawString(margen_izq, y, "Dirección: Calle 29 # 30 - 24 El Carmen de Viboral")
    y -= 25 # Damos un margen antes del siguiente bloque
    
        
    # 2. Pedido y Fecha
    if isinstance(fecha, str):
        try:
            # Si la fecha viene como string en formato YYYY-MM-DD
            fecha_obj = datetime.strptime(fecha, "%Y-%m-%d")
            fecha_str = fecha_obj.strftime("%d-%m-%Y")
        except ValueError:
            # Si ya viene formateada o en otro formato
            fecha_str = fecha
    else:
        # Si la fecha es un objeto datetime o date
        fecha_str = fecha.strftime("%d-%m-%Y")

    # 2. Pedido y Fecha
    c.setFont("Helvetica-Bold", 10)
    c.drawString(margen_izq, y, f"Pedido N°: {num_pedido}")
    c.drawRightString(ancho - margen_izq, y, f"Fecha: {fecha_str}")
    y -= 20
    
    
    # 3. Cliente y Cédula
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margen_izq, y, f"Cliente: {nombre_cliente}")
    y -= 15
    c.drawString(margen_izq, y, f"Cédula: {cedula}")
    y -= 25
    
    # 4. Detalles del Pedido
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margen_izq, y, "Detalles del Pedido:")
    y -= 15

    # Configuración de estilos para los párrafos
    estilos = getSampleStyleSheet()
    estilo_detalle = ParagraphStyle(
        'EstiloDetalle',
        parent=estilos['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14 # Espaciado entre líneas
    )
    estilo_subtexto = ParagraphStyle(
        'EstiloSubtexto',
        parent=estilos['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=10,
        leading=12,
        leftIndent=5 # Sangría izquierda
    )
    
    for item in detalles:
        # 1. Título principal del item con la Institución y el Precio
        texto_detalle = f"<b>{item['cantidad']} x {item['articulo']}</b> ({item['institucion']}) - {item['precio']}"
        
        # 2. Subtexto organizado en varias líneas usando <br/>
        sub_texto = (
            f"Talla: {item['talla']} | Color: {item['color']} | Material: {item['material']}<br/>"
            f"Detalle: {item['descripcion']}<br/>"
            f"Entrega: {item['fecha_entrega']}"
        )
        
        # --- Dibujar Detalle Principal ---
        p1 = Paragraph(texto_detalle, estilo_detalle)
        w, h = p1.wrap(ancho_utilizable, y) 
        
        if y - h < 80: # Salto de página si no cabe el párrafo
            c.showPage()
            y = alto - 30
        
        p1.drawOn(c, margen_izq, y - h)
        y -= h + 2 

        # --- Dibujar Subtexto (Descripción larga y atributos) ---
        p2 = Paragraph(sub_texto, estilo_subtexto)
        w, h = p2.wrap(ancho_utilizable - 5, y) 
        
        if y - h < 80:
            c.showPage()
            y = alto - 30
            
        p2.drawOn(c, margen_izq, y - h)
        y -= h + 15 

    # 5. Totales
    y -= 10
    if y < 100:
        c.showPage()
        y = alto - 30

    col_etiquetas = ancho * 0.5 
    margen_der_totales = ancho - 15

    valor_total = total if total else "$0"
    valor_abono = abono if abono else "$0"
    valor_debe = debe if debe else "$0"

    c.setFont("Helvetica-Bold", 10)
    c.drawString(col_etiquetas, y, "TOTAL:")
    c.drawRightString(margen_der_totales, y, f"{valor_total}")
    y -= 15
        
    c.setFont("Helvetica", 10)
    c.drawString(col_etiquetas, y, "ABONO:")
    c.drawRightString(margen_der_totales, y, f"{valor_abono}")
    y -= 15

    c.setFont("Helvetica-Bold", 10)
    c.drawString(col_etiquetas, y, "DEBE:")
    c.drawRightString(margen_der_totales, y, f"{valor_debe}")
    
    # ---------------------------------------------------------
    # --- NUEVA LÓGICA: AVISO SI EL ABONO ES MENOR AL 50% ---
    # ---------------------------------------------------------
    def limpiar_monto(texto):
        if not texto: return 0.0
        solo_numeros = "".join(filter(str.isdigit, str(texto)))
        return float(solo_numeros) if solo_numeros else 0.0

    total_num = limpiar_monto(total)
    abono_num = limpiar_monto(abono)

    if abono_num < (total_num * 0.50):
        y -= 25 # Separación extra debajo de los totales
        
        # Validar que no se salga de la página
        if y < 50:
            c.showPage()
            y = alto - 30
            
        estilo_alerta = ParagraphStyle(
            'EstiloAlerta',
            parent=estilos['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            alignment=1, # Alineación centrada (1)
            leading=11
        )
        texto_alerta = "El pedido se entregará 30 días después de realizar el abono correspondiente al 50%."
        
        p_alerta = Paragraph(texto_alerta, estilo_alerta)
        w, h = p_alerta.wrap(ancho_utilizable, y)
        p_alerta.drawOn(c, margen_izq, y - h)
        y -= h # Restamos el tamaño que ocupó el bloque de texto
    # ---------------------------------------------------------

    # 6. Despedida
    y -= 30
    c.setFont("Helvetica-Oblique", 10)
    c.drawCentredString(ancho / 2.0, y, "¡Gracias por elegirnos!")

    c.save()
    print(f"PDF generado en: {ruta_completa}")