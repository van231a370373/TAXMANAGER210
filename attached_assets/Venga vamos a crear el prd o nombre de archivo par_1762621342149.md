<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Venga vamos a crear el prd o nombre de archivo para poder programar el software.

- Flujo: Cliente nuev. fila en pesaña cliente, creas propiedad, incluyes al crear la propiedad los datos necesarios apra tabla de amortizacion: precio de compra, notario, ajd o itp , fecha de compra, gestoria, intermediadios, hipoteca o no, comisiones, cheque, etc
- Por el momenot no hay acciones periodicas. valor catastral , valor catastral de la construaccion
- tengo que poder distinguir entre garaje y vivienda y si se alquilan jusntos garaje y vivienda hacer el prorrateo  del ingreso y gastos en funcion del valor catastral

2. Campos obligatorios dias alquilados, Residente ue o no, valor catastral revisado o no, valor catastral , valor catastral de la construaccion
o: un NIF no puede estar duplicado)
exporto, ingresos y gastos, resultados, informes de gastos en pdf o jpg

- tengo que poder pegar y pegar datos de excel , sea cargandolos o copypaste

4. quiero visualizarlo mejor, tratar bien el dato, ademas hay muchos numeros y no los iendifico bien
ahora adjunto el excel de una propiedad, si ves que no puedes leerlo me dices.

¡**Perfecto!** He analizado tu Excel y ya entiendo el flujo. Voy a crear el **PRD (Product Requirements Document)** completo para programar tu software fiscal de gestión de propiedades en alquiler.

***

# **PRD: SOFTWARE DE GESTIÓN FISCAL PARA ALQUILERES TURÍSTICOS**

## **Product Requirements Document v1.0**


***

## **1. RESUMEN EJECUTIVO**

**Objetivo:** Crear una Web App con Next.js + Supabase que digitalice y automatice la gestión fiscal de propiedades en alquiler turístico, replicando y mejorando la funcionalidad actual del Excel multipestaña.

**Usuario principal:** Asesor fiscal especializado en clientes no residentes con propiedades en España.

**Stack tecnológico:**

- Frontend: Next.js 14+ (App Router) + Tailwind CSS + shadcn/ui
- Backend/BD: Supabase (PostgreSQL + Auth + Storage)
- Gráficos: Recharts / Tremor
- Deploy: Vercel

***

## **2. ESTRUCTURA DE BASE DE DATOS (SUPABASE)**

### **2.1. Tabla: `clientes`**

```sql
CREATE TABLE clientes (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  nombre TEXT NOT NULL,
  nif TEXT UNIQUE NOT NULL,
  email TEXT,
  telefono TEXT,
  pais_residencia TEXT,
  residente_ue BOOLEAN NOT NULL DEFAULT false,
  fecha_alta TIMESTAMP DEFAULT NOW(),
  user_id UUID REFERENCES auth.users(id),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```


### **2.2. Tabla: `propiedades`**

