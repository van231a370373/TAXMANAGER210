"""
Export utilities for PDF and Excel reports
"""
import pandas as pd
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from datetime import datetime
from utils.formatters import format_currency, format_percentage

def export_ejercicio_to_excel(ejercicio_data, ingresos, gastos_directos, gastos_fijos, totales=None, muebles=None):
    """
    Export fiscal exercise data to Excel file
    
    Args:
        totales: dict with keys: total_ingresos, total_gastos_directos, total_gastos_fijos, 
                 total_amortizacion, total_imputacion, base_imponible, cuota
    
    Returns: BytesIO buffer with Excel file
    """
    output = BytesIO()
    
    if totales is None:
        totales = {}
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_resumen = pd.DataFrame([
            {'Concepto': 'Ingresos por Alquiler', 'Importe': totales.get('total_ingresos', 0)},
            {'Concepto': 'Imputación Renta', 'Importe': totales.get('total_imputacion', 0)},
            {'Concepto': 'Gastos Directos', 'Importe': totales.get('total_gastos_directos', 0)},
            {'Concepto': 'Gastos Fijos', 'Importe': totales.get('total_gastos_fijos', 0)},
            {'Concepto': 'Amortización Total', 'Importe': totales.get('total_amortizacion', 0)},
            {'Concepto': 'Base Imponible', 'Importe': totales.get('base_imponible', 0)},
            {'Concepto': 'Cuota (19%)', 'Importe': totales.get('cuota', 0)},
        ])
        df_resumen.to_excel(writer, sheet_name='Resumen', index=False)
        
        if ingresos:
            df_ingresos = pd.DataFrame(ingresos)
            if not df_ingresos.empty:
                columns_to_keep = ['fecha', 'inquilino', 'check_in', 'check_out', 'noches', 'importe']
                df_ingresos = df_ingresos[[col for col in columns_to_keep if col in df_ingresos.columns]]
                df_ingresos.to_excel(writer, sheet_name='Ingresos', index=False)
        
        if gastos_directos:
            df_gastos_d = pd.DataFrame(gastos_directos)
            if not df_gastos_d.empty:
                columns_to_keep = ['fecha', 'concepto', 'clasificacion', 'importe', 'numero_factura']
                df_gastos_d = df_gastos_d[[col for col in columns_to_keep if col in df_gastos_d.columns]]
                df_gastos_d.to_excel(writer, sheet_name='Gastos Directos', index=False)
        
        if gastos_fijos:
            df_gastos_f = pd.DataFrame(gastos_fijos)
            if not df_gastos_f.empty:
                columns_to_keep = ['fecha', 'tipo', 'importe_total', 'importe_deducible']
                df_gastos_f = df_gastos_f[[col for col in columns_to_keep if col in df_gastos_f.columns]]
                df_gastos_f.to_excel(writer, sheet_name='Gastos Fijos', index=False)
    
    output.seek(0)
    return output

def export_ejercicio_to_pdf(ejercicio_data, propiedad_data, cliente_data, totales=None):
    """
    Export fiscal exercise summary to PDF
    
    Args:
        totales: dict with keys: total_ingresos, total_gastos_directos, total_gastos_fijos, 
                 total_amortizacion, total_imputacion, base_imponible, cuota
    
    Returns: BytesIO buffer with PDF file
    """
    if totales is None:
        totales = {}
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1f77b4'),
        spaceAfter=30,
        alignment=TA_CENTER
    )
    
    story = []
    
    title = Paragraph(f"Informe Fiscal - Ejercicio {ejercicio_data.get('ejercicio', 'N/A')}", title_style)
    story.append(title)
    story.append(Spacer(1, 12))
    
    info_data = [
        ['Cliente:', cliente_data.get('nombre', 'N/A')],
        ['NIF:', cliente_data.get('nif', 'N/A')],
        ['Propiedad:', propiedad_data.get('direccion', 'N/A')],
        ['Fecha:', datetime.now().strftime('%d/%m/%Y')],
    ]
    
    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))
    
    story.append(Paragraph("Resumen Fiscal", styles['Heading2']))
    story.append(Spacer(1, 12))
    
    resumen_data = [
        ['Concepto', 'Importe'],
        ['Ingresos por Alquiler', format_currency(totales.get('total_ingresos', 0))],
        ['(+) Imputación Renta', format_currency(totales.get('total_imputacion', 0))],
        ['(-) Gastos Directos', format_currency(totales.get('total_gastos_directos', 0))],
        ['(-) Gastos Fijos', format_currency(totales.get('total_gastos_fijos', 0))],
        ['(-) Amortización Total', format_currency(totales.get('total_amortizacion', 0))],
        ['Base Imponible', format_currency(totales.get('base_imponible', 0))],
        ['Cuota (19%)', format_currency(totales.get('cuota', 0))],
    ]
    
    resumen_table = Table(resumen_data, colWidths=[4*inch, 2*inch])
    resumen_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f77b4')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, -2), (-1, -1), 'Helvetica-Bold'),
        ('BACKGROUND', (0, -2), (-1, -1), colors.lightblue),
    ]))
    story.append(resumen_table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer

def export_kpis_to_excel(kpis_data, ejercicio, propiedad):
    """
    Export KPIs analysis to Excel
    
    Returns: BytesIO buffer with Excel file
    """
    output = BytesIO()
    
    df_kpis = pd.DataFrame([kpis_data])
    
    df_kpis = df_kpis.T
    df_kpis.columns = ['Valor']
    df_kpis.index.name = 'KPI'
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df_kpis.to_excel(writer, sheet_name='KPIs')
    
    output.seek(0)
    return output
