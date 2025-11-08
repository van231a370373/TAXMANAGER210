import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import io
from utils.db import get_supabase
from utils.formatters import format_currency
from utils.calculations import calculate_prorrateo

def show():
    st.markdown('<div class="main-header">💰 Gestión de Ingresos</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Registro de ingresos por alquileres</div>', unsafe_allow_html=True)
    
    supabase = get_supabase()
    if not supabase:
        st.error("Error de conexión a la base de datos")
        return
    
    tab1, tab2, tab3 = st.tabs(["📋 Listado de Ingresos", "➕ Nuevo Ingreso", "📤 Importar Excel"])
    
    with tab1:
        show_ingresos_list(supabase)
    
    with tab2:
        show_nuevo_ingreso(supabase)
    
    with tab3:
        show_importar_ingresos(supabase)

def show_ingresos_list(supabase):
    st.markdown("### Ingresos Registrados")
    
    # Aplicar filtro de cliente global
    cliente_id_filtro = st.session_state.get('selected_cliente_id')
    
    try:
        query = supabase.table('ingresos').select(
            '*, propiedades(direccion, cliente_id), ejercicios_fiscales(ejercicio)'
        )
        
        # Filtrar por cliente si está seleccionado
        if cliente_id_filtro:
            # Obtener ejercicios del cliente
            props_cliente = supabase.table('propiedades').select('id').eq('cliente_id', cliente_id_filtro).execute()
            if props_cliente.data:
                prop_ids = [p['id'] for p in props_cliente.data]
                ejercicios_cliente = supabase.table('ejercicios_fiscales').select('id').in_('propiedad_id', prop_ids).execute()
                if ejercicios_cliente.data:
                    ejercicio_ids = [e['id'] for e in ejercicios_cliente.data]
                    query = query.in_('ejercicio_fiscal_id', ejercicio_ids)
                else:
                    st.info("Este cliente no tiene ingresos registrados.")
                    return
            else:
                st.info("Este cliente no tiene ingresos registrados.")
                return
        
        response = query.order('fecha', desc=True).limit(100).execute()
        
        if not response.data:
            if cliente_id_filtro:
                st.info("Este cliente no tiene ingresos registrados.")
            else:
                st.info("No hay ingresos registrados. Añade tu primer ingreso en la pestaña 'Nuevo Ingreso'.")
            return
        
        ejercicios_response = supabase.table('ejercicios_fiscales').select('id, ejercicio, propiedades(direccion)').execute()
        ejercicios_dict = {
            e['id']: f"{e['ejercicio']} - {e['propiedades']['direccion'] if e.get('propiedades') else 'N/A'}" 
            for e in ejercicios_response.data
        } if ejercicios_response.data else {}
        
        ejercicio_filter = st.selectbox(
            "Filtrar por ejercicio fiscal",
            ["Todos"] + list(ejercicios_dict.values())
        )
        
        df = pd.DataFrame(response.data)
        
        if ejercicio_filter != "Todos":
            ejercicio_id = [k for k, v in ejercicios_dict.items() if v == ejercicio_filter][0]
            df = df[df['ejercicio_fiscal_id'] == ejercicio_id]
        
        if len(df) > 0:
            st.markdown(f"**Total ingresos mostrados:** {format_currency(df['importe'].sum())}")
            
            for _, ingreso in df.iterrows():
                propiedad = ingreso.get('propiedades', {})
                direccion = propiedad.get('direccion', 'N/A') if propiedad else 'N/A'
                ejercicio_obj = ingreso.get('ejercicios_fiscales', {})
                ejercicio = ejercicio_obj.get('ejercicio', 'N/A') if ejercicio_obj else 'N/A'
                
                with st.expander(f"💰 {ingreso['inquilino'] or 'Sin nombre'} - {format_currency(ingreso['importe'])} - {pd.to_datetime(ingreso['check_in']).strftime('%d/%m/%y')}"):
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.markdown(f"**Propiedad:** {direccion}")
                        st.markdown(f"**Ejercicio:** {ejercicio}")
                        st.markdown(f"**Inquilino:** {ingreso.get('inquilino', 'N/A')}")
                    
                    with col2:
                        st.markdown(f"**Check-in:** {pd.to_datetime(ingreso['check_in']).strftime('%d/%m/%y')}")
                        st.markdown(f"**Check-out:** {pd.to_datetime(ingreso['check_out']).strftime('%d/%m/%y')}")
                        st.markdown(f"**Noches:** {ingreso['noches']}")
                    
                    with col3:
                        st.markdown(f"**Importe total:** {format_currency(ingreso['importe'])}")
                        if ingreso.get('importe_vivienda') or ingreso.get('importe_garaje'):
                            st.markdown(f"**Vivienda:** {format_currency(ingreso.get('importe_vivienda', 0))}")
                            st.markdown(f"**Garaje:** {format_currency(ingreso.get('importe_garaje', 0))}")
                    
                    if st.button("🗑️ Eliminar", key=f"delete_ingreso_{ingreso['id']}"):
                        try:
                            supabase.table('ingresos').delete().eq('id', ingreso['id']).execute()
                            st.success("Ingreso eliminado")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error: {str(e)}")
    
    except Exception as e:
        st.error(f"Error al cargar ingresos: {str(e)}")