```sql
CREATE TABLE propiedades (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  cliente_id UUID REFERENCES clientes(id) ON DELETE CASCADE,
  
  -- Identificación
  ref_catastral TEXT UNIQUE NOT NULL,
  direccion TEXT NOT NULL,
  tipo_inmueble TEXT CHECK (tipo_inmueble IN ('vivienda', 'garaje', 'vivienda_con_garaje')),
  
  -- Valores catastrales
  valor_catastral NUMERIC(12,2) NOT NULL,
  valor_catastral_construccion NUMERIC(12,2),
  valor_catastral_revisado BOOLEAN DEFAULT false,
  porcentaje_amortizable NUMERIC(5,4), -- ej: 0.3376 (33.76%)
  
  -- Datos de adquisición
  fecha_compra DATE NOT NULL,
  precio_compra NUMERIC(12,2) NOT NULL,
  
  -- Costes de adquisición (capitalizables)
  coste_notario NUMERIC(10,2) DEFAULT 0,
  coste_registro NUMERIC(10,2) DEFAULT 0,
  coste_ajd_itp NUMERIC(10,2) NOT NULL,
  coste_gestoria NUMERIC(10,2) DEFAULT 0,
  coste_intermediarios NUMERIC(10,2) DEFAULT 0,
  coste_tasacion NUMERIC(10,2) DEFAULT 0,
  
  -- Hipoteca
  tiene_hipoteca BOOLEAN DEFAULT false,
  importe_hipoteca NUMERIC(12,2),
  comision_apertura NUMERIC(10,2),
  comision_cheque NUMERIC(10,2),
  coste_seguros_hipoteca NUMERIC(10,2),
  
  -- Cálculos automáticos
  coste_adquisicion_total NUMERIC(12,2) GENERATED ALWAYS AS (
    precio_compra + 
    COALESCE(coste_notario, 0) + 
    COALESCE(coste_registro, 0) + 
    COALESCE(coste_ajd_itp, 0) + 
    COALESCE(coste_gestoria, 0) + 
    COALESCE(coste_intermediarios, 0) + 
    COALESCE(coste_tasacion, 0) +
    COALESCE(comision_apertura, 0) +
    COALESCE(comision_cheque, 0) +
    COALESCE(coste_seguros_hipoteca, 0)
  ) STORED,
  
  valor_amortizable NUMERIC(12,2) GENERATED ALWAYS AS (
    (precio_compra + 
    COALESCE(coste_notario, 0) + 
    COALESCE(coste_registro, 0) + 
    COALESCE(coste_ajd_itp, 0) + 
    COALESCE(coste_gestoria, 0) + 
    COALESCE(coste_intermediarios, 0) + 
    COALESCE(coste_tasacion, 0) +
    COALESCE(comision_apertura, 0) +
    COALESCE(comision_cheque, 0) +
    COALESCE(coste_seguros_hipoteca, 0)) * 
    COALESCE(porcentaje_amortizable, 0)
  ) STORED,
  
  -- Prorrateo (si vivienda + garaje)
  ref_catastral_garaje TEXT,
  valor_catastral_garaje NUMERIC(12,2),
  porcentaje_prorrateo_vivienda NUMERIC(5,4), -- calculado automáticamente
  
  activa BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```


### **2.3. Tabla: `ejercicios_fiscales`**

```sql
CREATE TABLE ejercicios_fiscales (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  ejercicio INTEGER NOT NULL, -- 2022, 2023, 2024...
  
  -- Control de días
  dias_propiedad INTEGER NOT NULL,
  dias_alquilados INTEGER NOT NULL,
  porcentaje_ocupacion NUMERIC(5,4) GENERATED ALWAYS AS (
    CASE WHEN dias_propiedad > 0 
    THEN CAST(dias_alquilados AS NUMERIC) / dias_propiedad 
    ELSE 0 END
  ) STORED,
  
  -- Ingresos
  ingresos_totales NUMERIC(12,2) DEFAULT 0,
  
  -- Gastos
  amortizacion_inmueble NUMERIC(12,2) DEFAULT 0,
  amortizacion_muebles NUMERIC(12,2) DEFAULT 0,
  gastos_directos NUMERIC(12,2) DEFAULT 0,
  gastos_fijos NUMERIC(12,2) DEFAULT 0,
  
  -- Cálculos fiscales
  base_imponible_titular NUMERIC(12,2),
  cuota_integra NUMERIC(12,2),
  tipo_impositivo NUMERIC(5,4) DEFAULT 0.19,
  imputacion_renta NUMERIC(12,2),
  cuota_asesoria NUMERIC(10,2),
  
  -- Prorrateo (si aplica)
  ingresos_vivienda NUMERIC(12,2),
  ingresos_garaje NUMERIC(12,2),
  gastos_vivienda NUMERIC(12,2),
  gastos_garaje NUMERIC(12,2),
  
  UNIQUE(propiedad_id, ejercicio),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```


### **2.4. Tabla: `ingresos`**

```sql
CREATE TABLE ingresos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  inquilino TEXT NOT NULL,
  check_in DATE NOT NULL,
  check_out DATE NOT NULL,
  noches INTEGER NOT NULL,
  importe NUMERIC(10,2) NOT NULL,
  
  -- Prorrateo automático si aplica
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  created_at TIMESTAMP DEFAULT NOW()
);
```


### **2.5. Tabla: `gastos_directos`**

