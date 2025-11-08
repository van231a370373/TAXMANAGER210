# 🏠 Fiscal Manager - Gestión Fiscal de Alquileres Turísticos

Sistema completo de gestión fiscal para propiedades en alquiler turístico, diseñado para asesores fiscales que trabajan con clientes no residentes en España.

## 📋 Características Principales

### Gestión Completa
- ✅ **Clientes**: NIF único, residencia UE, datos fiscales
- ✅ **Propiedades**: Soporte para vivienda, garaje o ambos (4 modos)
- ✅ **Ejercicios Fiscales**: Gestión anual por propiedad
- ✅ **Ingresos**: Registro detallado con prorrateo automático
- ✅ **Gastos**: Directos y fijos con cálculo deducible automático

### Cálculos Automáticos
- ✅ **Amortización**: Inmueble (3% anual) y muebles (10% anual)
- ✅ **Imputación de renta**: Cálculo para días no alquilados (2% o 1.1% según valor catastral revisado)
- ✅ **Base imponible**: Ingresos - gastos - amortizaciones
- ✅ **Cuota íntegra**: Cálculo automático al 19% (configurable)
- ✅ **Prorrateo**: Vivienda/garaje según valores catastrales

### KPIs y Análisis
- 📊 **ADR** (Average Daily Rate): Precio medio por noche
- 📊 **RevPAR**: Ingresos por día disponible
- 📊 **Tasa de Ocupación**: Porcentaje de días alquilados
- 📊 **ROI**: Bruto y neto sobre inversión
- 📊 **Presión Fiscal**: Impuestos sobre ingresos
- 📊 **Desglose de Gastos**: Por categoría y evolución temporal

### Importación/Exportación
- 📤 Importación masiva desde Excel/CSV
- 📥 Exportación de informes y resúmenes
- 📊 Gráficos interactivos con Plotly

## 🚀 Instalación y Configuración

### Requisitos Previos
- Python 3.11+
- Cuenta de Supabase (gratuita)
- Navegador web moderno

### Paso 1: Configurar Supabase

