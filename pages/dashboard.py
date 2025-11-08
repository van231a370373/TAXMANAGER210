import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_currency, format_percentage, format_number
from utils.calculations import (
    calculate_amortization_inmueble,
    calculate_amortization_muebles,
    calculate_imputacion_renta,
    calculate_base_imponible,
    calculate_cuota,
    calculate_porcentaje_ocupacion
)

def show():
    st.markdown('<div class="main-header">📊 Dashboard Fiscal</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Resumen y análisis fiscal por ejercicio</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    # Aplicar filtro de cliente global
    cliente_id_filtro = st.session_state.get('selected_cliente_id')
    
    try:
        query = supabase.table('ejercicios_fiscales').select(
            'id, ejercicio, propiedad_id, propiedades(direccion, num_titulares, cliente_id, clientes(nombre))'
        )
        
        # Filtrar por cliente si está seleccionado
        if cliente_id_filtro:
            # Obtener propiedades del cliente
            props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
            if props_cliente.data:
                prop_ids = [p['id'] for p in props_cliente.data]
                query = query.in_('propiedad_id', prop_ids)
            else:
                st.info("Este cliente no tiene ejercicios fiscales registrados.")
                return
        
        ejercicios_response = query.order('ejercicio', desc=True).execute()
        
        if not ejercicios_response.data:
            if cliente_id_filtro:
                st.info("Este cliente no tiene ejercicios fiscales registrados.")
            else:
                st.warning("⚠️ No hay ejercicios fiscales registrados.")
            return
        
        ejercicios_options = {
            f"{e['ejercicio']} - {e['propiedades']['direccion']} - {e['propiedades']['clientes']['nombre'] if e['propiedades'].get('clientes') else 'N/A'}": e['id'] 
            for e in ejercicios_response.data
        }
        
        selected = st.selectbox("Seleccionar Ejercicio Fiscal", list(ejercicios_options.keys()))
        ejercicio_id = ejercicios_options[selected]
        
        show_dashboard_ejercicio(supabase, ejercicio_id)
    
    except Exception as e:
        st.error(f"Error: {str(e)}")

def show_dashboard_ejercicio(supabase, ejercicio_id):
    try:
        ejercicio_response = supabase.table('ejercicios_fiscales').select(
            '*, propiedades(*, clientes(*))'
        ).eq('id', ejercicio_id).execute()
        
        if not ejercicio_response.data:
            st.error("Ejercicio no encontrado")
            return
        
        ejercicio = ejercicio_response.data[0]
        propiedad = ejercicio['propiedades']
        cliente = propiedad.get('clientes', {})
        
        st.markdown(f"## Ejercicio {ejercicio['ejercicio']}")
        st.markdown(f"**Propiedad:** {propiedad['direccion']}")
        st.markdown(f"**Cliente:** {cliente.get('nombre', 'N/A')}")
        
        st.markdown("---")
        
        col1, col2, col3, col4 = st.columns(4)
        
        porcentaje_ocupacion = calculate_porcentaje_ocupacion(
            ejercicio['dias_propiedad'],
            ejercicio['dias_alquilados']
        )
        
        with col1:
            st.metric("Días Propiedad", ejercicio['dias_propiedad'])
        
        with col2:
            st.metric("Días Alquilados", ejercicio['dias_alquilados'])
        
        with col3:
            st.metric("% Ocupación", f"{porcentaje_ocupacion:.2f}%")
        
        with col4:
            st.metric("Titulares", propiedad.get('num_titulares', 1))
        
        st.markdown("---")
        
        ingresos_response = supabase.table('ingresos').select('*').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_ingresos = sum([i['importe'] for i in ingresos_response.data]) if ingresos_response.data else 0
        
        gastos_directos_response = supabase.table('gastos_directos').select('*').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_gastos_directos = sum([g['importe'] for g in gastos_directos_response.data]) if gastos_directos_response.data else 0
        
        gastos_fijos_response = supabase.table('gastos_fijos').select('*').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_gastos_fijos = sum([g.get('importe_deducible', 0) or 0 for g in gastos_fijos_response.data]) if gastos_fijos_response.data else 0
        
        unidades_response = supabase.table('unidades_catastrales').select('*').eq('propiedad_id', propiedad['id']).execute()
        unidades = unidades_response.data if unidades_response.data else []
        
        total_amortizacion_inmueble = 0
        total_imputacion_renta = 0
        
        for unidad in unidades:
            # Amortización inmueble: 3% sobre valor construcción, prorrateado
            valor_construccion = unidad.get('valor_catastral_construccion', 0) or 0
            amort = calculate_amortization_inmueble(
                valor_construccion,
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados']
            )
            total_amortizacion_inmueble += amort
            
            # Imputación de renta por días no alquilados
            imputacion = calculate_imputacion_renta(
                unidad.get('valor_catastral', 0) or 0,
                unidad.get('valor_catastral_revisado', False),
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados'],
                propiedad.get('num_titulares', 1)
            )
            total_imputacion_renta += imputacion
        
        muebles_response = supabase.table('amortizacion_muebles').select('*').eq('propiedad_id', propiedad['id']).execute()
        total_amortizacion_muebles = 0
        if muebles_response.data:
            for mueble in muebles_response.data:
                amort_mueble = calculate_amortization_muebles(
                    mueble['importe'],
                    ejercicio['dias_propiedad'],
                    ejercicio['dias_alquilados'],
                    mueble.get('porcentaje_anual', 0.10)
                )
                total_amortizacion_muebles += amort_mueble
        
        # Base imponible = ingresos + imputación - gastos - amortizaciones
        base_imponible = (total_ingresos + total_imputacion_renta - total_amortizacion_inmueble - 
                         total_amortizacion_muebles - total_gastos_directos - total_gastos_fijos)
        
        cuota = calculate_cuota(base_imponible, ejercicio.get('tipo_impositivo', 0.19))
        
        st.markdown("### 💰 Resumen Fiscal")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.markdown(f"<h4>Ingresos Totales</h4>", unsafe_allow_html=True)
            st.markdown(f"<h2 style='color: #28a745;'>{format_currency(total_ingresos)}</h2>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            total_gastos = total_gastos_directos + total_gastos_fijos + total_amortizacion_inmueble + total_amortizacion_muebles
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.markdown(f"<h4>Gastos Totales</h4>", unsafe_allow_html=True)
            st.markdown(f"<h2 style='color: #dc3545;'>{format_currency(total_gastos)}</h2>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col3:
            st.markdown('<div class="metric-card">', unsafe_allow_html=True)
            st.markdown(f"<h4>Base Imponible</h4>", unsafe_allow_html=True)
            color = '#28a745' if base_imponible >= 0 else '#dc3545'
            st.markdown(f"<h2 style='color: {color};'>{format_currency(base_imponible)}</h2>", unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        
        st.markdown("### 📋 Desglose Detallado")
        
        data = {
            'Concepto': [
                'Ingresos por Alquiler',
                '(+) Imputación Renta (días no alquilados)',
                '(-) Amortización Inmueble (3%)',
                '(-) Amortización Muebles (10%)',
                '(-) Gastos Directos',
                '(-) Gastos Fijos Deducibles',
                'BASE IMPONIBLE',
                f'CUOTA (19%)'
            ],
            'Importe': [
                total_ingresos,
                total_imputacion_renta,
                -total_amortizacion_inmueble,
                -total_amortizacion_muebles,
                -total_gastos_directos,
                -total_gastos_fijos,
                base_imponible,
                cuota
            ]
        }
        
        df_resumen = pd.DataFrame(data)
        
        def color_row(row):
            if 'BASE IMPONIBLE' in row['Concepto'] or 'CUOTA' in row['Concepto']:
                return ['background-color: #e3f2fd; font-weight: bold'] * len(row)
            elif row['Importe'] < 0:
                return ['color: #dc3545'] * len(row)
            elif row['Importe'] > 0:
                return ['color: #28a745'] * len(row)
            return [''] * len(row)
        
        st.dataframe(
            df_resumen.style.apply(color_row, axis=1).format({'Importe': lambda x: format_currency(x)}),
            use_container_width=True,
            hide_index=True
        )
        
        st.markdown("---")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 Distribución de Gastos")
            
            if total_gastos > 0:
                gastos_breakdown = {
                    'Gastos Directos': total_gastos_directos,
                    'Gastos Fijos': total_gastos_fijos,
                    'Amortización Inmueble': total_amortizacion_inmueble,
                    'Amortización Muebles': total_amortizacion_muebles
                }
                
                gastos_breakdown = {k: v for k, v in gastos_breakdown.items() if v > 0}
                
                if gastos_breakdown:
                    fig_gastos = go.Figure(data=[go.Pie(
                        labels=list(gastos_breakdown.keys()),
                        values=list(gastos_breakdown.values()),
                        hole=0.3,
                        marker=dict(colors=['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4'])
                    )])
                    
                    fig_gastos.update_layout(
                        title="Desglose de Gastos",
                        showlegend=True,
                        height=400
                    )
                    
                    st.plotly_chart(fig_gastos, use_container_width=True)
            else:
                st.info("No hay gastos registrados")
        
        with col2:
            st.markdown("### 💹 Evolución Mensual de Ingresos")
            
            if ingresos_response.data:
                df_ingresos = pd.DataFrame(ingresos_response.data)
                df_ingresos['mes'] = pd.to_datetime(df_ingresos['check_in']).dt.to_period('M')
                ingresos_mensuales = df_ingresos.groupby('mes')['importe'].sum().reset_index()
                ingresos_mensuales['mes_str'] = ingresos_mensuales['mes'].astype(str)
                
                fig_ingresos = go.Figure()
                
                fig_ingresos.add_trace(go.Bar(
                    x=ingresos_mensuales['mes_str'],
                    y=ingresos_mensuales['importe'],
                    marker_color='#28a745',
                    name='Ingresos'
                ))
                
                fig_ingresos.update_layout(
                    title="Ingresos Mensuales",
                    xaxis_title="Mes",
                    yaxis_title="Importe (€)",
                    showlegend=False,
                    height=400
                )
                
                st.plotly_chart(fig_ingresos, use_container_width=True)
            else:
                st.info("No hay ingresos registrados")
        
        st.markdown("---")
        
        if unidades and len(unidades) > 1:
            st.markdown("### 🏠 Desglose por Unidad Catastral")
            
            for unidad in unidades:
                with st.expander(f"{unidad['tipo'].upper()} - {unidad['ref_catastral']}"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown(f"**Valor catastral:** {format_currency(unidad['valor_catastral'])}")
                        st.markdown(f"**Valor construcción:** {format_currency(unidad.get('valor_catastral_construccion', 0))}")
                    
                    with col2:
                        st.markdown(f"**Valor amortizable:** {format_currency(unidad.get('valor_amortizable', 0) or 0)}")
                        amort_unidad = calculate_amortization_inmueble(
                            unidad.get('valor_amortizable', 0) or 0,
                            ejercicio['dias_propiedad'],
                            ejercicio['dias_alquilados']
                        )
                        st.markdown(f"**Amortización ejercicio:** {format_currency(amort_unidad)}")
        
        st.markdown("---")
        
        st.markdown("### 📄 Exportar Informe")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            try:
                from utils.export import export_ejercicio_to_excel
                
                totales_export = {
                    'total_ingresos': total_ingresos,
                    'total_imputacion': total_imputacion_renta,
                    'total_gastos_directos': total_gastos_directos,
                    'total_gastos_fijos': total_gastos_fijos,
                    'total_amortizacion': total_amortizacion_inmueble + total_amortizacion_muebles,
                    'base_imponible': base_imponible,
                    'cuota': cuota
                }
                
                excel_buffer = export_ejercicio_to_excel(
                    ejercicio,
                    ingresos_response.data if ingresos_response.data else [],
                    gastos_directos_response.data if gastos_directos_response.data else [],
                    gastos_fijos_response.data if gastos_fijos_response.data else [],
                    totales=totales_export
                )
                
                filename = f"ejercicio_{ejercicio['ejercicio']}_{propiedad['direccion'][:20]}.xlsx"
                
                st.download_button(
                    label="📥 Descargar Excel",
                    data=excel_buffer,
                    file_name=filename,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error al generar Excel: {str(e)}")
        
        with col2:
            try:
                from utils.export import export_ejercicio_to_pdf
                
                totales_export = {
                    'total_ingresos': total_ingresos,
                    'total_imputacion': total_imputacion_renta,
                    'total_gastos_directos': total_gastos_directos,
                    'total_gastos_fijos': total_gastos_fijos,
                    'total_amortizacion': total_amortizacion_inmueble + total_amortizacion_muebles,
                    'base_imponible': base_imponible,
                    'cuota': cuota
                }
                
                pdf_buffer = export_ejercicio_to_pdf(ejercicio, propiedad, cliente, totales=totales_export)
                
                filename_pdf = f"informe_{ejercicio['ejercicio']}_{propiedad['direccion'][:20]}.pdf"
                
                st.download_button(
                    label="📄 Descargar PDF",
                    data=pdf_buffer,
                    file_name=filename_pdf,
                    mime="application/pdf",
                    use_container_width=True
                )
            except Exception as e:
                st.error(f"Error al generar PDF: {str(e)}")
        
        with col3:
            if st.button("🔄 Recalcular Todo", use_container_width=True):
                from pages.ejercicios_fiscales import recalcular_ejercicio
                if recalcular_ejercicio(supabase, ejercicio_id):
                    st.success("✅ Recalculado correctamente")
                    st.rerun()
    
    except Exception as e:
        st.error(f"Error al cargar dashboard: {str(e)}")
        import traceback
        st.code(traceback.format_exc())