```sql
CREATE TABLE gastos_directos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  fecha DATE NOT NULL,
  concepto TEXT NOT NULL,
  numero_factura TEXT,
  importe NUMERIC(10,2) NOT NULL,
  clasificacion TEXT, -- "Comisión alquiler", "Limpieza", "Reparación", etc.
  
  -- Prorrateo si aplica
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  documento_url TEXT, -- Link a Supabase Storage
  created_at TIMESTAMP DEFAULT NOW()
);
```


### **2.6. Tabla: `gastos_fijos`**

```sql
CREATE TABLE gastos_fijos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  fecha DATE NOT NULL,
  tipo TEXT NOT NULL, -- "Internet", "Comunidad", "Luz", "IBI", "Basura"
  importe_total NUMERIC(10,2) NOT NULL,
  importe_deducible NUMERIC(10,2), -- Calculado con % ocupación
  
  -- Prorrateo si aplica
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  created_at TIMESTAMP DEFAULT NOW()
);
```


### **2.7. Tabla: `amortizacion_muebles`**

```sql
CREATE TABLE amortizacion_muebles (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  
  fecha_compra DATE NOT NULL,
  concepto TEXT NOT NULL,
  importe NUMERIC(10,2) NOT NULL,
  clasificacion TEXT DEFAULT 'Amortizable 10%',
  deduccion_anual NUMERIC(10,2), -- importe * 0.1
  
  -- Años de amortización por ejercicio
  ejercicio_2022 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2023 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2024 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2025 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2026 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2027 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2028 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2029 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2030 NUMERIC(10,2) DEFAULT 0,
  
  created_at TIMESTAMP DEFAULT NOW()
);
```


### **2.8. Tabla: `documentos`**

```sql
CREATE TABLE documentos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  cliente_id UUID REFERENCES clientes(id) ON DELETE CASCADE,
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  
  nombre TEXT NOT NULL,
  tipo TEXT, -- "Escritura", "Factura", "Modelo 210", "Contrato", etc.
  url_storage TEXT NOT NULL, -- Supabase Storage URL
  tamaño_bytes BIGINT,
  mime_type TEXT,
  
  created_at TIMESTAMP DEFAULT NOW()
);
```


***

## **3. FUNCIONALIDADES PRINCIPALES**

### **3.1. Gestión de Clientes**

- ✅ Crear cliente (nombre, NIF único, email, país, residente UE sí/no)
- ✅ Listado de clientes con búsqueda por NIF/nombre
- ✅ Editar datos de cliente
- ✅ Ver historial de propiedades del cliente


### **3.2. Gestión de Propiedades**

- ✅ **Crear propiedad** con todos los datos:
    - Identificación: Ref. catastral, dirección, tipo (vivienda/garaje/ambos)
    - Valores catastrales: Total, construcción, revisado sí/no, % amortizable
    - Adquisición: Fecha, precio, notario, AJD/ITP, gestoría, intermediarios, tasación
    - Hipoteca: Sí/no, importe, comisiones, cheque, seguros
    - **Si tipo = "vivienda_con_garaje":** Ref. catastral garaje, valor catastral garaje → Cálculo automático de % prorrateo
- ✅ **Campos calculados automáticamente:**
    - Coste adquisición total
    - Valor amortizable
    - % prorrateo vivienda/garaje (si aplica)
- ✅ Validación: Ref. catastral única
- ✅ Listado de propiedades por cliente
- ✅ Editar/desactivar propiedad


### **3.3. Gestión de Ejercicios Fiscales**

- ✅ **Crear ejercicio fiscal** por propiedad + año:
    - Días propiedad (obligatorio)
    - Días alquilados (obligatorio)
    - % ocupación (calculado automáticamente)
- ✅ Dashboard del ejercicio:
    - Resumen: Ingresos, gastos, base imponible, cuota
    - Gráficos: Evolución mensual, distribución gastos, comparativa años
    - Exportar informe PDF/JPG


### **3.4. Registro de Ingresos**

- ✅ **Añadir ingreso** (inquilino, check-in, check-out, noches, importe)
- ✅ **Importación masiva:**
    - Copiar/pegar desde Excel
    - Subir archivo Excel/CSV
    - Parseo automático de columnas
- ✅ **Prorrateo automático** si propiedad = vivienda + garaje:
    - Importe vivienda = Importe total × % prorrateo vivienda
    - Importe garaje = Importe total × % prorrateo garaje