def show_nuevo_ingreso(supabase):
    st.markdown("### Registrar Nuevo Ingreso")
    
    try:
        ejercicios_response = supabase.table('ejercicios_fiscales').select('id, ejercicio, propiedad_id, propiedades(direccion, clientes(nombre))').execute()
        
        if not ejercicios_response.data:
            st.warning("⚠️ No hay ejercicios fiscales registrados. Por favor, crea un ejercicio fiscal primero.")
            return
        
        ejercicios_options = {
            f"{e['ejercicio']} - {e['propiedades']['direccion']} - {e['propiedades']['clientes']['nombre'] if e['propiedades'].get('clientes') else 'N/A'}": e['id'] 
            for e in ejercicios_response.data
        }
        
        with st.form("form_nuevo_ingreso", clear_on_submit=True):
            selected_ejercicio = st.selectbox("Ejercicio Fiscal *", list(ejercicios_options.keys()))
            ejercicio_fiscal_id = ejercicios_options[selected_ejercicio]
            
            ejercicio_data = next(e for e in ejercicios_response.data if e['id'] == ejercicio_fiscal_id)
            propiedad_id = ejercicio_data['propiedad_id']
            
            inquilino = st.text_input("Inquilino", placeholder="Nombre del huésped")
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                check_in = st.date_input("Check-in *", value=datetime.now().date())
            
            with col2:
                check_out = st.date_input("Check-out *", value=datetime.now().date() + timedelta(days=7))
            
            with col3:
                noches = (check_out - check_in).days
                st.metric("Noches", noches)
            
            importe = st.number_input("Importe total (€) *", min_value=0.0, step=10.0, format="%.2f")
            
            submitted = st.form_submit_button("💾 Guardar Ingreso", use_container_width=True)
            
            if submitted:
                if noches <= 0:
                    st.error("⚠️ El check-out debe ser posterior al check-in")
                    return
                
                if importe <= 0:
                    st.error("⚠️ El importe debe ser mayor que 0")
                    return
                
                try:
                    unidades_response = supabase.table('unidades_catastrales').select('*').eq('propiedad_id', propiedad_id).execute()
                    unidades = unidades_response.data if unidades_response.data else []
                    
                    importe_vivienda = None
                    importe_garaje = None
                    
                    if len(unidades) == 2:
                        vivienda = next((u for u in unidades if u['tipo'] == 'vivienda'), None)
                        garaje = next((u for u in unidades if u['tipo'] == 'garaje'), None)
                        
                        if vivienda and garaje:
                            importe_vivienda, importe_garaje = calculate_prorrateo(
                                vivienda['valor_catastral'],
                                garaje['valor_catastral'],
                                importe
                            )
                    
                    nuevo_ingreso = {
                        'propiedad_id': propiedad_id,
                        'ejercicio_fiscal_id': ejercicio_fiscal_id,
                        'fecha': check_in.isoformat(),
                        'inquilino': inquilino if inquilino else None,
                        'check_in': check_in.isoformat(),
                        'check_out': check_out.isoformat(),
                        'noches': noches,
                        'importe': importe,
                        'importe_vivienda': importe_vivienda,
                        'importe_garaje': importe_garaje
                    }
                    
                    supabase.table('ingresos').insert(nuevo_ingreso).execute()
                    
                    st.success(f"✅ Ingreso de {format_currency(importe)} registrado correctamente ({noches} noches)")
                    
                    from pages.ejercicios_fiscales import recalcular_ejercicio
                    recalcular_ejercicio(supabase, ejercicio_fiscal_id)
                    
                    st.balloons()
                
                except Exception as e:
                    st.error(f"Error al crear ingreso: {str(e)}")
    
    except Exception as e:
        st.error(f"Error: {str(e)}")

