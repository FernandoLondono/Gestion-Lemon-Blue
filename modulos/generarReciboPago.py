import os
from datetime import datetime
from reportlab.lib.pagesizes import portrait
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.units import cm

def generar_pdf_recibo(num_pedido, fecha, cliente, cedula, total, abono_actual, total_abonado, debe, ruta_logo=None):
    # Generar directorio y nombre del archivo
    directorio_base = os.path.dirname(os.path.abspath(__file__))
    ruta_destino = os.path.join(directorio_base, "recibos_pagos")
    
    if not os.path.exists(ruta_destino):
        os.makedirs(ruta_destino)
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    nombre_archivo = f"recibo_pago_{num_pedido}_{timestamp}.pdf"
    ruta_completa = os.path.join(ruta_destino, nombre_archivo)
    
    # --- MEDIDAS DE TU IMAGEN CORPORATIVA ---
    ancho_personalizado = 10 * cm
    alto_personalizado = 21 * cm 
    
    c = canvas.Canvas(ruta_completa, pagesize=(ancho_personalizado, alto_personalizado))
    ancho = ancho_personalizado
    alto = alto_personalizado
    
    y = alto - 30
    margen_izq = 15 
    margen_der = 15

    # 1. Logo (usando tu misma lógica)
    logo_cargado = False
    
    # Intentamos primero la ruta que viene de PyQt6, si no, la de la carpeta local
    rutas_posibles_logo = [
        ruta_logo if ruta_logo else "",
        os.path.join("imagenes", "logo.png"),
        os.path.join(os.path.dirname(directorio_base), "imagenes", "logo.png")
    ]
    
    for ruta in rutas_posibles_logo:
        if ruta and os.path.exists(ruta):
            try:
                logo = ImageReader(ruta) 
                c.drawImage(logo, margen_izq, y - 60, width=210, height=90, preserveAspectRatio=True)
                y -= 65 # Bajamos el cursor después del logo
                logo_cargado = True
                break
            except:
                continue
                
    if not logo_cargado:
        # Si no encuentra el logo por ninguna parte
        c.setFont("Helvetica-Bold", 14)
        c.drawString(margen_izq, y, "LEMON BLUE")
        y -= 20 
    
    # 2. Agregar Teléfono y Dirección
    c.setFont("Helvetica", 10)
    c.drawString(margen_izq, y, "Teléfono: 3122895047")
    y -= 12 
    c.drawString(margen_izq, y, "Dirección: Calle 29 # 30 - 24 El Carmen de Viboral")
    y -= 25 
    
    # --- TÍTULO: RECIBO DE PAGO ---
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(ancho / 2.0, y, "RECIBO DE PAGO")
    y -= 25
        
    # 3. Pedido y Fecha
    if isinstance(fecha, str):
        try:
            fecha_obj = datetime.strptime(fecha, "%Y-%m-%d")
            fecha_str = fecha_obj.strftime("%d-%m-%Y")
        except ValueError:
            fecha_str = fecha
    else:
        fecha_str = fecha.strftime("%d-%m-%Y")

    c.setFont("Helvetica-Bold", 10)
    c.drawString(margen_izq, y, f"Del pedido N°: {num_pedido}")
    c.drawRightString(ancho - margen_izq, y, f"Fecha: {fecha_str}")
    y -= 20
    
    # 4. Cliente y Cédula
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margen_izq, y, f"Cliente: {cliente}")
    y -= 15
    c.drawString(margen_izq, y, f"Cédula: {cedula}")
    y -= 30
    
    # Línea separadora punteada opcional antes de los totales
    c.setLineWidth(0.5)
    c.setDash(2, 2)
    c.line(margen_izq, y + 10, ancho - margen_der, y + 10)
    c.setDash()

    # 5. Totales
    col_etiquetas = ancho * 0.40  # Se ajustó a 0.40 para dar espacio al texto "TOTAL ABONADO"
    margen_der_totales = ancho - 15

    # Función interna para asegurar que se muestre como $ COP
    def formato_moneda(valor):
        try:
            v = float(valor)
            return f"${v:,.0f}".replace(",", ".")
        except:
            return str(valor)

    valor_total = formato_moneda(total)
    valor_abono_actual = formato_moneda(abono_actual)
    valor_total_abonado = formato_moneda(total_abonado)
    valor_debe = formato_moneda(debe)

    c.setFont("Helvetica-Bold", 10)
    c.drawString(col_etiquetas, y, "TOTAL:")
    c.drawRightString(margen_der_totales, y, valor_total)
    y -= 15
        
    c.setFont("Helvetica", 10)
    c.drawString(col_etiquetas, y, "ABONO:")
    c.drawRightString(margen_der_totales, y, valor_abono_actual)
    y -= 15

    c.setFont("Helvetica", 10)
    c.drawString(col_etiquetas, y, "TOTAL ABONADO:")
    c.drawRightString(margen_der_totales, y, valor_total_abonado)
    y -= 15

    c.setFont("Helvetica-Bold", 10)
    c.drawString(col_etiquetas, y, "DEBE:")
    c.drawRightString(margen_der_totales, y, valor_debe)
    
    # 6. Despedida
    y -= 30
    c.setFont("Helvetica-Oblique", 10)
    c.drawCentredString(ancho / 2.0, y, "¡Gracias por elegirnos!")

    c.save()
    print(f"PDF generado en: {ruta_completa}")
    
    return ruta_completa