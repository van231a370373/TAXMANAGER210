import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_currency, format_percentage, format_number
from utils.calculations import calculate_kpis

def show():
    st.markdown('<div class="main-header">📈 KPIs y Rentabilidad</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Análisis avanzado de rendimiento y rentabilidad</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    # Aplicar filtro de cliente global
    cliente_id_filtro = st.session_state.get('selected_cliente_id')
    
    try:
        query = supabase.table('ejercicios_fiscales').select(
            'id, ejercicio, propiedad_id, dias_propiedad, dias_alquilados, ' +
            'propiedades(direccion, precio_compra, cliente_id, clientes(nombre))'
        )
        
        # Filtrar por cliente si está seleccionado
        if cliente_id_filtro:
            props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
            if props_cliente.data:
                prop_ids = [p['id'] for p in props_cliente.data]
                query = query.in_('propiedad_id', prop_ids)
            else:
                st.info("Este cliente no tiene ejercicios fiscales para analizar KPIs.")
                return
        
        ejercicios_response = query.order('ejercicio', desc=True).execute()
        
        if not ejercicios_response.data:
            if cliente_id_filtro:
                st.info("Este cliente no tiene ejercicios fiscales para analizar KPIs.")
            else:
                st.warning("⚠️ No hay ejercicios fiscales registrados.")
            return
        
        tab1, tab2, tab3 = st.tabs(["📊 KPIs por Ejercicio", "📈 Comparativa Anual", "🏆 Ranking de Propiedades"])
        
        with tab1:
            show_kpis_individual(supabase, ejercicios_response.data)
        
        with tab2:
            show_comparativa_anual(supabase, ejercicios_response.data)
        
        with tab3:
            show_ranking_propiedades(supabase, ejercicios_response.data)
    
    except Exception as e:
        st.error(f"Error: {str(e)}")

def show_kpis_individual(supabase, ejercicios_data):
    st.markdown("### KPIs por Ejercicio Fiscal Individual")
    
    ejercicios_options = {
        f"{e['ejercicio']} - {e['propiedades']['direccion']}": e 
        for e in ejercicios_data
    }
    
    selected = st.selectbox("Seleccionar Ejercicio Fiscal", list(ejercicios_options.keys()))
    ejercicio = ejercicios_options[selected]
    
    try:
        # Calcular totales desde las tablas relacionadas
        ingresos_response = supabase.table('ingresos').select('*').eq('ejercicio_fiscal_id', ejercicio['id']).execute()
        ingresos_totales = sum([i['importe'] for i in ingresos_response.data]) if ingresos_response.data else 0
        
        gastos_directos_response = supabase.table('gastos_directos').select('*').eq('ejercicio_fiscal_id', ejercicio['id']).execute()
        gastos_directos = sum([g['importe'] for g in gastos_directos_response.data]) if gastos_directos_response.data else 0
        
        gastos_fijos_response = supabase.table('gastos_fijos').select('*').eq('ejercicio_fiscal_id', ejercicio['id']).execute()
        gastos_fijos = sum([g.get('importe_deducible', 0) or 0 for g in gastos_fijos_response.data]) if gastos_fijos_response.data else 0
        
        # Calcular amortizaciones
        from utils.calculations import calculate_amortization_inmueble, calculate_amortization_muebles, calculate_imputacion_renta
        
        unidades_response = supabase.table('unidades_catastrales').select('*').eq('propiedad_id', ejercicio['propiedad_id']).execute()
        amortizacion_inmueble = 0
        imputacion_renta = 0
        
        propiedad_response = supabase.table('propiedades').select('*').eq('id', ejercicio['propiedad_id']).execute()
        num_titulares = 1
        if propiedad_response.data:
            num_titulares = propiedad_response.data[0].get('num_titulares', 1)
        
        for unidad in unidades_response.data if unidades_response.data else []:
            valor_construccion = unidad.get('valor_catastral_construccion', 0) or 0
            amort = calculate_amortization_inmueble(
                valor_construccion,
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados']
            )
            amortizacion_inmueble += amort
            
            imput = calculate_imputacion_renta(
                unidad.get('valor_catastral', 0) or 0,
                unidad.get('valor_catastral_revisado', False),
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados'],
                num_titulares
            )
            imputacion_renta += imput
        
        muebles_response = supabase.table('amortizacion_muebles').select('*').eq('propiedad_id', ejercicio['propiedad_id']).execute()
        amortizacion_muebles = 0
        for mueble in muebles_response.data if muebles_response.data else []:
            amort = calculate_amortization_muebles(
                mueble['importe'],
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados'],
                mueble.get('porcentaje_anual', 0.10)
            )
            amortizacion_muebles += amort
        
        amortizacion_total = amortizacion_inmueble + amortizacion_muebles
        
        # Base imponible y cuota
        base_imponible = ingresos_totales + imputacion_renta - amortizacion_inmueble - amortizacion_muebles - gastos_directos - gastos_fijos
        cuota_impuestos = base_imponible * 0.19
        
        gastos_totales = gastos_directos + gastos_fijos + amortizacion_total
        
        noches_vendidas = sum([i['noches'] for i in ingresos_response.data]) if ingresos_response.data else 0
        noches_totales = ejercicio.get('dias_propiedad', 365)
        
        propiedad_response = supabase.table('propiedades').select('*').eq('id', ejercicio['propiedad_id']).execute()
        inversion_total = 0
        if propiedad_response.data:
            prop = propiedad_response.data[0]
            inversion_total = prop.get('precio_compra', 0) or 0
            inversion_total += prop.get('coste_notario', 0) or 0
            inversion_total += prop.get('coste_registro', 0) or 0
            inversion_total += prop.get('coste_ajd_itp', 0) or 0
            inversion_total += prop.get('coste_gestoria', 0) or 0
            inversion_total += prop.get('coste_intermediarios', 0) or 0
            inversion_total += prop.get('coste_tasacion', 0) or 0
        
        kpis = calculate_kpis(
            ingresos_totales,
            gastos_totales,
            noches_vendidas if noches_vendidas > 0 else 1,
            noches_totales,
            inversion_total if inversion_total > 0 else 1,
            cuota_impuestos
        )
        
        st.markdown("---")
        st.markdown("#### 🎯 KPIs Clave")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "ADR (Precio Medio/Noche)",
                format_currency(kpis['adr']),
                help="Average Daily Rate: Ingreso medio por noche alquilada"
            )
        
        with col2:
            st.metric(
                "RevPAR",
                format_currency(kpis['revpar']),
                help="Revenue Per Available Room: Ingresos por día disponible"
            )
        
        with col3:
            st.metric(
                "Tasa Ocupación",
                format_percentage(kpis['ocupacion']),
                help="Porcentaje de días alquilados sobre días totales"
            )
        
        with col4:
            st.metric(
                "Gasto/Noche",
                format_currency(kpis['gasto_por_noche']),
                help="Gasto medio por noche alquilada"
            )
        
        st.markdown("---")
        st.markdown("#### 💰 Rentabilidad")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            color = "normal" if kpis['roi_bruto'] >= 0 else "inverse"
            st.metric(
                "ROI Bruto",
                format_percentage(kpis['roi_bruto']),
                help="(Ingresos / Inversión) × 100",
                delta_color=color
            )
        
        with col2:
            color = "normal" if kpis['roi_neto'] >= 0 else "inverse"
            st.metric(
                "ROI Neto",
                format_percentage(kpis['roi_neto']),
                help="(Beneficio Neto / Inversión) × 100",
                delta_color=color
            )
        
        with col3:
            color = "normal" if kpis['margen_neto'] >= 0 else "inverse"
            st.metric(
                "Margen Neto",
                format_percentage(kpis['margen_neto']),
                help="(Beneficio Neto / Ingresos) × 100",
                delta_color=color
            )
        
        with col4:
            st.metric(
                "Presión Fiscal",
                format_percentage(kpis['presion_fiscal']),
                help="(Impuestos / Ingresos) × 100",
                delta_color="inverse"
            )
        
        st.markdown("---")
        st.markdown("#### 📊 Resumen Financiero")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown(f"**Ingresos Totales:** {format_currency(ingresos_totales)}")
            st.markdown(f"**Gastos Totales:** {format_currency(gastos_totales)}")
            st.markdown(f"**Beneficio Neto:** {format_currency(kpis['beneficio_neto'])}")
        
        with col2:
            st.markdown(f"**Inversión Total:** {format_currency(inversion_total)}")
            st.markdown(f"**Impuestos Pagados:** {format_currency(cuota_impuestos)}")
            st.markdown(f"**Noches Vendidas:** {noches_vendidas} / {noches_totales}")
        
        st.markdown("---")
        
        if ingresos_response.data:
            st.markdown("### 📈 Análisis Temporal")
            
            df_ingresos = pd.DataFrame(ingresos_response.data)
            df_ingresos['check_in'] = pd.to_datetime(df_ingresos['check_in'])
            df_ingresos['mes'] = df_ingresos['check_in'].dt.to_period('M')
            
            ingresos_mensuales = df_ingresos.groupby('mes').agg({
                'importe': 'sum',
                'noches': 'sum'
            }).reset_index()
            ingresos_mensuales['mes_str'] = ingresos_mensuales['mes'].astype(str)
            ingresos_mensuales['adr'] = ingresos_mensuales['importe'] / ingresos_mensuales['noches']
            
            col1, col2 = st.columns(2)
            
            with col1:
                fig_ingresos = go.Figure()
                fig_ingresos.add_trace(go.Bar(
                    x=ingresos_mensuales['mes_str'],
                    y=ingresos_mensuales['importe'],
                    name='Ingresos',
                    marker_color='#28a745'
                ))
                fig_ingresos.update_layout(
                    title="Ingresos Mensuales",
                    xaxis_title="Mes",
                    yaxis_title="Ingresos (€)",
                    height=400
                )
                st.plotly_chart(fig_ingresos, use_container_width=True)
            
            with col2:
                fig_adr = go.Figure()
                fig_adr.add_trace(go.Scatter(
                    x=ingresos_mensuales['mes_str'],
                    y=ingresos_mensuales['adr'],
                    mode='lines+markers',
                    name='ADR',
                    line=dict(color='#1f77b4', width=3),
                    marker=dict(size=8)
                ))
                fig_adr.update_layout(
                    title="ADR Mensual",
                    xaxis_title="Mes",
                    yaxis_title="ADR (€/noche)",
                    height=400
                )
                st.plotly_chart(fig_adr, use_container_width=True)
        
        gastos_directos_response = supabase.table('gastos_directos').select('*').eq('ejercicio_fiscal_id', ejercicio['id']).execute()
        
        if gastos_directos_response.data:
            st.markdown("### 💸 Desglose de Gastos por Clasificación")
            
            df_gastos = pd.DataFrame(gastos_directos_response.data)
            gastos_por_clasificacion = df_gastos.groupby('clasificacion')['importe'].sum().reset_index()
            
            fig_gastos_clase = go.Figure(data=[go.Pie(
                labels=gastos_por_clasificacion['clasificacion'],
                values=gastos_por_clasificacion['importe'],
                hole=0.4
            )])
            fig_gastos_clase.update_layout(
                title="Distribución de Gastos Directos",
                height=400
            )
            st.plotly_chart(fig_gastos_clase, use_container_width=True)
    
    except Exception as e:
        st.error(f"Error al calcular KPIs: {str(e)}")