- ✅ Editar/eliminar ingresos
- ✅ Validación: Check-out > check-in, noches > 0


### **3.5. Registro de Gastos Directos**

- ✅ **Añadir gasto directo** (fecha, concepto, factura, importe, clasificación)
- ✅ **Importación masiva** (Excel/CSV/copiar-pegar)
- ✅ **Prorrateo automático** si aplica
- ✅ Subir documento adjunto (factura PDF/JPG) → Supabase Storage
- ✅ Listado con filtros (fecha, tipo, importe)


### **3.6. Registro de Gastos Fijos**

- ✅ **Añadir gasto fijo** (fecha, tipo, importe total)
- ✅ **Cálculo automático de importe deducible:**
    - Importe deducible = Importe total × % ocupación
- ✅ **Prorrateo automático** si aplica
- ✅ Importación masiva
- ✅ Tipos predefinidos: Internet, Comunidad, Luz, IBI, Basura, Agua, Gas


### **3.7. Amortización Inmueble**

- ✅ **Cálculo automático por ejercicio:**
    - Amortización anual = Valor amortizable × 3% × (Días alquilados / Días propiedad)
- ✅ Tabla histórica de amortización por año
- ✅ Exportar tabla a PDF/Excel


### **3.8. Amortización Muebles**

- ✅ **Añadir mueble/equipamiento** (fecha, concepto, importe)
- ✅ **Cálculo automático:**
    - Deducción anual = Importe × 10%
    - Amortización por ejercicio = Deducción anual × % ocupación
- ✅ Tabla de amortización multianual (10 años)
- ✅ Importación desde Excel


### **3.9. Dashboard de Resultados (Pantalla Principal)**

- ✅ **Por ejercicio fiscal, mostrar:**
    - Ingresos totales
    - Amortización inmueble
    - Amortización muebles
    - Gastos directos
    - Gastos fijos
    - **BASE IMPONIBLE** (calculada)
    - **CUOTA ÍNTEGRA (19%)** (calculada)
    - Comparativa con cuota asesoría
    - Diferencia
- ✅ **Si propiedad = vivienda + garaje:**
    - Columnas separadas: Vivienda / Garaje
    - Totales consolidados
- ✅ **Gráficos exportables (PNG/JPG):**
    - Evolución ingresos mensuales
    - Distribución de gastos (pie chart)
    - Comparativa ejercicios (bar chart)
    - Rentabilidad neta


### **3.10. Imputación de Renta (días sin alquilar)**

- ✅ **Cálculo automático si días alquilados < días propiedad:**
    - Días a disposición = Días propiedad - Días alquilados
    - Imputación = Valor catastral × 2% × (Días a disposición / 365)
    - Base imponible titular = Imputación / Nº titulares
    - Cuota íntegra = Base imponible titular × 19%


### **3.11. Exportación y Visualización**

- ✅ **Exportar dashboard completo a PDF/JPG** (botón "Descargar informe")
- ✅ **Exportar tablas individuales a Excel/CSV**
- ✅ **Copiar gráficos como imagen** (click derecho → guardar)
- ✅ **Visualización mejorada de números:**
    - Separadores de miles: `23.841,35 €`
    - Colores: Verde (ingresos), Rojo (gastos), Azul (resultados)
    - Resaltar negativos en rojo


### **3.12. Importación Masiva de Excel**

- ✅ **Subir archivo Excel completo** (como el adjunto)
- ✅ **Parser automático:**
    - Detectar pestañas: INGRESOS, GASTO DIRECTO, GASTO FIJO, AMORTIZACIÓN MUEBLES
    - Mapear columnas automáticamente
    - Validar datos antes de insertar
    - Preview antes de confirmar
- ✅ **Copy-paste directo desde Excel:**
    - Seleccionar celdas → Copiar → Pegar en tabla de la app
    - Parseo automático de formato

***

## **4. REGLAS DE NEGOCIO Y CÁLCULOS**

### **4.1. Prorrateo Vivienda + Garaje**

