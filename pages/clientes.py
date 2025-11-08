import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_supabase
from utils.formatters import format_nif

def show():
    st.markdown('<div class="main-header">👥 Gestión de Clientes</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Administración de clientes y sus datos fiscales</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    tab1, tab2 = st.tabs(["📋 Listado de Clientes", "➕ Nuevo Cliente"])
    
    with tab1:
        show_clientes_list(supabase)
    
    with tab2:
        show_nuevo_cliente(supabase)

def show_clientes_list(supabase):
    st.markdown("### Clientes Registrados")
    
    try:
        response = supabase.table('clientes').select('*').order('created_at', desc=True).execute()
        
        if not response.data:
            st.info("No hay clientes registrados. Añade tu primer cliente en la pestaña 'Nuevo Cliente'.")
            return
        
        df = pd.DataFrame(response.data)
        
        search = st.text_input("🔍 Buscar por nombre o NIF", "")
        
        if search:
            df = df[df['nombre'].str.contains(search, case=False, na=False) | 
                   df['nif'].str.contains(search, case=False, na=False)]
        
        for _, cliente in df.iterrows():
            with st.expander(f"👤 {cliente['nombre']} - {format_nif(cliente['nif'])}"):
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.markdown(f"**NIF:** {format_nif(cliente['nif'])}")
                    st.markdown(f"**Email:** {cliente.get('email', 'N/A')}")
                
                with col2:
                    st.markdown(f"**Teléfono:** {cliente.get('telefono', 'N/A')}")
                    st.markdown(f"**País:** {cliente.get('pais_residencia', 'N/A')}")
                
                with col3:
                    residente_ue = "✅ Sí" if cliente.get('residente_ue', False) else "❌ No"
                    st.markdown(f"**Residente UE:** {residente_ue}")
                    fecha_alta = pd.to_datetime(cliente['fecha_alta']).strftime('%d/%m/%Y') if cliente.get('fecha_alta') else 'N/A'
                    st.markdown(f"**Fecha Alta:** {fecha_alta}")
                
                col_edit, col_delete, col_props = st.columns([1, 1, 2])
                
                with col_edit:
                    if st.button("✏️ Editar", key=f"edit_{cliente['id']}"):
                        st.session_state['edit_cliente'] = cliente
                        st.rerun()
                
                with col_delete:
                    if st.button("🗑️ Eliminar", key=f"delete_{cliente['id']}"):
                        if st.session_state.get(f"confirm_delete_{cliente['id']}", False):
                            try:
                                supabase.table('clientes').delete().eq('id', cliente['id']).execute()
                                st.success(f"Cliente {cliente['nombre']} eliminado correctamente")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error al eliminar: {str(e)}")
                        else:
                            st.session_state[f"confirm_delete_{cliente['id']}"] = True
                            st.warning("Haz clic de nuevo para confirmar")
                
                with col_props:
                    try:
                        props_response = supabase.table('propiedades').select('id').eq('cliente_id', cliente['id']).execute()
                        num_props = len(props_response.data) if props_response.data else 0
                        st.info(f"🏘️ {num_props} propiedad(es)")
                    except:
                        pass
        
        if 'edit_cliente' in st.session_state:
            st.markdown("---")
            show_edit_cliente(supabase, st.session_state['edit_cliente'])
    
    except Exception as e:
        st.error(f"Error al cargar clientes: {str(e)}")

def show_nuevo_cliente(supabase):
    st.markdown("### Registrar Nuevo Cliente")
    
    with st.form("form_nuevo_cliente", clear_on_submit=True):
        col1, col2 = st.columns(2)
        
        with col1:
            nombre = st.text_input("Nombre completo *", placeholder="Ej: Juan Pérez García")
            nif = st.text_input("NIF/NIE *", placeholder="Ej: 12345678A", max_chars=20).upper()
            email = st.text_input("Email", placeholder="ejemplo@email.com")
        
        with col2:
            telefono = st.text_input("Teléfono", placeholder="+34 600 123 456")
            pais_residencia = st.text_input("País de residencia *", placeholder="Ej: Polonia")
            residente_ue = st.checkbox("¿Es residente en la UE?", value=False)
        
        submitted = st.form_submit_button("💾 Guardar Cliente", use_container_width=True)
        
        if submitted:
            if not nombre or not nif or not pais_residencia:
                st.error("⚠️ Por favor completa los campos obligatorios (*)")
                return
            
            try:
                existing = supabase.table('clientes').select('nif').eq('nif', nif).execute()
                
                if existing.data:
                    st.error(f"⚠️ Ya existe un cliente con el NIF {nif}")
                    return
                
                nuevo_cliente = {
                    'nombre': nombre,
                    'nif': nif,
                    'email': email if email else None,
                    'telefono': telefono if telefono else None,
                    'pais_residencia': pais_residencia,
                    'residente_ue': residente_ue,
                    'fecha_alta': datetime.now().isoformat()
                }
                
                response = supabase.table('clientes').insert(nuevo_cliente).execute()
                
                if response.data:
                    st.success(f"✅ Cliente {nombre} creado correctamente con NIF {format_nif(nif)}")
                    st.balloons()
                else:
                    st.error("Error al crear el cliente")
            
            except Exception as e:
                st.error(f"Error: {str(e)}")

def show_edit_cliente(supabase, cliente):
    st.markdown("### ✏️ Editar Cliente")
    
    with st.form("form_edit_cliente"):
        col1, col2 = st.columns(2)
        
        with col1:
            nombre = st.text_input("Nombre completo *", value=cliente['nombre'])
            nif = st.text_input("NIF/NIE *", value=cliente['nif'], disabled=True)
            email = st.text_input("Email", value=cliente.get('email', ''))
        
        with col2:
            telefono = st.text_input("Teléfono", value=cliente.get('telefono', ''))
            pais_residencia = st.text_input("País de residencia *", value=cliente.get('pais_residencia', ''))
            residente_ue = st.checkbox("¿Es residente en la UE?", value=cliente.get('residente_ue', False))
        
        col_save, col_cancel = st.columns(2)
        
        with col_save:
            submitted = st.form_submit_button("💾 Guardar Cambios", use_container_width=True)
        
        with col_cancel:
            cancel = st.form_submit_button("❌ Cancelar", use_container_width=True)
        
        if cancel:
            del st.session_state['edit_cliente']
            st.rerun()
        
        if submitted:
            try:
                updated_cliente = {
                    'nombre': nombre,
                    'email': email if email else None,
                    'telefono': telefono if telefono else None,
                    'pais_residencia': pais_residencia,
                    'residente_ue': residente_ue,
                    'updated_at': datetime.now().isoformat()
                }
                
                supabase.table('clientes').update(updated_cliente).eq('id', cliente['id']).execute()
                
                st.success(f"✅ Cliente {nombre} actualizado correctamente")
                del st.session_state['edit_cliente']
                st.rerun()
            
            except Exception as e:
                st.error(f"Error al actualizar: {str(e)}")
