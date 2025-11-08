"""
Fiscal calculation utilities for property rental management
"""
from decimal import Decimal
from typing import Dict, Optional, Tuple

def calculate_amortization_inmueble(
    valor_amortizable: float,
    dias_propiedad: int,
    dias_alquilados: int,
    porcentaje: float = 0.03
) -> float:
    """
    Calculate property amortization (3% annually, prorated by occupation)
    
    Formula: valor_amortizable × 3% × (dias_alquilados / dias_propiedad)
    """
    if dias_propiedad == 0:
        return 0.0
    
    amortizacion_anual = valor_amortizable * porcentaje
    amortizacion_ejercicio = amortizacion_anual * (dias_alquilados / dias_propiedad)
    
    return round(amortizacion_ejercicio, 2)

def calculate_amortization_muebles(
    importe_mueble: float,
    dias_propiedad: int,
    dias_alquilados: int,
    porcentaje: float = 0.10
) -> float:
    """
    Calculate furniture amortization (10% annually, prorated by occupation)
    
    Formula: importe × 10% × (dias_alquilados / dias_propiedad)
    """
    if dias_propiedad == 0:
        return 0.0
    
    deduccion_anual = importe_mueble * porcentaje
    amortizacion_ejercicio = deduccion_anual * (dias_alquilados / dias_propiedad)
    
    return round(amortizacion_ejercicio, 2)

def calculate_gasto_fijo_deducible(
    importe_total: float,
    dias_propiedad: int,
    dias_alquilados: int
) -> float:
    """
    Calculate deductible fixed expense (prorated by occupation)
    
    Formula: importe_total × (dias_alquilados / dias_propiedad)
    """
    if dias_propiedad == 0:
        return 0.0
    
    importe_deducible = importe_total * (dias_alquilados / dias_propiedad)
    
    return round(importe_deducible, 2)

def calculate_imputacion_renta(
    valor_catastral: float,
    valor_catastral_revisado: bool,
    dias_propiedad: int,
    dias_alquilados: int,
    num_titulares: int = 1
) -> float:
    """
    Calculate rental income imputation for non-rented days
    
    Formula: Valor catastral × coef × (dias_no_alquilados / 365) / num_titulares
    Coefficient: 1.1% if cadastral value revised, 2% otherwise
    """
    dias_no_alquilados = dias_propiedad - dias_alquilados
    
    if dias_no_alquilados <= 0:
        return 0.0
    
    porcentaje_imputacion = 0.011 if valor_catastral_revisado else 0.02
    
    imputacion_total = valor_catastral * porcentaje_imputacion * (dias_no_alquilados / 365.0)
    
    imputacion_por_titular = imputacion_total / num_titulares
    
    return round(imputacion_por_titular, 2)

def calculate_prorrateo(
    valor_catastral_vivienda: float,
    valor_catastral_garaje: float,
    importe_total: float
) -> Tuple[float, float]:
    """
    Calculate prorating between dwelling and garage based on cadastral values
    
    Returns: (importe_vivienda, importe_garaje)
    """
    total_catastral = valor_catastral_vivienda + valor_catastral_garaje
    
    if total_catastral == 0:
        return (importe_total, 0.0)
    
    porcentaje_vivienda = valor_catastral_vivienda / total_catastral
    porcentaje_garaje = valor_catastral_garaje / total_catastral
    
    importe_vivienda = round(importe_total * porcentaje_vivienda, 2)
    importe_garaje = round(importe_total * porcentaje_garaje, 2)
    
    return (importe_vivienda, importe_garaje)

def calculate_base_imponible(
    ingresos: float,
    amortizacion_inmueble: float,
    amortizacion_muebles: float,
    gastos_directos: float,
    gastos_fijos_deducibles: float,
    imputacion_renta: float = 0.0
) -> float:
    """
    Calculate taxable base
    
    Formula: Ingresos + Imputación Renta - Amortizaciones - Gastos
    """
    base = ingresos + imputacion_renta - amortizacion_inmueble - amortizacion_muebles - gastos_directos - gastos_fijos_deducibles
    
    return round(base, 2)

def calculate_cuota(
    base_imponible: float,
    tipo_impositivo: float = 0.19
) -> float:
    """
    Calculate tax quota
    
    Formula: Base imponible × Tipo impositivo (default 19%)
    """
    cuota = base_imponible * tipo_impositivo
    
    return round(cuota, 2)

def calculate_porcentaje_ocupacion(
    dias_propiedad: int,
    dias_alquilados: int
) -> float:
    """
    Calculate occupation percentage
    
    Formula: (dias_alquilados / dias_propiedad) × 100
    """
    if dias_propiedad == 0:
        return 0.0
    
    porcentaje = (dias_alquilados / dias_propiedad) * 100
    
    return round(porcentaje, 2)

def calculate_kpis(
    ingresos_totales: float,
    gastos_totales: float,
    noches_vendidas: int,
    noches_totales: int,
    inversion_total: float,
    cuota_impuestos: float
) -> Dict[str, float]:
    """
    Calculate comprehensive KPIs for property performance
    
    Returns dictionary with:
    - ADR (Average Daily Rate)
    - RevPAR (Revenue Per Available Room)
    - Ocupacion (Occupation rate %)
    - ROI Bruto (Gross ROI %)
    - ROI Neto (Net ROI %)
    - Margen Neto (Net margin %)
    - Presion Fiscal (Tax pressure %)
    - Beneficio Neto (Net profit)
    """
    kpis = {}
    
    kpis['adr'] = round(ingresos_totales / noches_vendidas, 2) if noches_vendidas > 0 else 0.0
    
    kpis['revpar'] = round(ingresos_totales / noches_totales, 2) if noches_totales > 0 else 0.0
    
    kpis['ocupacion'] = round((noches_vendidas / noches_totales) * 100, 2) if noches_totales > 0 else 0.0
    
    beneficio_neto = ingresos_totales - gastos_totales
    kpis['beneficio_neto'] = round(beneficio_neto, 2)
    
    kpis['roi_bruto'] = round((ingresos_totales / inversion_total) * 100, 2) if inversion_total > 0 else 0.0
    
    kpis['roi_neto'] = round((beneficio_neto / inversion_total) * 100, 2) if inversion_total > 0 else 0.0
    
    kpis['margen_neto'] = round((beneficio_neto / ingresos_totales) * 100, 2) if ingresos_totales > 0 else 0.0
    
    kpis['presion_fiscal'] = round((cuota_impuestos / ingresos_totales) * 100, 2) if ingresos_totales > 0 else 0.0
    
    kpis['gasto_por_noche'] = round(gastos_totales / noches_vendidas, 2) if noches_vendidas > 0 else 0.0
    
    return kpis