```
SI tipo_inmueble = 'vivienda_con_garaje' ENTONCES:
  
  Total valor catastral = Valor catastral vivienda + Valor catastral garaje
  
  % Prorrateo vivienda = Valor catastral vivienda / Total valor catastral
  % Prorrateo garaje = Valor catastral garaje / Total valor catastral
  
  PARA CADA ingreso:
    Importe vivienda = Importe total × % Prorrateo vivienda
    Importe garaje = Importe total × % Prorrateo garaje
  
  PARA CADA gasto:
    Gasto vivienda = Gasto total × % Prorrateo vivienda
    Gasto garaje = Gasto total × % Prorrateo garaje
```


### **4.2. Amortización Inmueble**

```
Valor amortizable = Coste adquisición total × % Amortizable

Amortización anual base = Valor amortizable × 3%

Amortización ejercicio = Amortización anual base × (Días alquilados / Días propiedad)
```


### **4.3. Amortización Muebles**

```
Deducción anual = Importe mueble × 10%

Amortización ejercicio = Deducción anual × % Ocupación
  donde % Ocupación = Días alquilados / Días propiedad
```


### **4.4. Gastos Fijos Deducibles**

```
Importe deducible = Importe total × % Ocupación
```


### **4.5. Base Imponible y Cuota**

```
Base imponible = Ingresos totales 
                 - Amortización inmueble
                 - Amortización muebles
                 - Gastos directos
                 - Gastos fijos deducibles

Cuota íntegra = Base imponible × Tipo impositivo (19% por defecto)
```


### **4.6. Imputación de Renta (días vacíos)**

```
SI Días alquilados < Días propiedad ENTONCES:
  
  Días a disposición = Días propiedad - Días alquilados
  
  Imputación total = Valor catastral × 2% × (Días a disposición / 365)
  
  Base imponible titular = Imputación total / Nº titulares
  
  Cuota imputación = Base imponible titular × 19%
```


***

## **5. INTERFAZ DE USUARIO (WIREFRAMES)**

### **5.1. Dashboard Principal**

```
┌─────────────────────────────────────────────────────────────┐
│  🏠 FISCAL MANAGER                    👤 Usuario    [⚙️]    │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  📊 RESUMEN 2023 - Miraflores 55                            │
│  ┌──────────────┬──────────────┬──────────────┐            │
│  │ Ingresos     │ Gastos       │ Base Imp.    │            │
│  │ 23.841,35 €  │ 12.393,93 €  │ 11.447,41 €  │            │
│  │ ▲ +15%       │ ▼ -8%        │ ▲ +22%       │            │
│  └──────────────┴──────────────┴──────────────┘            │
│                                                               │
│  📈 EVOLUCIÓN INGRESOS                                       │
│  [Gráfico línea temporal]                  [📥 Exportar PNG]│
│                                                               │
│  🏘️  PROPIEDADES ACTIVAS (3)                                │
│  ┌────────────────────────────────────────────────┐         │
│  │ 🏠 Miraflores 55  │ 242 días alq. │ 23.841 € │ ✏️ 🗑️  │
│  │ 🏠 Alcazaba 12    │ 180 días alq. │ 18.500 € │ ✏️ 🗑️  │
│  │ 🏠 Costa Sol 8    │ 156 días alq. │ 14.230 € │ ✏️ 🗑️  │
│  └────────────────────────────────────────────────┘         │
│                                                               │
│  [+ Nueva Propiedad]  [📤 Importar Excel]                   │
└─────────────────────────────────────────────────────────────┘
```


### **5.2. Vista Detalle de Propiedad**

```
┌─────────────────────────────────────────────────────────────┐
│  ← Volver   🏠 MIRAFLORES 55                      [✏️ Editar]│
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  📋 DATOS BÁSICOS                                            │
│  Ref. Catastral: 4764107UF7646S0017IB                       │
│  Dirección: Av Camarón de la Isla 2, Bl 1A, Es 4, Pl 01     │
│  Tipo: Vivienda + Garaje                                     │
│                                                               │
│  💰 VALORES FISCALES                                         │
│  Valor catastral: 75.763,75 €                                │
│  Valor construcción: 25.577,35 €                             │
│  % Amortizable: 33,76%                                       │
│                                                               │
│  🗓️  EJERCICIOS FISCALES                                     │
│  [^2024] [^2023] [^2022]                                        │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │  EJERCICIO 2023                     [📥 Exportar PDF]   ││
│  │                                                          ││
│  │  Días propiedad: 365  │  Días alquilados: 242          ││
│  │  % Ocupación: 66,30%                                    ││
│  │                                                          ││
│  │  RESULTADOS          │  VIVIENDA    │  GARAJE │  TOTAL ││
│  │  Ingresos            │  20.841 €    │  3.000 €│ 23.841││
│  │  Amortización inm.   │  -1.878 €    │  -270 € │ -2.148││
│  │  Amortización muebles│  -73 €       │  -11 €  │ -84   ││
│  │  Gastos directos     │  -6.358 €    │  -911 € │ -7.269││
│  │  Gastos fijos        │  -2.529 €    │  -363 € │ -2.892││
│  │  ────────────────────┼──────────────┼─────────┼───────││
│  │  BASE IMPONIBLE      │  10.003 €    │  1.445 €│ 11.448││
│  │  CUOTA (19%)         │  1.900 €     │  275 €  │ 2.175 ││
│  │                                                          ││
│  │  [Ver ingresos (37)] [Ver gastos (58)] [Ver docs (12)] ││
│  └─────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────┘
```


