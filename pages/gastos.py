import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_currency
from utils.calculations import calculate_gasto_fijo_deducible, calculate_prorrateo

def show():
    st.markdown('<div class="main-header">💸 Gestión de Gastos</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Registro de gastos directos y fijos</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    tab1, tab2, tab3 = st.tabs(["💸 Gastos Directos", "🔧 Gastos Fijos", "🛋️ Amortización Muebles"])
    
    with tab1:
        show_gastos_directos(supabase)
    
    with tab2:
        show_gastos_fijos(supabase)
    
    with tab3:
        show_amortizacion_muebles(supabase)

def show_gastos_directos(supabase):
    st.markdown("### Gastos Directos")
    st.caption("Gastos relacionados directamente con la actividad de alquiler (comisiones, limpieza, reparaciones, etc.)")
    
    tab_list, tab_new = st.tabs(["📋 Listado", "➕ Nuevo Gasto Directo"])
    
    with tab_list:
        # Aplicar filtro de cliente global
        cliente_id_filtro = st.session_state.get('selected_cliente_id')
        
        try:
            query = supabase.table('gastos_directos').select(
                '*, propiedades(direccion, cliente_id), ejercicios_fiscales(ejercicio)'
            )
            
            # Filtrar por cliente si está seleccionado
            if cliente_id_filtro:
                props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
                if props_cliente.data:
                    prop_ids = [p['id'] for p in props_cliente.data]
                    ejercicios_cliente = supabase.table('ejercicios_fiscales').select('id').in_('propiedad_id', prop_ids).execute()
                    if ejercicios_cliente.data:
                        ejercicio_ids = [e['id'] for e in ejercicios_cliente.data]
                        query = query.in_('ejercicio_fiscal_id', ejercicio_ids)
                    else:
                        st.info("Este cliente no tiene gastos directos registrados.")
                        return
                else:
                    st.info("Este cliente no tiene gastos directos registrados.")
                    return
            
            response = query.order('fecha', desc=True).limit(100).execute()
            
            if response.data:
                df = pd.DataFrame(response.data)
                
                st.markdown(f"**Total gastos directos:** {format_currency(df['importe'].sum())}")
                
                clasificaciones = ['Todas'] + sorted(list(set([g.get('clasificacion', 'Sin clasificar') for g in response.data if g.get('clasificacion')])))
                clasificacion_filter = st.selectbox("Filtrar por clasificación", clasificaciones)
                
                if clasificacion_filter != 'Todas':
                    df = df[df['clasificacion'] == clasificacion_filter]
                
                for _, gasto in df.iterrows():
                    propiedad = gasto.get('propiedades', {})
                    direccion = propiedad.get('direccion', 'N/A') if propiedad else 'N/A'
                    ejercicio_obj = gasto.get('ejercicios_fiscales', {})
                    ejercicio = ejercicio_obj.get('ejercicio', 'N/A') if ejercicio_obj else 'N/A'
                    
                    with st.expander(f"💸 {gasto['concepto']} - {format_currency(gasto['importe'])} - {pd.to_datetime(gasto['fecha']).strftime('%d/%m/%y')}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Propiedad:** {direccion}")
                            st.markdown(f"**Ejercicio:** {ejercicio}")
                            st.markdown(f"**Concepto:** {gasto['concepto']}")
                            st.markdown(f"**Clasificación:** {gasto.get('clasificacion', 'N/A')}")
                        
                        with col2:
                            st.markdown(f"**Fecha:** {pd.to_datetime(gasto['fecha']).strftime('%d/%m/%y')}")
                            st.markdown(f"**Importe:** {format_currency(gasto['importe'])}")
                            st.markdown(f"**Nº Factura:** {gasto.get('numero_factura', 'N/A')}")
                        
                        if st.button("🗑️ Eliminar", key=f"delete_gd_{gasto['id']}"):
                            supabase.table('gastos_directos').delete().eq('id', gasto['id']).execute()
                            st.success("Gasto eliminado")
                            st.rerun()
            else:
                st.info("No hay gastos directos registrados")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")
    
    with tab_new:
        try:
            ejercicios_response = supabase.table('ejercicios_fiscales').select('id, ejercicio, propiedad_id, propiedades(direccion)').execute()
            
            if not ejercicios_response.data:
                st.warning("⚠️ No hay ejercicios fiscales registrados.")
                return
            
            ejercicios_options = {
                f"{e['ejercicio']} - {e['propiedades']['direccion'] if e.get('propiedades') else 'N/A'}": e['id'] 
                for e in ejercicios_response.data
            }
            
            with st.form("form_nuevo_gasto_directo", clear_on_submit=True):
                selected_ejercicio = st.selectbox("Ejercicio Fiscal *", list(ejercicios_options.keys()))
                ejercicio_fiscal_id = ejercicios_options[selected_ejercicio]
                
                ejercicio_data = next(e for e in ejercicios_response.data if e['id'] == ejercicio_fiscal_id)
                propiedad_id = ejercicio_data['propiedad_id']
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fecha = st.date_input("Fecha *", value=datetime.now().date())
                    concepto = st.text_input("Concepto *", placeholder="Ej: Comisión plataforma")
                
                with col2:
                    clasificacion = st.selectbox("Clasificación", [
                        "Comisión alquiler",
                        "Limpieza",
                        "Reparación",
                        "Mantenimiento",
                        "Suministros",
                        "Otros"
                    ])
                    numero_factura = st.text_input("Nº Factura", placeholder="FAC-2024-001")
                
                importe = st.number_input("Importe (€) *", min_value=0.0, step=10.0, format="%.2f")
                
                submitted = st.form_submit_button("💾 Guardar Gasto Directo", use_container_width=True)
                
                if submitted:
                    if not concepto or importe <= 0:
                        st.error("⚠️ Completa todos los campos obligatorios")
                        return
                    
                    try:
                        nuevo_gasto = {
                            'propiedad_id': propiedad_id,
                            'ejercicio_fiscal_id': ejercicio_fiscal_id,
                            'fecha': fecha.isoformat(),
                            'concepto': concepto,
                            'numero_factura': numero_factura if numero_factura else None,
                            'importe': importe,
                            'clasificacion': clasificacion
                        }
                        
                        supabase.table('gastos_directos').insert(nuevo_gasto).execute()
                        
                        st.success(f"✅ Gasto directo de {format_currency(importe)} registrado")
                        
                        from pages.ejercicios_fiscales import recalcular_ejercicio
                        recalcular_ejercicio(supabase, ejercicio_fiscal_id)
                        
                        st.balloons()
                    
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")

def show_gastos_fijos(supabase):
    st.markdown("### Gastos Fijos")
    st.caption("Gastos que se prorratean según % de ocupación (IBI, comunidad, suministros, etc.)")
    
    tab_list, tab_new = st.tabs(["📋 Listado", "➕ Nuevo Gasto Fijo"])
    
    with tab_list:
        # Aplicar filtro de cliente global
        cliente_id_filtro = st.session_state.get('selected_cliente_id')
        
        try:
            query = supabase.table('gastos_fijos').select(
                '*, propiedades(direccion, cliente_id), ejercicios_fiscales(ejercicio)'
            )
            
            # Filtrar por cliente si está seleccionado
            if cliente_id_filtro:
                props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
                if props_cliente.data:
                    prop_ids = [p['id'] for p in props_cliente.data]
                    ejercicios_cliente = supabase.table('ejercicios_fiscales').select('id').in_('propiedad_id', prop_ids).execute()
                    if ejercicios_cliente.data:
                        ejercicio_ids = [e['id'] for e in ejercicios_cliente.data]
                        query = query.in_('ejercicio_fiscal_id', ejercicio_ids)
                    else:
                        st.info("Este cliente no tiene gastos fijos registrados.")
                        return
                else:
                    st.info("Este cliente no tiene gastos fijos registrados.")
                    return
            
            response = query.order('fecha', desc=True).limit(100).execute()
            
            if response.data:
                df = pd.DataFrame(response.data)
                
                total_importe = df['importe_total'].sum()
                total_deducible = df['importe_deducible'].sum()
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Total Importe", format_currency(total_importe))
                with col2:
                    st.metric("Total Deducible", format_currency(total_deducible))
                
                for _, gasto in df.iterrows():
                    propiedad = gasto.get('propiedades', {})
                    direccion = propiedad.get('direccion', 'N/A') if propiedad else 'N/A'
                    ejercicio_obj = gasto.get('ejercicios_fiscales', {})
                    ejercicio = ejercicio_obj.get('ejercicio', 'N/A') if ejercicio_obj else 'N/A'
                    
                    with st.expander(f"🔧 {gasto['tipo']} - {format_currency(gasto['importe_total'])} - {pd.to_datetime(gasto['fecha']).strftime('%d/%m/%y')}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Propiedad:** {direccion}")
                            st.markdown(f"**Ejercicio:** {ejercicio}")
                            st.markdown(f"**Tipo:** {gasto['tipo']}")
                        
                        with col2:
                            st.markdown(f"**Fecha:** {pd.to_datetime(gasto['fecha']).strftime('%d/%m/%y')}")
                            st.markdown(f"**Importe Total:** {format_currency(gasto['importe_total'])}")
                            st.markdown(f"**Importe Deducible:** {format_currency(gasto.get('importe_deducible', 0))}")
                        
                        if st.button("🗑️ Eliminar", key=f"delete_gf_{gasto['id']}"):
                            supabase.table('gastos_fijos').delete().eq('id', gasto['id']).execute()
                            st.success("Gasto eliminado")
                            st.rerun()
            else:
                st.info("No hay gastos fijos registrados")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")
    
    with tab_new:
        try:
            ejercicios_response = supabase.table('ejercicios_fiscales').select('id, ejercicio, dias_propiedad, dias_alquilados, propiedad_id, propiedades(direccion)').execute()
            
            if not ejercicios_response.data:
                st.warning("⚠️ No hay ejercicios fiscales registrados.")
                return
            
            ejercicios_options = {
                f"{e['ejercicio']} - {e['propiedades']['direccion'] if e.get('propiedades') else 'N/A'}": e['id'] 
                for e in ejercicios_response.data
            }
            
            with st.form("form_nuevo_gasto_fijo", clear_on_submit=True):
                selected_ejercicio = st.selectbox("Ejercicio Fiscal *", list(ejercicios_options.keys()))
                ejercicio_fiscal_id = ejercicios_options[selected_ejercicio]
                
                ejercicio_data = next(e for e in ejercicios_response.data if e['id'] == ejercicio_fiscal_id)
                propiedad_id = ejercicio_data['propiedad_id']
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fecha = st.date_input("Fecha *", value=datetime.now().date())
                
                with col2:
                    tipo = st.selectbox("Tipo de gasto *", [
                        "Internet",
                        "Comunidad",
                        "Luz",
                        "Agua",
                        "Gas",
                        "IBI",
                        "Basura",
                        "Seguro"
                    ])
                
                importe_total = st.number_input("Importe Total (€) *", min_value=0.0, step=10.0, format="%.2f")
                
                importe_deducible = calculate_gasto_fijo_deducible(
                    importe_total,
                    ejercicio_data['dias_propiedad'],
                    ejercicio_data['dias_alquilados']
                )
                
                st.info(f"💡 Importe deducible calculado (según % ocupación): {format_currency(importe_deducible)}")
                
                submitted = st.form_submit_button("💾 Guardar Gasto Fijo", use_container_width=True)
                
                if submitted:
                    if importe_total <= 0:
                        st.error("⚠️ El importe debe ser mayor que 0")
                        return
                    
                    try:
                        nuevo_gasto = {
                            'propiedad_id': propiedad_id,
                            'ejercicio_fiscal_id': ejercicio_fiscal_id,
                            'fecha': fecha.isoformat(),
                            'tipo': tipo,
                            'importe_total': importe_total,
                            'importe_deducible': importe_deducible
                        }
                        
                        supabase.table('gastos_fijos').insert(nuevo_gasto).execute()
                        
                        st.success(f"✅ Gasto fijo de {format_currency(importe_total)} registrado (deducible: {format_currency(importe_deducible)})")
                        
                        from pages.ejercicios_fiscales import recalcular_ejercicio
                        recalcular_ejercicio(supabase, ejercicio_fiscal_id)
                        
                        st.balloons()
                    
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")

def show_amortizacion_muebles(supabase):
    st.markdown("### Amortización de Muebles y Equipamiento")
    st.caption("Registro de muebles y equipamiento con amortización del 10% anual durante 10 años")
    
    tab_list, tab_new = st.tabs(["📋 Listado", "➕ Nuevo Mueble"])
    
    with tab_list:
        try:
            response = supabase.table('amortizacion_muebles').select('*, propiedades(direccion)').order('fecha_compra', desc=True).execute()
            
            if response.data:
                st.markdown(f"**Total muebles registrados:** {len(response.data)}")
                
                for mueble in response.data:
                    propiedad = mueble.get('propiedades', {})
                    direccion = propiedad.get('direccion', 'N/A') if propiedad else 'N/A'
                    
                    deduccion_anual = mueble['importe'] * mueble.get('porcentaje_anual', 0.10)
                    
                    with st.expander(f"🛋️ {mueble['concepto']} - {format_currency(mueble['importe'])}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.markdown(f"**Propiedad:** {direccion}")
                            st.markdown(f"**Fecha compra:** {pd.to_datetime(mueble['fecha_compra']).strftime('%d/%m/%y')}")
                            st.markdown(f"**Importe:** {format_currency(mueble['importe'])}")
                        
                        with col2:
                            st.markdown(f"**Concepto:** {mueble['concepto']}")
                            st.markdown(f"**% Anual:** {mueble.get('porcentaje_anual', 0.10) * 100}%")
                            st.markdown(f"**Deducción anual:** {format_currency(deduccion_anual)}")
                        
                        if st.button("🗑️ Eliminar", key=f"delete_mueble_{mueble['id']}"):
                            supabase.table('amortizacion_muebles').delete().eq('id', mueble['id']).execute()
                            st.success("Mueble eliminado")
                            st.rerun()
            else:
                st.info("No hay muebles registrados")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")
    
    with tab_new:
        try:
            propiedades_response = supabase.table('propiedades').select('id, direccion').execute()
            
            if not propiedades_response.data:
                st.warning("⚠️ No hay propiedades registradas.")
                return
            
            propiedades_options = {p['direccion']: p['id'] for p in propiedades_response.data}
            
            with st.form("form_nuevo_mueble", clear_on_submit=True):
                selected_propiedad = st.selectbox("Propiedad *", list(propiedades_options.keys()))
                propiedad_id = propiedades_options[selected_propiedad]
                
                col1, col2 = st.columns(2)
                
                with col1:
                    fecha_compra = st.date_input("Fecha de compra *", value=datetime.now().date())
                
                with col2:
                    importe = st.number_input("Importe (€) *", min_value=0.0, step=100.0, format="%.2f")
                
                concepto = st.text_input("Concepto *", placeholder="Ej: Cama, Sofá, Lavadora, etc.")
                
                porcentaje_anual = st.number_input("% Amortización anual", min_value=0.0, max_value=100.0, value=10.0, step=1.0) / 100
                
                st.info(f"💡 Deducción anual: {format_currency(importe * porcentaje_anual)}")
                
                submitted = st.form_submit_button("💾 Guardar Mueble", use_container_width=True)
                
                if submitted:
                    if not concepto or importe <= 0:
                        st.error("⚠️ Completa todos los campos obligatorios")
                        return
                    
                    try:
                        nuevo_mueble = {
                            'propiedad_id': propiedad_id,
                            'fecha_compra': fecha_compra.isoformat(),
                            'concepto': concepto,
                            'importe': importe,
                            'porcentaje_anual': porcentaje_anual
                        }
                        
                        supabase.table('amortizacion_muebles').insert(nuevo_mueble).execute()
                        
                        st.success(f"✅ Mueble {concepto} registrado por {format_currency(importe)}")
                        st.balloons()
                    
                    except Exception as e:
                        st.error(f"Error: {str(e)}")
        
        except Exception as e:
            st.error(f"Error: {str(e)}")