def show_importar_ingresos(supabase):
    st.markdown("### 📤 Importar Ingresos desde Excel")
    
    st.info("""
    ℹ️ **Formato del archivo Excel:**
    - Columnas esperadas: Inquilino, Check-in, Check-out, Noches, Importe
    - Formato de fechas: DD/MM/YYYY o YYYY-MM-DD
    - El archivo debe tener una hoja con datos tabulares
    """)
    
    try:
        ejercicios_response = supabase.table('ejercicios_fiscales').select('id, ejercicio, propiedades(direccion)').execute()
        
        if not ejercicios_response.data:
            st.warning("⚠️ No hay ejercicios fiscales registrados.")
            return
        
        ejercicios_options = {
            f"{e['ejercicio']} - {e['propiedades']['direccion'] if e.get('propiedades') else 'N/A'}": e['id'] 
            for e in ejercicios_response.data
        }
        
        selected_ejercicio = st.selectbox("Seleccionar Ejercicio Fiscal", list(ejercicios_options.keys()))
        ejercicio_fiscal_id = ejercicios_options[selected_ejercicio]
        
        uploaded_file = st.file_uploader("Cargar archivo Excel", type=['xlsx', 'xls', 'csv'])
        
        if uploaded_file:
            try:
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                st.markdown("#### Vista previa de datos")
                st.dataframe(df.head(10))
                
                col1, col2, col3, col4, col5 = st.columns(5)
                
                with col1:
                    col_inquilino = st.selectbox("Columna: Inquilino", df.columns, index=0)
                
                with col2:
                    col_checkin = st.selectbox("Columna: Check-in", df.columns, index=1 if len(df.columns) > 1 else 0)
                
                with col3:
                    col_checkout = st.selectbox("Columna: Check-out", df.columns, index=2 if len(df.columns) > 2 else 0)
                
                with col4:
                    col_noches = st.selectbox("Columna: Noches", df.columns, index=3 if len(df.columns) > 3 else 0)
                
                with col5:
                    col_importe = st.selectbox("Columna: Importe", df.columns, index=4 if len(df.columns) > 4 else 0)
                
                if st.button("📥 Importar Datos", use_container_width=True):
                    importados = 0
                    errores = []
                    
                    ejercicio_data = next(e for e in ejercicios_response.data if e['id'] == ejercicio_fiscal_id)
                    propiedad_id = ejercicio_data.get('propiedad_id')
                    
                    for idx, row in df.iterrows():
                        try:
                            inquilino = str(row[col_inquilino]) if pd.notna(row[col_inquilino]) else None
                            check_in = pd.to_datetime(row[col_checkin])
                            check_out = pd.to_datetime(row[col_checkout])
                            noches = int(row[col_noches]) if pd.notna(row[col_noches]) else (check_out - check_in).days
                            importe = float(row[col_importe])
                            
                            nuevo_ingreso = {
                                'propiedad_id': propiedad_id,
                                'ejercicio_fiscal_id': ejercicio_fiscal_id,
                                'fecha': check_in.date().isoformat(),
                                'inquilino': inquilino,
                                'check_in': check_in.date().isoformat(),
                                'check_out': check_out.date().isoformat(),
                                'noches': noches,
                                'importe': importe
                            }
                            
                            supabase.table('ingresos').insert(nuevo_ingreso).execute()
                            importados += 1
                        
                        except Exception as e:
                            errores.append(f"Fila {idx + 1}: {str(e)}")
                    
                    if importados > 0:
                        st.success(f"✅ Se importaron {importados} ingresos correctamente")
                        from pages.ejercicios_fiscales import recalcular_ejercicio
                        recalcular_ejercicio(supabase, ejercicio_fiscal_id)
                        st.balloons()
                    
                    if errores:
                        st.warning(f"⚠️ Se encontraron {len(errores)} errores:")
                        for error in errores[:5]:
                            st.error(error)
            
            except Exception as e:
                st.error(f"Error al procesar el archivo: {str(e)}")
    
    except Exception as e:
        st.error(f"Error: {str(e)}")