### **5.3. Formulario Crear Propiedad**

```
┌─────────────────────────────────────────────────────────────┐
│  NUEVA PROPIEDAD                                              │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  Cliente: [▼ Seleccionar cliente]                            │
│                                                               │
│  ── IDENTIFICACIÓN ──                                         │
│  Ref. Catastral*: [_____________________]                    │
│  Dirección*:      [_____________________]                    │
│  Tipo*: ( ) Vivienda  ( ) Garaje  (●) Vivienda + Garaje     │
│                                                               │
│  ── VALORES CATASTRALES ──                                   │
│  Valor catastral total*:       [_______] €                   │
│  Valor catastral construcción: [_______] €                   │
│  ☑ Valor catastral revisado                                  │
│  % Amortizable*:               [_______] %                   │
│                                                               │
│  [SI tipo = Vivienda + Garaje:]                              │
│  Ref. catastral garaje*:       [_______]                     │
│  Valor catastral garaje*:      [_______] €                   │
│  ➜ % Prorrateo vivienda: 85,34% (calculado)                 │
│                                                               │
│  ── ADQUISICIÓN ──                                            │
│  Fecha compra*:    [__/__/____]                              │
│  Precio compra*:   [_______] €                               │
│  Notario:          [_______] €                               │
│  Registro:         [_______] €                               │
│  AJD/ITP*:         [_______] €                               │
│  Gestoría:         [_______] €                               │
│  Intermediarios:   [_______] €                               │
│  Tasación:         [_______] €                               │
│                                                               │
│  ── HIPOTECA ──                                              │
│  ☑ Tiene hipoteca                                            │
│  Importe hipoteca:     [_______] €                           │
│  Comisión apertura:    [_______] €                           │
│  Comisión cheque:      [_______] €                           │
│  Seguros hipoteca:     [_______] €                           │
│                                                               │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━│
│  Coste adquisición total: 465.896,07 € (calculado)          │
│  Valor amortizable:       108.006,29 € (calculado)          │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━│
│                                                               │
│            [Cancelar]           [Crear Propiedad]            │
└─────────────────────────────────────────────────────────────┘
```


### **5.4. Importación Masiva de Ingresos**

```
┌─────────────────────────────────────────────────────────────┐
│  IMPORTAR INGRESOS - Ejercicio 2023                          │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  Método: ( ) Subir Excel  (●) Copiar y pegar                │
│                                                               │
│  ┌─────────────────────────────────────────────────────────┐│
│  │ Pega aquí los datos desde Excel:                        ││
│  │                                                          ││
│  │ [Área de texto grande]                                  ││
│  │                                                          ││
│  └─────────────────────────────────────────────────────────┘│
│                                                               │
│  [Analizar datos]                                            │
│                                                               │
│  PREVIEW (37 filas detectadas):                              │
│  ┌──────────────┬───────────┬───────────┬───────┬──────────┐│
│  │ Inquilino    │ Check-in  │ Check-out │Noches │ Importe  ││
│  ├──────────────┼───────────┼───────────┼───────┼──────────┤│
│  │ JESS NALU    │ 25/02/23  │ 04/03/23  │   7   │  367,47 €││
│  │ SUSANNE H.   │ 06/03/23  │ 09/03/23  │   3   │  156,01 €││
│  │ JACOB BECK   │ 10/03/23  │ 12/03/23  │   2   │  129,82 €││
│  │ ...          │ ...       │ ...       │  ...  │  ...     ││
│  └──────────────┴───────────┴───────────┴───────┴──────────┘│
│                                                               │
│  ✅ Datos válidos  │  Total: 23.841,35 €  │  242 noches     │
│                                                               │
│         [Cancelar]                      [Importar 37 filas]  │
└─────────────────────────────────────────────────────────────┘
```