def show_comparativa_anual(supabase, ejercicios_data):
    st.markdown("### 📈 Comparativa Anual")
    
    propiedades_response = supabase.table('propiedades').select('id, direccion').execute()
    propiedades_dict = {p['id']: p['direccion'] for p in propiedades_response.data} if propiedades_response.data else {}
    
    selected_prop = st.selectbox("Seleccionar Propiedad", ["Todas"] + list(propiedades_dict.values()))
    
    df_ejercicios = pd.DataFrame(ejercicios_data)
    
    if selected_prop != "Todas":
        prop_id = [k for k, v in propiedades_dict.items() if v == selected_prop][0]
        df_ejercicios = df_ejercicios[df_ejercicios['propiedad_id'] == prop_id]
    
    if len(df_ejercicios) == 0:
        st.info("No hay datos para mostrar")
        return
    
    df_ejercicios = df_ejercicios.sort_values('ejercicio')
    
    col1, col2 = st.columns(2)
    
    with col1:
        fig_ingresos_anual = go.Figure()
        fig_ingresos_anual.add_trace(go.Bar(
            x=df_ejercicios['ejercicio'],
            y=df_ejercicios['ingresos'],
            name='Ingresos',
            marker_color='#28a745'
        ))
        fig_ingresos_anual.update_layout(
            title="Evolución de Ingresos",
            xaxis_title="Año",
            yaxis_title="Ingresos (€)",
            height=400
        )
        st.plotly_chart(fig_ingresos_anual, use_container_width=True)
    
    with col2:
        df_ejercicios['gastos_totales'] = (
            df_ejercicios['gastos_directos'].fillna(0) + 
            df_ejercicios['gastos_fijos'].fillna(0) + 
            df_ejercicios['amortizacion_total'].fillna(0)
        )
        
        fig_gastos_anual = go.Figure()
        fig_gastos_anual.add_trace(go.Bar(
            x=df_ejercicios['ejercicio'],
            y=df_ejercicios['gastos_totales'],
            name='Gastos',
            marker_color='#dc3545'
        ))
        fig_gastos_anual.update_layout(
            title="Evolución de Gastos",
            xaxis_title="Año",
            yaxis_title="Gastos (€)",
            height=400
        )
        st.plotly_chart(fig_gastos_anual, use_container_width=True)
    
    df_ejercicios['beneficio'] = df_ejercicios['ingresos'].fillna(0) - df_ejercicios['gastos_totales']
    
    fig_beneficio = go.Figure()
    fig_beneficio.add_trace(go.Scatter(
        x=df_ejercicios['ejercicio'],
        y=df_ejercicios['beneficio'],
        mode='lines+markers',
        name='Beneficio Neto',
        line=dict(color='#1f77b4', width=3),
        marker=dict(size=10),
        fill='tozeroy'
    ))
    fig_beneficio.update_layout(
        title="Evolución del Beneficio Neto",
        xaxis_title="Año",
        yaxis_title="Beneficio (€)",
        height=400
    )
    st.plotly_chart(fig_beneficio, use_container_width=True)
    
    st.markdown("### 📊 Tabla Comparativa")
    
    df_comparativa = df_ejercicios[['ejercicio', 'ingresos', 'gastos_totales', 'beneficio', 'cuota']].copy()
    df_comparativa.columns = ['Año', 'Ingresos', 'Gastos', 'Beneficio', 'Impuestos']
    
    st.dataframe(
        df_comparativa.style.format({
            'Ingresos': lambda x: format_currency(x),
            'Gastos': lambda x: format_currency(x),
            'Beneficio': lambda x: format_currency(x),
            'Impuestos': lambda x: format_currency(x)
        }),
        use_container_width=True,
        hide_index=True
    )

