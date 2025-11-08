import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_currency, format_percentage, format_number
from utils.calculations import calculate_porcentaje_ocupacion

def show():
    st.markdown('<div class="main-header">📅 Ejercicios Fiscales</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Gestión de ejercicios fiscales por propiedad y año</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    tab1, tab2 = st.tabs(["📋 Listado de Ejercicios", "➕ Nuevo Ejercicio"])
    
    with tab1:
        show_ejercicios_list(supabase)
    
    with tab2:
        show_nuevo_ejercicio(supabase)

def show_ejercicios_list(supabase):
    st.markdown("### Ejercicios Fiscales Registrados")
    
    # Aplicar filtro de cliente global
    cliente_id_filtro = st.session_state.get('selected_cliente_id')
    
    try:
        query = supabase.table('ejercicios_fiscales').select(
            '*, propiedades(direccion, cliente_id, clientes(nombre))'
        )
        
        # Filtrar por cliente si está seleccionado
        if cliente_id_filtro:
            props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
            if props_cliente.data:
                prop_ids = [p['id'] for p in props_cliente.data]
                query = query.in_('propiedad_id', prop_ids)
            else:
                st.info("Este cliente no tiene ejercicios fiscales registrados.")
                return
        
        response = query.order('ejercicio', desc=True).execute()
        
        if not response.data:
            if cliente_id_filtro:
                st.info("Este cliente no tiene ejercicios fiscales registrados.")
            else:
                st.info("No hay ejercicios fiscales registrados. Añade tu primer ejercicio en la pestaña 'Nuevo Ejercicio'.")
            return
        
        ejercicios_response = supabase.table('ejercicios_fiscales').select('ejercicio').execute()
        ejercicios_unicos = sorted(list(set([e['ejercicio'] for e in ejercicios_response.data])), reverse=True) if ejercicios_response.data else []
        
        col1, col2 = st.columns(2)
        
        with col1:
            ejercicio_filter = st.selectbox(
                "Filtrar por ejercicio",
                ["Todos"] + [str(e) for e in ejercicios_unicos]
            )
        
        with col2:
            propiedades_response = supabase.table('propiedades').select('id, direccion').execute()
            propiedades_dict = {p['id']: p['direccion'] for p in propiedades_response.data} if propiedades_response.data else {}
            propiedad_filter = st.selectbox(
                "Filtrar por propiedad",
                ["Todas"] + list(propiedades_dict.values())
            )
        
        df = pd.DataFrame(response.data)
        
        if ejercicio_filter != "Todos":
            df = df[df['ejercicio'] == int(ejercicio_filter)]
        
        if propiedad_filter != "Todas":
            propiedad_id = [k for k, v in propiedades_dict.items() if v == propiedad_filter][0]
            df = df[df['propiedad_id'] == propiedad_id]
        
        for _, ejercicio in df.iterrows():
            propiedad = ejercicio.get('propiedades', {})
            direccion = propiedad.get('direccion', 'N/A')
            cliente_nombre = propiedad.get('clientes', {}).get('nombre', 'N/A') if propiedad.get('clientes') else 'N/A'
            
            porcentaje_ocupacion = calculate_porcentaje_ocupacion(
                ejercicio['dias_propiedad'],
                ejercicio['dias_alquilados']
            )
            
            with st.expander(f"📅 {ejercicio['ejercicio']} - {direccion} - {cliente_nombre}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown(f"**Ejercicio:** {ejercicio['ejercicio']}")
                    st.markdown(f"**Días propiedad:** {ejercicio['dias_propiedad']}")
                    st.markdown(f"**Días alquilados:** {ejercicio['dias_alquilados']}")
                
                with col2:
                    st.markdown(f"**% Ocupación:** {format_percentage(porcentaje_ocupacion)}")
                    st.markdown(f"**Ingresos:** {format_currency(ejercicio.get('ingresos', 0))}")
                    st.markdown(f"**Gastos Directos:** {format_currency(ejercicio.get('gastos_directos', 0))}")
                
                with col3:
                    st.markdown(f"**Gastos Fijos:** {format_currency(ejercicio.get('gastos_fijos', 0))}")
                    st.markdown(f"**Amortización Total:** {format_currency(ejercicio.get('amortizacion_total', 0))}")
                    st.markdown(f"**Base Imponible:** {format_currency(ejercicio.get('base_imponible', 0))}")
                
                st.markdown("---")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("🔄 Recalcular", key=f"recalc_{ejercicio['id']}"):
                        recalcular_ejercicio(supabase, ejercicio['id'])
                        st.success("Ejercicio recalculado")
                        st.rerun()
                
                with col2:
                    if st.button("📊 Ver Dashboard", key=f"dash_{ejercicio['id']}"):
                        st.session_state['view_dashboard_ejercicio'] = ejercicio['id']
                        st.info("Ir a la sección Dashboard para ver detalles")
                
                with col3:
                    if st.button("🗑️ Eliminar", key=f"delete_{ejercicio['id']}"):
                        try:
                            supabase.table('ejercicios_fiscales').delete().eq('id', ejercicio['id']).execute()
                            st.success("Ejercicio eliminado")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
    
    except Exception as e:
        st.error(f"Error al cargar ejercicios: {str(e)}")

def show_nuevo_ejercicio(supabase):
    st.markdown("### Registrar Nuevo Ejercicio Fiscal")
    
    try:
        propiedades_response = supabase.table('propiedades').select('id, direccion, clientes(nombre)').execute()
        
        if not propiedades_response.data:
            st.warning("⚠️ No hay propiedades registradas. Por favor, crea una propiedad primero.")
            return
        
        propiedades_options = {
            f"{p['direccion']} - {p['clientes']['nombre'] if p.get('clientes') else 'N/A'}": p['id'] 
            for p in propiedades_response.data
        }
        
        with st.form("form_nuevo_ejercicio", clear_on_submit=True):
            selected_propiedad = st.selectbox("Propiedad *", list(propiedades_options.keys()))
            propiedad_id = propiedades_options[selected_propiedad]
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                ejercicio = st.number_input("Ejercicio (año) *", min_value=2000, max_value=2100, value=datetime.now().year)
            
            with col2:
                dias_propiedad = st.number_input("Días de propiedad *", min_value=1, max_value=365, value=365)
            
            with col3:
                dias_alquilados = st.number_input("Días alquilados *", min_value=0, max_value=365, value=0)
            
            st.info(f"ℹ️ % Ocupación estimado: {format_percentage(calculate_porcentaje_ocupacion(dias_propiedad, dias_alquilados))}")
            
            tipo_impositivo = st.number_input("Tipo impositivo (%)", min_value=0.0, max_value=100.0, value=19.0, step=0.1) / 100
            
            submitted = st.form_submit_button("💾 Crear Ejercicio Fiscal", use_container_width=True)
            
            if submitted:
                if dias_alquilados > dias_propiedad:
                    st.error("⚠️ Los días alquilados no pueden superar los días de propiedad")
                    return
                
                try:
                    existing = supabase.table('ejercicios_fiscales').select('id').eq('propiedad_id', propiedad_id).eq('ejercicio', ejercicio).execute()
                    
                    if existing.data:
                        st.error(f"⚠️ Ya existe un ejercicio fiscal para el año {ejercicio} en esta propiedad")
                        return
                    
                    nuevo_ejercicio = {
                        'propiedad_id': propiedad_id,
                        'ejercicio': ejercicio,
                        'dias_propiedad': dias_propiedad,
                        'dias_alquilados': dias_alquilados,
                        'ingresos': 0,
                        'gastos_directos': 0,
                        'gastos_fijos': 0,
                        'amortizacion_total': 0,
                        'imputacion_renta': 0,
                        'base_imponible': 0,
                        'cuota': 0,
                        'tipo_impositivo': tipo_impositivo
                    }
                    
                    response = supabase.table('ejercicios_fiscales').insert(nuevo_ejercicio).execute()
                    
                    if response.data:
                        st.success(f"✅ Ejercicio fiscal {ejercicio} creado correctamente")
                        st.info("ℹ️ Ahora puedes añadir ingresos y gastos para este ejercicio")
                        st.balloons()
                
                except Exception as e:
                    st.error(f"Error al crear ejercicio: {str(e)}")
    
    except Exception as e:
        st.error(f"Error: {str(e)}")

def recalcular_ejercicio(supabase, ejercicio_id):
    """Recalculate all totals for a fiscal exercise"""
    try:
        ingresos_response = supabase.table('ingresos').select('importe').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_ingresos = sum([i['importe'] for i in ingresos_response.data]) if ingresos_response.data else 0
        
        gastos_directos_response = supabase.table('gastos_directos').select('importe').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_gastos_directos = sum([g['importe'] for g in gastos_directos_response.data]) if gastos_directos_response.data else 0
        
        gastos_fijos_response = supabase.table('gastos_fijos').select('importe_deducible').eq('ejercicio_fiscal_id', ejercicio_id).execute()
        total_gastos_fijos = sum([g.get('importe_deducible', 0) or 0 for g in gastos_fijos_response.data]) if gastos_fijos_response.data else 0
        
        ejercicio = supabase.table('ejercicios_fiscales').select('*, propiedades(id)').eq('id', ejercicio_id).execute().data[0]
        
        unidades_response = supabase.table('unidades_catastrales').select('valor_amortizable').eq('propiedad_id', ejercicio['propiedad_id']).execute()
        total_valor_amortizable = sum([u.get('valor_amortizable', 0) or 0 for u in unidades_response.data]) if unidades_response.data else 0
        
        from utils.calculations import calculate_amortization_inmueble
        amortizacion_inmueble = calculate_amortization_inmueble(
            total_valor_amortizable,
            ejercicio['dias_propiedad'],
            ejercicio['dias_alquilados']
        )
        
        base_imponible = total_ingresos - amortizacion_inmueble - total_gastos_directos - total_gastos_fijos
        cuota = base_imponible * ejercicio.get('tipo_impositivo', 0.19)
        
        supabase.table('ejercicios_fiscales').update({
            'ingresos': total_ingresos,
            'gastos_directos': total_gastos_directos,
            'gastos_fijos': total_gastos_fijos,
            'amortizacion_total': amortizacion_inmueble,
            'base_imponible': base_imponible,
            'cuota': cuota,
            'calculated_at': datetime.now().isoformat()
        }).eq('id', ejercicio_id).execute()
        
        return True
    
    except Exception as e:
        st.error(f"Error al recalcular: {str(e)}")
        return False
