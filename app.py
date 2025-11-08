import streamlit as st
import os
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="Fiscal Manager - Gestión Fiscal de Alquileres",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded"
)

from utils.db import init_supabase
from pages import clientes, propiedades, ejercicios_fiscales, ingresos, gastos, dashboard, kpis

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .metric-positive {
        color: #28a745;
    }
    .metric-negative {
        color: #dc3545;
    }
    .section-divider {
        margin: 2rem 0;
        border-top: 2px solid #e0e0e0;
    }
    .stButton>button {
        width: 100%;
    }
    .info-box {
        background-color: #e3f2fd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #2196f3;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #e8f5e9;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #4caf50;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #fff3e0;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ff9800;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #ffebee;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #f44336;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

def main():
    if 'supabase' not in st.session_state:
        st.session_state.supabase = init_supabase()
    
    if st.session_state.supabase is None:
        st.error("⚠️ Error: No se pudo conectar con Supabase. Por favor, configura las variables SUPABASE_URL y SUPABASE_KEY en el archivo .env")
        st.info("📝 Para configurar la conexión:")
        st.code("""
SUPABASE_URL=https://tu-proyecto.supabase.co
SUPABASE_KEY=tu-clave-anon
        """)
        st.stop()
    
    st.sidebar.markdown("### 🏠 Fiscal Manager")
    st.sidebar.markdown("**Gestión Fiscal de Alquileres Turísticos**")
    st.sidebar.markdown("---")
    
    # SELECTOR DE CLIENTE GLOBAL
    try:
        clientes_response = st.session_state.supabase.table('clientes').select('id, nombre, nif').order('nombre').execute()
        if clientes_response.data:
            st.sidebar.markdown("### 👤 Cliente Activo")
            cliente_options = {f"{c['nombre']} ({c['nif']})": c['id'] for c in clientes_response.data}
            cliente_options_list = ["-- Todos los clientes --"] + list(cliente_options.keys())
            
            selected_option = st.sidebar.selectbox(
                "Selecciona un cliente",
                cliente_options_list,
                key="cliente_global"
            )
            
            if selected_option != "-- Todos los clientes --":
                st.session_state['selected_cliente_id'] = cliente_options[selected_option]
                st.session_state['selected_cliente_nombre'] = selected_option
            else:
                st.session_state['selected_cliente_id'] = None
                st.session_state['selected_cliente_nombre'] = None
            
            st.sidebar.markdown("---")
    except:
        st.session_state['selected_cliente_id'] = None
    
    menu_options = {
        "🏠 Inicio": "home",
        "👥 Clientes": "clientes",
        "🏘️ Propiedades": "propiedades",
        "📅 Ejercicios Fiscales": "ejercicios",
        "💰 Ingresos": "ingresos",
        "💸 Gastos": "gastos",
        "📊 Dashboard": "dashboard",
        "📈 KPIs y Rentabilidad": "kpis"
    }
    
    selected = st.sidebar.radio("Navegación", list(menu_options.keys()), label_visibility="collapsed")
    page = menu_options[selected]
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("#### ℹ️ Información")
    st.sidebar.info("Software de gestión fiscal para propiedades en alquiler turístico")
    
    if page == "home":
        show_home()
    elif page == "clientes":
        clientes.show()
    elif page == "propiedades":
        propiedades.show()
    elif page == "ejercicios":
        ejercicios_fiscales.show()
    elif page == "ingresos":
        ingresos.show()
    elif page == "gastos":
        gastos.show()
    elif page == "dashboard":
        dashboard.show()
    elif page == "kpis":
        kpis.show()

def show_home():
    st.markdown('<div class="main-header">🏠 Fiscal Manager</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Sistema de Gestión Fiscal para Alquileres Turísticos</div>', unsafe_allow_html=True)
    
    st.markdown("### Bienvenido al Sistema de Gestión Fiscal")
    
    st.markdown("""
    Este software está diseñado para asesores fiscales que gestionan propiedades en alquiler turístico 
    de clientes no residentes en España. Automatiza todos los cálculos fiscales necesarios y genera 
    informes detallados.
    """)
    
    st.markdown("### 🎯 Funcionalidades Principales")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        #### Gestión
        - ✅ **Clientes**: NIF único, residencia UE, datos fiscales
        - ✅ **Propiedades**: Vivienda, garaje o ambos (4 modos)
        - ✅ **Ejercicios Fiscales**: Gestión anual por propiedad
        - ✅ **Ingresos**: Registro detallado con prorrateo automático
        - ✅ **Gastos**: Directos y fijos con cálculo deducible
        """)
    
    with col2:
        st.markdown("""
        #### Cálculos Automáticos
        - ✅ **Amortización**: Inmueble (3%) y muebles (10%)
        - ✅ **Imputación de renta**: Días no alquilados
        - ✅ **Base imponible**: Ingresos - gastos - amortizaciones
        - ✅ **Cuota íntegra**: Cálculo automático al 19%
        - ✅ **KPIs**: ADR, RevPAR, ROI, presión fiscal
        """)
    
    st.markdown("---")
    
    st.markdown("### 📋 Guía Rápida")
    
    st.markdown("""
    1. **Crear Cliente**: Comienza añadiendo un cliente con su NIF único
    2. **Añadir Propiedad**: Define la propiedad con todos sus datos catastrales y de adquisición
    3. **Crear Ejercicio Fiscal**: Establece el año fiscal y días de propiedad/alquiler
    4. **Registrar Ingresos y Gastos**: Añade manualmente o importa desde Excel
    5. **Ver Dashboard**: Consulta resúmenes, gráficos y cálculos fiscales automáticos
    6. **Analizar KPIs**: Revisa métricas de rentabilidad y rendimiento
    7. **Exportar Informes**: Genera PDFs y Excel para declaraciones
    """)
    
    st.markdown("---")
    
    st.markdown("### 📊 Estadísticas del Sistema")
    
    try:
        supabase = st.session_state.supabase
        
        clientes_count = supabase.table('clientes').select('id', count='exact').execute()
        propiedades_count = supabase.table('propiedades').select('id', count='exact').execute()
        ejercicios_count = supabase.table('ejercicios_fiscales').select('id', count='exact').execute()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("👥 Clientes", clientes_count.count if clientes_count.count else 0)
        
        with col2:
            st.metric("🏘️ Propiedades", propiedades_count.count if propiedades_count.count else 0)
        
        with col3:
            st.metric("📅 Ejercicios Fiscales", ejercicios_count.count if ejercicios_count.count else 0)
    
    except Exception as e:
        st.warning("No se pudieron cargar las estadísticas. Asegúrate de que la base de datos esté configurada correctamente.")
    
    st.markdown("---")
    
    st.markdown("### ⚙️ Configuración de Base de Datos")
    
    with st.expander("📝 Instrucciones de Setup de Supabase"):
        st.markdown("""
        #### Paso 1: Crear proyecto en Supabase
        1. Ve a [supabase.com](https://supabase.com) y crea un nuevo proyecto
        2. Copia la URL del proyecto y la clave anon
        
        #### Paso 2: Configurar variables de entorno
        Crea un archivo `.env` con:
        ```
        SUPABASE_URL=https://tu-proyecto.supabase.co
        SUPABASE_KEY=tu-clave-anon
        ```
        
        #### Paso 3: Ejecutar migraciones SQL
        1. Abre el SQL Editor en Supabase
        2. Ejecuta el script `attached_assets/fiscal-db-init_1762621418883.sql`
        3. Verifica que todas las tablas se crearon correctamente
        
        #### Paso 4: Reiniciar la aplicación
        La aplicación detectará automáticamente la conexión
        """)

if __name__ == "__main__":
    main()
