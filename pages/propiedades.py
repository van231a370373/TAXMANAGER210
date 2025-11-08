import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_currency, format_percentage

def show():
    st.markdown('<div class="main-header">🏘️ Gestión de Propiedades</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Administración de propiedades y unidades catastrales</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    tab1, tab2 = st.tabs(["📋 Listado de Propiedades", "➕ Nueva Propiedad"])
    
    with tab1:
        show_propiedades_list(supabase)
    
    with tab2:
        show_nueva_propiedad(supabase)

def show_propiedades_list(supabase):
    st.markdown("### Propiedades Registradas")
    
    try:
        response = supabase.table('propiedades').select('*, clientes(nombre, nif)').order('created_at', desc=True).execute()
        
        if not response.data:
            st.info("No hay propiedades registradas. Añade tu primera propiedad en la pestaña 'Nueva Propiedad'.")
            return
        
        clientes_response = supabase.table('clientes').select('id, nombre').execute()
        clientes_dict = {c['id']: c['nombre'] for c in clientes_response.data} if clientes_response.data else {}
        
        cliente_filter = st.selectbox(
            "Filtrar por cliente",
            ["Todos"] + list(clientes_dict.values())
        )
        
        df = pd.DataFrame(response.data)
        
        if cliente_filter != "Todos":
            cliente_id = [k for k, v in clientes_dict.items() if v == cliente_filter][0]
            df = df[df['cliente_id'] == cliente_id]
        
        for _, prop in df.iterrows():
            cliente_nombre = prop['clientes']['nombre'] if prop.get('clientes') else 'N/A'
            
            unidades_response = supabase.table('unidades_catastrales').select('*').eq('propiedad_id', prop['id']).execute()
            unidades = unidades_response.data if unidades_response.data else []
            
            tipos_unidades = [u['tipo'] for u in unidades]
            tipo_display = " + ".join([t.title() for t in tipos_unidades]) if tipos_unidades else "Sin unidades"
            
            with st.expander(f"🏠 {prop['direccion']} - {cliente_nombre} ({tipo_display})"):
                st.markdown(f"**Cliente:** {cliente_nombre}")
                st.markdown(f"**Dirección:** {prop['direccion']}")
                st.markdown(f"**Fecha de compra:** {pd.to_datetime(prop['fecha_compra']).strftime('%d/%m/%Y')}")
                st.markdown(f"**Precio de compra:** {format_currency(prop['precio_compra'])}")
                st.markdown(f"**Titulares:** {prop.get('num_titulares', 1)}")
                
                if prop.get('tiene_hipoteca', False):
                    st.markdown(f"**Hipoteca:** ✅ Sí - {format_currency(prop.get('importe_hipoteca', 0))}")
                
                st.markdown("---")
                st.markdown("#### Unidades Catastrales")
                
                if unidades:
                    for unidad in unidades:
                        st.markdown(f"""
                        **{unidad['tipo'].upper()}**
                        - Referencia catastral: `{unidad['ref_catastral']}`
                        - Valor catastral: {format_currency(unidad['valor_catastral'])}
                        - Valor construcción: {format_currency(unidad.get('valor_catastral_construccion', 0))}
                        - % Amortizable: {format_percentage(unidad.get('porcentaje_amortizable', 0) * 100)}
                        - Revisado: {"✅ Sí" if unidad.get('valor_catastral_revisado', False) else "❌ No"}
                        """)
                else:
                    st.warning("No hay unidades catastrales registradas para esta propiedad")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("➕ Añadir Unidad Catastral", key=f"add_unit_{prop['id']}"):
                        st.session_state['add_unit_to_prop'] = prop['id']
                        st.rerun()
                
                with col2:
                    if st.button("🗑️ Eliminar Propiedad", key=f"delete_prop_{prop['id']}"):
                        try:
                            supabase.table('propiedades').delete().eq('id', prop['id']).execute()
                            st.success("Propiedad eliminada correctamente")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
        
        if 'add_unit_to_prop' in st.session_state:
            st.markdown("---")
            show_add_unidad_catastral(supabase, st.session_state['add_unit_to_prop'])
    
    except Exception as e:
        st.error(f"Error al cargar propiedades: {str(e)}")

def show_nueva_propiedad(supabase):
    st.markdown("### Registrar Nueva Propiedad")
    
    try:
        clientes_response = supabase.table('clientes').select('id, nombre, nif').execute()
        
        if not clientes_response.data:
            st.warning("⚠️ No hay clientes registrados. Por favor, crea un cliente primero.")
            return
        
        clientes_options = {f"{c['nombre']} ({c['nif']})": c['id'] for c in clientes_response.data}
        
        with st.form("form_nueva_propiedad", clear_on_submit=True):
            st.markdown("#### Datos Generales")
            
            selected_cliente = st.selectbox("Cliente *", list(clientes_options.keys()))
            cliente_id = clientes_options[selected_cliente]
            
            direccion = st.text_input("Dirección completa *", placeholder="Av. Camarón de la Isla 2, Bl 1A, Es 4, Pl 01")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                fecha_compra = st.date_input("Fecha de compra *")
            
            with col2:
                precio_compra = st.number_input("Precio de compra (€) *", min_value=0.0, step=1000.0, format="%.2f")
            
            with col3:
                num_titulares = st.number_input("Número de titulares *", min_value=1, value=1)
            
            st.markdown("#### Costes de Adquisición")
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                coste_notario = st.number_input("Notaría (€)", min_value=0.0, step=100.0, format="%.2f")
            
            with col2:
                coste_registro = st.number_input("Registro (€)", min_value=0.0, step=100.0, format="%.2f")
            
            with col3:
                coste_ajd_itp = st.number_input("AJD/ITP (€) *", min_value=0.0, step=100.0, format="%.2f")
            
            with col4:
                coste_gestoria = st.number_input("Gestoría (€)", min_value=0.0, step=100.0, format="%.2f")
            
            col1, col2 = st.columns(2)
            
            with col1:
                coste_intermediarios = st.number_input("Intermediarios (€)", min_value=0.0, step=100.0, format="%.2f")
            
            with col2:
                coste_tasacion = st.number_input("Tasación (€)", min_value=0.0, step=100.0, format="%.2f")
            
            st.markdown("#### Hipoteca (opcional)")
            
            tiene_hipoteca = st.checkbox("¿Tiene hipoteca?")
            
            if tiene_hipoteca:
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    importe_hipoteca = st.number_input("Importe hipoteca (€)", min_value=0.0, step=1000.0, format="%.2f")
                
                with col2:
                    comision_apertura = st.number_input("Comisión apertura (€)", min_value=0.0, step=100.0, format="%.2f")
                
                with col3:
                    comision_cheque = st.number_input("Comisión cheque (€)", min_value=0.0, step=100.0, format="%.2f")
                
                coste_seguros_hipoteca = st.number_input("Seguros hipoteca (€)", min_value=0.0, step=100.0, format="%.2f")
            else:
                importe_hipoteca = 0
                comision_apertura = 0
                comision_cheque = 0
                coste_seguros_hipoteca = 0
            
            submitted = st.form_submit_button("💾 Guardar Propiedad", use_container_width=True)
            
            if submitted:
                if not direccion or not precio_compra:
                    st.error("⚠️ Por favor completa los campos obligatorios (*)")
                    return
                
                try:
                    nueva_propiedad = {
                        'cliente_id': cliente_id,
                        'direccion': direccion,
                        'fecha_compra': fecha_compra.isoformat(),
                        'precio_compra': precio_compra,
                        'num_titulares': num_titulares,
                        'coste_notario': coste_notario,
                        'coste_registro': coste_registro,
                        'coste_ajd_itp': coste_ajd_itp,
                        'coste_gestoria': coste_gestoria,
                        'coste_intermediarios': coste_intermediarios,
                        'coste_tasacion': coste_tasacion,
                        'tiene_hipoteca': tiene_hipoteca,
                        'importe_hipoteca': importe_hipoteca if tiene_hipoteca else None,
                        'comision_apertura': comision_apertura if tiene_hipoteca else None,
                        'comision_cheque': comision_cheque if tiene_hipoteca else None,
                        'coste_seguros_hipoteca': coste_seguros_hipoteca if tiene_hipoteca else None,
                        'activa': True
                    }
                    
                    response = supabase.table('propiedades').insert(nueva_propiedad).execute()
                    
                    if response.data:
                        propiedad_id = response.data[0]['id']
                        st.success(f"✅ Propiedad creada correctamente en {direccion}")
                        st.info("ℹ️ Ahora debes añadir al menos una unidad catastral (vivienda, garaje, etc.)")
                        st.session_state['add_unit_to_prop'] = propiedad_id
                        st.balloons()
                        st.rerun()
                
                except Exception as e:
                    st.error(f"Error al crear propiedad: {str(e)}")
    
    except Exception as e:
        st.error(f"Error: {str(e)}")

def show_add_unidad_catastral(supabase, propiedad_id):
    st.markdown("### ➕ Añadir Unidad Catastral")
    
    with st.form("form_add_unidad"):
        tipo = st.selectbox("Tipo de unidad *", ["vivienda", "garaje"])
        
        ref_catastral = st.text_input("Referencia catastral *", placeholder="4764107UF7646S0017IB")
        
        col1, col2 = st.columns(2)
        
        with col1:
            valor_catastral = st.number_input("Valor catastral (€) *", min_value=0.0, step=100.0, format="%.2f")
        
        with col2:
            valor_catastral_construccion = st.number_input("Valor catastral construcción (€)", min_value=0.0, step=100.0, format="%.2f")
        
        col1, col2 = st.columns(2)
        
        with col1:
            valor_catastral_revisado = st.checkbox("¿Valor catastral revisado?")
        
        with col2:
            porcentaje_amortizable = st.number_input("% Amortizable", min_value=0.0, max_value=100.0, value=33.76, step=0.01, format="%.2f") / 100
        
        col1, col2 = st.columns(2)
        
        with col1:
            submitted = st.form_submit_button("💾 Guardar Unidad", use_container_width=True)
        
        with col2:
            cancel = st.form_submit_button("❌ Cancelar", use_container_width=True)
        
        if cancel:
            del st.session_state['add_unit_to_prop']
            st.rerun()
        
        if submitted:
            if not ref_catastral or not valor_catastral:
                st.error("⚠️ Por favor completa los campos obligatorios (*)")
                return
            
            try:
                existing = supabase.table('unidades_catastrales').select('ref_catastral').eq('ref_catastral', ref_catastral).execute()
                
                if existing.data:
                    st.error(f"⚠️ Ya existe una unidad catastral con la referencia {ref_catastral}")
                    return
                
                nueva_unidad = {
                    'propiedad_id': propiedad_id,
                    'ref_catastral': ref_catastral,
                    'tipo': tipo,
                    'valor_catastral': valor_catastral,
                    'valor_catastral_construccion': valor_catastral_construccion,
                    'valor_catastral_revisado': valor_catastral_revisado,
                    'porcentaje_amortizable': porcentaje_amortizable,
                    'activa': True
                }
                
                supabase.table('unidades_catastrales').insert(nueva_unidad).execute()
                
                st.success(f"✅ Unidad catastral ({tipo}) añadida correctamente")
                del st.session_state['add_unit_to_prop']
                st.rerun()
            
            except Exception as e:
                st.error(f"Error: {str(e)}")