***

## **6. MVP (Versión Mínima Viable)**

### **Funcionalidades prioritarias para versión 1.0:**

1. ✅ Crear cliente (nombre, NIF, residente UE)
2. ✅ Crear propiedad completa (con todos los costes de adquisición)
3. ✅ Crear ejercicio fiscal (año, días propiedad, días alquilados)
4. ✅ Importar ingresos (copy-paste desde Excel)
5. ✅ Importar gastos directos (copy-paste)
6. ✅ Importar gastos fijos (copy-paste)
7. ✅ Cálculo automático de amortización inmueble
8. ✅ Cálculo automático de resultados (base imponible + cuota)
9. ✅ Dashboard con gráficos exportables (PNG)
10. ✅ Prorrateo automático vivienda/garaje

### **Funcionalidades para versión 2.0:**

- Amortización de muebles
- Imputación de renta (días vacíos)
- Gestión de documentos (Supabase Storage)
- Exportación a PDF completo
- Multiusuario con permisos
- Alertas y recordatorios
- Comparativa multianual
- Integración con email (envío automático de informes)

***

## **7. ESTRUCTURA DE CARPETAS (Next.js)**

```
fiscal-manager/
├── app/
│   ├── (auth)/
│   │   ├── login/
│   │   └── register/
│   ├── (dashboard)/
│   │   ├── page.tsx              # Dashboard principal
│   │   ├── clientes/
│   │   │   ├── page.tsx          # Lista clientes
│   │   │   ├── nuevo/page.tsx    # Crear cliente
│   │   │   └── [id]/page.tsx     # Detalle cliente
│   │   ├── propiedades/
│   │   │   ├── page.tsx          # Lista propiedades
│   │   │   ├── nueva/page.tsx    # Crear propiedad
│   │   │   └── [id]/
│   │   │       ├── page.tsx      # Detalle propiedad
│   │   │       ├── ejercicio/[año]/page.tsx
│   │   │       ├── ingresos/page.tsx
│   │   │       ├── gastos/page.tsx
│   │   │       └── documentos/page.tsx
│   │   └── layout.tsx
│   ├── api/
│   │   ├── clientes/route.ts
│   │   ├── propiedades/route.ts
│   │   ├── ejercicios/route.ts
│   │   ├── ingresos/route.ts
│   │   ├── gastos/route.ts
│   │   └── calculos/route.ts
│   └── layout.tsx
├── components/
│   ├── ui/                       # shadcn/ui components
│   ├── forms/
│   │   ├── ClienteForm.tsx
│   │   ├── PropiedadForm.tsx
│   │   ├── EjercicioForm.tsx
│   │   └── ImportExcelForm.tsx
│   ├── charts/
│   │   ├── IngresosChart.tsx
│   │   ├── GastosChart.tsx
│   │   └── ResultadosChart.tsx
│   ├── tables/
│   │   ├── IngresosTable.tsx
│   │   ├── GastosTable.tsx
│   │   └── ResultadosTable.tsx
│   └── dashboard/
│       ├── StatCard.tsx
│       └── ResumenEjercicio.tsx
├── lib/
│   ├── supabase/
│   │   ├── client.ts
│   │   └── server.ts
│   ├── calculators/
│   │   ├── amortizacion.ts
│   │   ├── prorrateo.ts
│   │   ├── resultado-fiscal.ts
│   │   └── imputacion-renta.ts
│   ├── validators/
│   │   └── schemas.ts           # Zod schemas
│   └── utils.ts
├── types/
│   ├── cliente.ts
│   ├── propiedad.ts
│   ├── ejercicio.ts
│   └── database.ts
└── public/
    └── exports/                  # PDFs/JPGs exportados
```


***

## **8. EJEMPLOS DE CÁLCULOS (TESTS)**