1. Crea una cuenta en [Supabase](https://supabase.com)
2. Crea un nuevo proyecto
3. Ve a **Settings** > **API**
4. Copia la **URL** y la **anon/public key**

### Paso 2: Ejecutar Migraciones SQL

⚠️ **IMPORTANTE**: Debes ejecutar los scripts en este orden exacto:

#### 2.1 Habilitar Extensiones (OBLIGATORIO PRIMERO)

En el **SQL Editor** de Supabase, ejecuta:

```sql
-- Enable UUID extension (REQUIRED for table creation)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
```

**Si omites este paso, la creación de tablas fallará con error:**
```
ERROR: function uuid_generate_v4() does not exist
```

#### 2.2 Crear Tablas

Ahora sí, ejecuta el script completo:

1. Abre el **SQL Editor** en tu proyecto de Supabase
2. Copia el contenido del archivo `attached_assets/fiscal-db-init_1762621418883.sql`
3. Ejecuta el script completo
4. Verifica que todas las tablas se crearon correctamente en **Table Editor**

📖 **Consulta `SETUP_DATABASE.md` para instrucciones detalladas y solución de problemas**

### Paso 3: Configurar Variables de Entorno

1. Crea un archivo `.env` en la raíz del proyecto:
```bash
cp .env.example .env
```

2. Edita `.env` con tus credenciales:
```env
SUPABASE_URL=https://tu-proyecto.supabase.co
SUPABASE_KEY=tu-clave-anon-aqui
```

### Paso 4: Instalar Dependencias

Las dependencias ya están instaladas en este entorno de Replit. Si ejecutas localmente:

```bash
pip install streamlit supabase pandas plotly openpyxl pydantic python-dotenv reportlab pillow
```

### Paso 5: Ejecutar la Aplicación

```bash
streamlit run app.py --server.port 5000
```

La aplicación estará disponible en `http://localhost:5000` (o en la URL de Replit).

## 📊 Estructura de Base de Datos

### Tablas Principales

#### `clientes`
- Información del cliente (NIF único, residencia UE, contacto)

#### `propiedades`
- Datos generales de la propiedad (dirección, fecha compra, costes adquisición)
- Relación con cliente

#### `unidades_catastrales`
- Referencias catastrales individuales (vivienda, garaje)
- Valores catastrales y porcentajes de amortización
- Soporte para múltiples unidades por propiedad

#### `ejercicios_fiscales`
- Gestión anual por propiedad
- Días de propiedad y días alquilados
- Totales de ingresos, gastos y cálculos fiscales

#### `ingresos`
- Registro de cada alquiler (check-in, check-out, importe)
- Prorrateo automático si hay vivienda + garaje

#### `gastos_directos`
- Gastos relacionados con la actividad (comisiones, limpieza, reparaciones)
- Clasificación por tipo

#### `gastos_fijos`
- Gastos que se prorratean por ocupación (IBI, comunidad, suministros)
- Cálculo automático de importe deducible

#### `amortizacion_muebles`
- Registro de muebles y equipamiento
- Amortización 10% anual durante 10 años

#### `ejercicios_kpis`
- Cache de KPIs calculados por ejercicio
- ADR, RevPAR, ROI, presión fiscal, etc.

## 🔧 Uso del Sistema

### 1. Crear Cliente
1. Ve a **Clientes** > **Nuevo Cliente**
2. Completa el formulario (NIF debe ser único)
3. Indica si es residente UE

### 2. Añadir Propiedad
1. Ve a **Propiedades** > **Nueva Propiedad**
2. Selecciona el cliente
3. Completa datos de adquisición y costes
4. Añade al menos una unidad catastral (vivienda o garaje)

### 3. Crear Ejercicio Fiscal
1. Ve a **Ejercicios Fiscales** > **Nuevo Ejercicio**
2. Selecciona la propiedad y el año
3. Indica días de propiedad y días alquilados

### 4. Registrar Ingresos
1. Ve a **Ingresos** > **Nuevo Ingreso**
2. Selecciona el ejercicio fiscal
3. Completa check-in, check-out e importe
4. El sistema calcula automáticamente el prorrateo si aplica

### 5. Registrar Gastos
1. Ve a **Gastos** > **Gastos Directos** o **Gastos Fijos**
2. Selecciona el ejercicio fiscal
3. Completa los datos del gasto
4. Los gastos fijos se prorratean automáticamente por ocupación

### 6. Ver Dashboard
1. Ve a **Dashboard**
2. Selecciona el ejercicio fiscal
3. Visualiza resumen, gráficos y cálculos fiscales

### 7. Analizar KPIs
1. Ve a **KPIs y Rentabilidad**
2. Analiza métricas avanzadas (ADR, RevPAR, ROI)
3. Compara años y propiedades

## 📈 Importación Masiva

### Importar Ingresos desde Excel

1. Prepara un archivo Excel con estas columnas:
   - Inquilino
   - Check-in (DD/MM/YYYY)
   - Check-out (DD/MM/YYYY)
   - Noches
   - Importe

2. Ve a **Ingresos** > **Importar Excel**
3. Selecciona el ejercicio fiscal
4. Carga el archivo
5. Mapea las columnas
6. Confirma la importación

## 🧮 Fórmulas Fiscales

### Amortización Inmueble
```
Amortización = Valor Amortizable × 3% × (Días Alquilados / Días Propiedad)
```

### Amortización Muebles
```
Amortización Anual = Importe × 10%
Amortización Ejercicio = Amortización Anual × (Días Alquilados / Días Propiedad)
```

### Gastos Fijos Deducibles
```
Importe Deducible = Importe Total × (Días Alquilados / Días Propiedad)
```

### Imputación de Renta
```
Días No Alquilados = Días Propiedad - Días Alquilados
Coeficiente = 1.1% si revisado, 2% si no revisado
Imputación = Valor Catastral × Coeficiente × (Días No Alquilados / 365) / Nº Titulares
```

### Base Imponible y Cuota
```
Base Imponible = Ingresos - Amortización Inmueble - Amortización Muebles - Gastos Directos - Gastos Fijos

Cuota Íntegra = Base Imponible × Tipo Impositivo (19% por defecto)
```

### KPIs
```
ADR = Ingresos Totales / Noches Vendidas
RevPAR = Ingresos Totales / Noches Disponibles
Ocupación = (Noches Vendidas / Noches Disponibles) × 100
ROI Bruto = (Ingresos / Inversión) × 100
ROI Neto = (Beneficio Neto / Inversión) × 100
Presión Fiscal = (Impuestos / Ingresos) × 100
```

## 🎨 Estructura del Proyecto

```
fiscal-manager/
├── app.py                      # Aplicación principal
├── .env                        # Variables de entorno (no incluido en git)
├── .env.example                # Plantilla de variables de entorno
├── README.md                   # Este archivo
├── requirements.txt            # Dependencias Python
├── utils/
│   ├── __init__.py
│   ├── db.py                   # Conexión Supabase
│   ├── calculations.py         # Cálculos fiscales
│   └── formatters.py           # Formateo de números y moneda
├── pages/
│   ├── __init__.py
│   ├── clientes.py             # Gestión de clientes
│   ├── propiedades.py          # Gestión de propiedades
│   ├── ejercicios_fiscales.py  # Gestión de ejercicios
│   ├── ingresos.py             # Registro de ingresos
│   ├── gastos.py               # Registro de gastos
│   ├── dashboard.py            # Dashboard fiscal
│   └── kpis.py                 # KPIs y rentabilidad
└── attached_assets/
    └── fiscal-db-init_1762621418883.sql  # Script SQL de migraciones
```

## 🔒 Seguridad

- **Row Level Security (RLS)**: Implementado en todas las tablas de Supabase
- **Autenticación**: Integración con Supabase Auth (opcional)
- **Variables de entorno**: Credenciales nunca expuestas en código
- **Validación de datos**: Validación en frontend y backend

## 🛠️ Soporte Técnico

### Problemas Comunes

**Error de conexión a Supabase:**
- Verifica que las variables SUPABASE_URL y SUPABASE_KEY sean correctas
- Asegúrate de que el archivo .env exista y tenga el formato correcto

**Las tablas no aparecen:**
- Ejecuta el script SQL completo en el SQL Editor de Supabase
- Verifica que todas las tablas se crearon en Table Editor

**Error al importar Excel:**
- Asegúrate de que el archivo tenga las columnas correctas
- Verifica que las fechas estén en formato DD/MM/YYYY o YYYY-MM-DD

## 📝 Licencia

Este proyecto está desarrollado para uso interno de asesores fiscales.

## 👨‍💻 Desarrollo

Desarrollado con:
- **Streamlit**: Framework de aplicaciones web
- **Supabase**: Backend y base de datos PostgreSQL
- **Plotly**: Visualización de datos
- **Pandas**: Manipulación de datos
- **Python**: Lenguaje de programación

---

**Versión:** 1.0.0  
**Última actualización:** Noviembre 2025