def show_ranking_propiedades(supabase, ejercicios_data):
    st.markdown("### 🏆 Ranking de Propiedades por Rendimiento")
    
    ejercicios_unicos = sorted(list(set([e['ejercicio'] for e in ejercicios_data])), reverse=True)
    
    if not ejercicios_unicos:
        st.info("No hay datos disponibles")
        return
    
    ejercicio_selected = st.selectbox("Seleccionar Año", ejercicios_unicos)
    
    df_ejercicios = pd.DataFrame([e for e in ejercicios_data if e['ejercicio'] == ejercicio_selected])
    
    if len(df_ejercicios) == 0:
        st.info("No hay datos para este año")
        return
    
    ranking_data = []
    
    for _, ejercicio in df_ejercicios.iterrows():
        try:
            propiedad = ejercicio['propiedades']
            direccion = propiedad.get('direccion', 'N/A')
            
            ingresos = ejercicio.get('ingresos', 0) or 0
            gastos_totales = (
                (ejercicio.get('gastos_directos', 0) or 0) +
                (ejercicio.get('gastos_fijos', 0) or 0) +
                (ejercicio.get('amortizacion_total', 0) or 0)
            )
            beneficio = ingresos - gastos_totales
            cuota = ejercicio.get('cuota', 0) or 0
            
            ocupacion = (ejercicio.get('dias_alquilados', 0) / ejercicio.get('dias_propiedad', 365) * 100) if ejercicio.get('dias_propiedad', 0) > 0 else 0
            
            ranking_data.append({
                'Propiedad': direccion,
                'Ingresos': ingresos,
                'Gastos': gastos_totales,
                'Beneficio': beneficio,
                'Impuestos': cuota,
                'Ocupación (%)': ocupacion,
                'Margen (%)': (beneficio / ingresos * 100) if ingresos > 0 else 0
            })
        except Exception as e:
            continue
    
    if not ranking_data:
        st.info("No hay suficientes datos para generar el ranking")
        return
    
    df_ranking = pd.DataFrame(ranking_data)
    df_ranking = df_ranking.sort_values('Beneficio', ascending=False)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("#### Ranking por Beneficio Neto")
        
        st.dataframe(
            df_ranking.style.format({
                'Ingresos': lambda x: format_currency(x),
                'Gastos': lambda x: format_currency(x),
                'Beneficio': lambda x: format_currency(x),
                'Impuestos': lambda x: format_currency(x),
                'Ocupación (%)': lambda x: f"{x:.2f}%",
                'Margen (%)': lambda x: f"{x:.2f}%"
            }).background_gradient(subset=['Beneficio'], cmap='RdYlGn'),
            use_container_width=True,
            hide_index=True
        )
    
    with col2:
        st.markdown("#### Top 3 Propiedades")
        
        for idx, row in df_ranking.head(3).iterrows():
            medal = ["🥇", "🥈", "🥉"][list(df_ranking.head(3).index).index(idx)]
            st.markdown(f"**{medal} {row['Propiedad'][:30]}**")
            st.markdown(f"Beneficio: {format_currency(row['Beneficio'])}")
            st.markdown(f"Margen: {format_percentage(row['Margen (%)'])}")
            st.markdown("---")
    
    fig_ranking = go.Figure()
    fig_ranking.add_trace(go.Bar(
        x=df_ranking['Propiedad'],
        y=df_ranking['Beneficio'],
        marker_color=['#FFD700' if i == 0 else '#C0C0C0' if i == 1 else '#CD7F32' if i == 2 else '#1f77b4' 
                      for i in range(len(df_ranking))],
        text=df_ranking['Beneficio'].apply(lambda x: format_currency(x)),
        textposition='auto'
    ))
    fig_ranking.update_layout(
        title=f"Ranking de Beneficio Neto - {ejercicio_selected}",
        xaxis_title="Propiedad",
        yaxis_title="Beneficio (€)",
        height=500,
        xaxis={'tickangle': -45}
    )
    st.plotly_chart(fig_ranking, use_container_width=True)