### **Test 1: Propiedad sin prorrateo**

```typescript
// Entrada
const propiedad = {
  tipo: 'vivienda',
  valor_catastral: 75763.75,
  coste_adquisicion_total: 465896.07,
  porcentaje_amortizable: 0.3376
};

const ejercicio = {
  dias_propiedad: 365,
  dias_alquilados: 242,
  ingresos_totales: 23841.35
};

// Cálculos esperados
const valor_amortizable = 465896.07 * 0.3376 = 157238.38;
const amortizacion_anual = 157238.38 * 0.03 = 4717.15;
const amortizacion_ejercicio = 4717.15 * (242 / 365) = 3126.73;

// ❌ Tu Excel muestra: 2148.29 (verificar fórmula)
```


### **Test 2: Prorrateo vivienda + garaje**

```typescript
const propiedad = {
  tipo: 'vivienda_con_garaje',
  valor_catastral_vivienda: 64000,
  valor_catastral_garaje: 11763.75
};

// Cálculos
const total = 64000 + 11763.75 = 75763.75;
const pct_vivienda = 64000 / 75763.75 = 0.8447 (84.47%);
const pct_garaje = 11763.75 / 75763.75 = 0.1553 (15.53%);

// Aplicar a ingresos
const ingreso_total = 1000;
const ingreso_vivienda = 1000 * 0.8447 = 844.70;
const ingreso_garaje = 1000 * 0.1553 = 155.30;
```


***

## **9. PRÓXIMOS PASOS**

### **Fase 1: Setup (1 día)**

- [ ] Crear proyecto Next.js 14
- [ ] Configurar Supabase (crear proyecto, obtener keys)
- [ ] Instalar dependencias (Tailwind, shadcn/ui, Recharts, Zod)
- [ ] Configurar autenticación


### **Fase 2: Base de datos (1 día)**

- [ ] Ejecutar SQL para crear todas las tablas
- [ ] Configurar Row Level Security (RLS)
- [ ] Crear índices y constraints


### **Fase 3: Backend (2-3 días)**

- [ ] Implementar funciones de cálculo (lib/calculators)
- [ ] Crear API routes (CRUD básico)
- [ ] Implementar validaciones (Zod schemas)


### **Fase 4: Frontend (3-4 días)**

- [ ] Crear layout principal y navegación
- [ ] Formularios (Cliente, Propiedad, Ejercicio)
- [ ] Tablas de datos (Ingresos, Gastos)
- [ ] Dashboard con gráficos
- [ ] Importación Excel/CSV


### **Fase 5: Testing y refinamiento (2 días)**

- [ ] Tests de cálculos fiscales
- [ ] Validación con datos reales (tu Excel)
- [ ] Ajustes UX
- [ ] Exportación PDF/PNG


### **Fase 6: Deploy (1 día)**

- [ ] Deploy en Vercel
- [ ] Configurar dominio
- [ ] Backups automáticos Supabase

***

## **10. DECISIONES TÉCNICAS PENDIENTES**

1. **¿Número de titulares por propiedad?**
    - Actualmente veo "TITULARES: 2" en tu Excel
    - ¿Es siempre 2 o puede variar?
    - Añadir campo `num_titulares` a tabla `propiedades`?
2. **¿Cuota asesoría se registra manualmente?**
    - Ver campo "ASESORIA: 1498.54" en resultados
    - ¿Se añade después del cálculo automático?
3. **¿Necesitas multimoneda?**
    - Todo en EUR o también PLN?
4. **¿Los ejercicios fiscales se cierran?**
    - ¿Se bloquean para edición una vez presentados?
5. **¿Backup/export completo de datos?**
    - ¿Quieres poder descargar toda la BD a Excel?

***

**¿Te parece bien este PRD? ¿Ajustamos algo o empezamos con el código?** 🚀

Puedo entregarte:

- **A)** SQL completo para crear la base de datos en Supabase
- **B)** Código inicial del proyecto Next.js
- **C)** Implementación de los calculadores fiscales
- **D)** Todo lo anterior en un paquete listo para clonar

**¿Por dónde empezamos?**
<span style="display:none">[^1]</span>

<div align="center">⁂</div>

[^1]: INGRESOS-Y-GASTOS-MIRAFLORES-55-2022-2024.xlsx

