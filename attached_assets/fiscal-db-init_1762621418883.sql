-- ======================================================================
-- FISCAL MANAGER - SCHEMA COMPLETO SUPABASE
-- Gestión fiscal alquileres turísticos con KPIs y amortización avanzada
-- ======================================================================

-- 1. TABLA: CLIENTES
-- =====================================================
CREATE TABLE IF NOT EXISTS clientes (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  nombre TEXT NOT NULL,
  nif TEXT UNIQUE NOT NULL,
  email TEXT,
  telefono TEXT,
  pais_residencia TEXT,
  residente_ue BOOLEAN NOT NULL DEFAULT false,
  fecha_alta TIMESTAMP DEFAULT NOW(),
  user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Índices
CREATE INDEX IF NOT EXISTS idx_clientes_nif ON clientes(nif);
CREATE INDEX IF NOT EXISTS idx_clientes_user_id ON clientes(user_id);

-- RLS (Row Level Security)
ALTER TABLE clientes ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Clientes solo para propietario" ON clientes
  USING (auth.uid() = user_id) WITH CHECK (auth.uid() = user_id);

-- 3. TABLA: PROPIEDADES
-- =====================================================
-- Agrupador de unidades catastrales (puede ser 1 o 2)
CREATE TABLE IF NOT EXISTS propiedades (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  cliente_id UUID NOT NULL REFERENCES clientes(id) ON DELETE CASCADE,
  
  direccion TEXT NOT NULL,
  
  -- Datos de adquisición generales
  fecha_compra DATE NOT NULL,
  precio_compra NUMERIC(12,2) NOT NULL, -- Suma si hay prorrateo
  num_titulares INTEGER NOT NULL DEFAULT 1,
  
  -- Costes de adquisición (si aplica a toda la propiedad)
  coste_notario NUMERIC(10,2) DEFAULT 0,
  coste_registro NUMERIC(10,2) DEFAULT 0,
  coste_ajd_itp NUMERIC(10,2),
  coste_gestoria NUMERIC(10,2) DEFAULT 0,
  coste_intermediarios NUMERIC(10,2) DEFAULT 0,
  coste_tasacion NUMERIC(10,2) DEFAULT 0,
  
  -- Hipoteca
  tiene_hipoteca BOOLEAN DEFAULT false,
  importe_hipoteca NUMERIC(12,2),
  comision_apertura NUMERIC(10,2),
  comision_cheque NUMERIC(10,2),
  coste_seguros_hipoteca NUMERIC(10,2),
  
  -- Control
  activa BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_propiedades_cliente ON propiedades(cliente_id);

ALTER TABLE propiedades ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Propiedades solo propietario" ON propiedades
  USING (
    cliente_id IN (
      SELECT id FROM clientes WHERE user_id = auth.uid()
    )
  );

-- 2. TABLA: UNIDADES_CATASTRALES
-- =====================================================
-- Cada referencia catastral es una unidad independiente
-- Puede haber 1 o 2 por propiedad (vivienda, garaje)
CREATE TABLE IF NOT EXISTS unidades_catastrales (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  
  ref_catastral TEXT NOT NULL UNIQUE,
  tipo TEXT NOT NULL CHECK (tipo IN ('vivienda', 'garaje')),
  descripcion TEXT,
  
  -- Valores catastrales
  valor_catastral NUMERIC(12,2) NOT NULL,
  valor_catastral_construccion NUMERIC(12,2),
  valor_catastral_suelo NUMERIC(12,2),
  valor_catastral_revisado BOOLEAN DEFAULT false, -- Crucial para imputación
  porcentaje_amortizable NUMERIC(5,4), -- 0.3376 = 33.76%
  
  -- De adquisición capitalizables a esta unidad
  precio_compra_unitario NUMERIC(12,2),
  coste_notario_unitario NUMERIC(10,2) DEFAULT 0,
  coste_registro_unitario NUMERIC(10,2) DEFAULT 0,
  coste_ajd_itp_unitario NUMERIC(10,2) DEFAULT 0,
  coste_gestoria_unitario NUMERIC(10,2) DEFAULT 0,
  coste_intermediarios_unitario NUMERIC(10,2) DEFAULT 0,
  coste_tasacion_unitario NUMERIC(10,2) DEFAULT 0,
  
  coste_adquisicion_total NUMERIC(12,2) GENERATED ALWAYS AS (
    COALESCE(precio_compra_unitario, 0) +
    COALESCE(coste_notario_unitario, 0) +
    COALESCE(coste_registro_unitario, 0) +
    COALESCE(coste_ajd_itp_unitario, 0) +
    COALESCE(coste_gestoria_unitario, 0) +
    COALESCE(coste_intermediarios_unitario, 0) +
    COALESCE(coste_tasacion_unitario, 0)
  ) STORED,
  
  valor_amortizable NUMERIC(12,2) GENERATED ALWAYS AS (
    (COALESCE(precio_compra_unitario, 0) +
     COALESCE(coste_notario_unitario, 0) +
     COALESCE(coste_registro_unitario, 0) +
     COALESCE(coste_ajd_itp_unitario, 0) +
     COALESCE(coste_gestoria_unitario, 0) +
     COALESCE(coste_intermediarios_unitario, 0) +
     COALESCE(coste_tasacion_unitario, 0)) *
    COALESCE(porcentaje_amortizable, 0)
  ) STORED,
  
  activa BOOLEAN DEFAULT true,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_unidades_propiedad ON unidades_catastrales(propiedad_id);
CREATE INDEX IF NOT EXISTS idx_unidades_ref_catastral ON unidades_catastrales(ref_catastral);

ALTER TABLE unidades_catastrales ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Unidades catastrales solo propietario" ON unidades_catastrales
  USING (
    propiedad_id IN (
      SELECT id FROM propiedades WHERE cliente_id IN (
        SELECT id FROM clientes WHERE user_id = auth.uid()
      )
    )
  );

-- 4. TABLA: AMORTIZACIONES
-- =====================================================
-- Una fila por unidad catastral + ejercicio
-- Si garaje y vivienda con referencias separadas: 2 filas/año
CREATE TABLE IF NOT EXISTS amortizaciones (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  unidad_catastral_id UUID NOT NULL REFERENCES unidades_catastrales(id) ON DELETE CASCADE,
  ejercicio INTEGER NOT NULL,
  
  -- Base de cálculo
  valor_amortizable NUMERIC(12,2) NOT NULL,
  porcentaje_amortizacion NUMERIC(5,4) DEFAULT 0.03, -- 3% anual
  dias_propiedad INTEGER NOT NULL,
  dias_alquilados INTEGER NOT NULL,
  
  -- Cálculo automático
  amortizacion NUMERIC(12,2) GENERATED ALWAYS AS (
    valor_amortizable * porcentaje_amortizacion * 
    (CASE WHEN dias_propiedad > 0 
     THEN dias_alquilados::NUMERIC / dias_propiedad 
     ELSE 0 END)
  ) STORED,
  
  UNIQUE(unidad_catastral_id, ejercicio),
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_amortizaciones_unidad ON amortizaciones(unidad_catastral_id);
CREATE INDEX IF NOT EXISTS idx_amortizaciones_ejercicio ON amortizaciones(ejercicio);

---

-- 5. TABLA: EJERCICIOS_FISCALES
-- =====================================================
-- Una por propiedad y año
CREATE TABLE IF NOT EXISTS ejercicios_fiscales (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  ejercicio INTEGER NOT NULL,
  
  -- Control temporal
  dias_propiedad INTEGER NOT NULL,
  dias_alquilados INTEGER NOT NULL,
  
  -- Ingresos y gastos
  ingresos NUMERIC(12,2) DEFAULT 0,
  gastos_directos NUMERIC(12,2) DEFAULT 0,
  gastos_fijos NUMERIC(12,2) DEFAULT 0,
  amortizacion_total NUMERIC(12,2) DEFAULT 0, -- Suma de todas las amortizaciones del año
  
  -- Imputación de renta (días no alquilados)
  imputacion_renta NUMERIC(12,2) DEFAULT 0,
  
  -- Resultados fiscales
  base_imponible NUMERIC(12,2),
  cuota NUMERIC(12,2),
  tipo_impositivo NUMERIC(5,4) DEFAULT 0.19,
  
  -- Control de cálculo
  calculated_at TIMESTAMP,
  UNIQUE(propiedad_id, ejercicio),
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ejercicios_propiedad ON ejercicios_fiscales(propiedad_id);
CREATE INDEX IF NOT EXISTS idx_ejercicios_ejercicio ON ejercicios_fiscales(ejercicio);

---

-- 6. TABLA: INGRESOS
-- =====================================================
CREATE TABLE IF NOT EXISTS ingresos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  unidad_catastral_id UUID REFERENCES unidades_catastrales(id) ON DELETE SET NULL,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  fecha DATE NOT NULL,
  inquilino TEXT,
  check_in DATE NOT NULL,
  check_out DATE NOT NULL,
  noches INTEGER NOT NULL,
  importe NUMERIC(10,2) NOT NULL,
  
  -- Prorrateo si aplica (se calcula en frontend/backend)
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ingresos_propiedad ON ingresos(propiedad_id);
CREATE INDEX IF NOT EXISTS idx_ingresos_ejercicio ON ingresos(ejercicio_fiscal_id);
CREATE INDEX IF NOT EXISTS idx_ingresos_fecha ON ingresos(fecha);

---

-- 7. TABLA: GASTOS_DIRECTOS
-- =====================================================
CREATE TABLE IF NOT EXISTS gastos_directos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  unidad_catastral_id UUID REFERENCES unidades_catastrales(id) ON DELETE SET NULL,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  fecha DATE NOT NULL,
  concepto TEXT NOT NULL,
  numero_factura TEXT,
  importe NUMERIC(10,2) NOT NULL,
  clasificacion TEXT, -- "Comisión", "Limpieza", "Reparación", "Mantenimiento", etc.
  
  -- Prorrateo si aplica
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  documento_url TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gastos_directos_propiedad ON gastos_directos(propiedad_id);
CREATE INDEX IF NOT EXISTS idx_gastos_directos_clasificacion ON gastos_directos(clasificacion);
CREATE INDEX IF NOT EXISTS idx_gastos_directos_fecha ON gastos_directos(fecha);

---

-- 8. TABLA: GASTOS_FIJOS
-- =====================================================
-- Gastos que se prorratean por % de ocupación
CREATE TABLE IF NOT EXISTS gastos_fijos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  unidad_catastral_id UUID REFERENCES unidades_catastrales(id) ON DELETE SET NULL,
  ejercicio_fiscal_id UUID REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  fecha DATE NOT NULL,
  tipo TEXT NOT NULL, -- "Internet", "Comunidad", "Luz", "IBI", "Basura", "Agua", "Gas", "Seguro"
  importe_total NUMERIC(10,2) NOT NULL,
  
  -- Se calcula: importe_total * (dias_alquilados / dias_propiedad)
  importe_deducible NUMERIC(10,2),
  
  -- Prorrateo si aplica
  importe_vivienda NUMERIC(10,2),
  importe_garaje NUMERIC(10,2),
  
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gastos_fijos_propiedad ON gastos_fijos(propiedad_id);
CREATE INDEX IF NOT EXISTS idx_gastos_fijos_tipo ON gastos_fijos(tipo);

---

-- 9. TABLA: AMORTIZACION_MUEBLES
-- =====================================================
CREATE TABLE IF NOT EXISTS amortizacion_muebles (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  unidad_catastral_id UUID REFERENCES unidades_catastrales(id),
  
  fecha_compra DATE NOT NULL,
  concepto TEXT NOT NULL,
  importe NUMERIC(10,2) NOT NULL,
  porcentaje_anual NUMERIC(5,4) DEFAULT 0.10, -- 10% por defecto
  
  -- Amortización por ejercicio (se generan automáticamente)
  ejercicio_2022 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2023 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2024 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2025 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2026 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2027 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2028 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2029 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2030 NUMERIC(10,2) DEFAULT 0,
  ejercicio_2031 NUMERIC(10,2) DEFAULT 0,
  
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_amortizacion_muebles_propiedad ON amortizacion_muebles(propiedad_id);

---

-- 10. TABLA: EJERCICIOS_KPIS
-- =====================================================
-- Cache de KPIs calculados (se actualiza después de cálculos)
CREATE TABLE IF NOT EXISTS ejercicios_kpis (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  ejercicio_fiscal_id UUID UNIQUE NOT NULL REFERENCES ejercicios_fiscales(id) ON DELETE CASCADE,
  
  -- Control
  propiedad_id UUID NOT NULL REFERENCES propiedades(id) ON DELETE CASCADE,
  
  -- Ocupación
  noches_totales INTEGER NOT NULL,
  noches_vendidas INTEGER NOT NULL,
  porcentaje_ocupacion NUMERIC(5,4) GENERATED ALWAYS AS (
    CASE WHEN noches_totales > 0 
    THEN noches_vendidas::NUMERIC / noches_totales 
    ELSE 0 END
  ) STORED,
  
  -- Revenue metrics
  ingresos_totales NUMERIC(12,2) NOT NULL,
  adr NUMERIC(10,2) GENERATED ALWAYS AS (
    CASE WHEN noches_vendidas > 0 
    THEN ingresos_totales / noches_vendidas 
    ELSE 0 END
  ) STORED,
  
  revpar NUMERIC(10,2) GENERATED ALWAYS AS (
    CASE WHEN noches_totales > 0 
    THEN ingresos_totales / noches_totales 
    ELSE 0 END
  ) STORED,
  
  -- Gastos
  gastos_totales NUMERIC(12,2) NOT NULL,
  gasto_por_noche NUMERIC(10,2) GENERATED ALWAYS AS (
    CASE WHEN noches_vendidas > 0 
    THEN gastos_totales / noches_vendidas 
    ELSE 0 END
  ) STORED,
  
  -- Rentabilidad
  beneficio_neto NUMERIC(12,2) GENERATED ALWAYS AS (
    ingresos_totales - gastos_totales
  ) STORED,
  
  margen_neto NUMERIC(6,3) GENERATED ALWAYS AS (
    CASE WHEN ingresos_totales > 0 
    THEN (ingresos_totales - gastos_totales) / ingresos_totales * 100
    ELSE 0 END
  ) STORED,
  
  -- ROI (asumiendo inversión = precio_compra + costes)
  inversion_total NUMERIC(12,2) NOT NULL,
  roi_anual NUMERIC(6,3) GENERATED ALWAYS AS (
    CASE WHEN inversion_total > 0 
    THEN (ingresos_totales - gastos_totales) / inversion_total * 100
    ELSE 0 END
  ) STORED,
  
  -- Fiscalidad
  base_imponible NUMERIC(12,2) NOT NULL,
  cuota NUMERIC(12,2) NOT NULL,
  presion_fiscal NUMERIC(6,3) GENERATED ALWAYS AS (
    CASE WHEN ingresos_totales > 0 
    THEN cuota / ingresos_totales * 100
    ELSE 0 END
  ) STORED,
  
  -- Desglose de gastos (para gráficos)
  gasto_comisiones NUMERIC(12,2) DEFAULT 0,
  gasto_limpieza NUMERIC(12,2) DEFAULT 0,
  gasto_mantenimiento NUMERIC(12,2) DEFAULT 0,
  gasto_servicios NUMERIC(12,2) DEFAULT 0,
  gasto_otros NUMERIC(12,2) DEFAULT 0,
  
  updated_at TIMESTAMP DEFAULT NOW(),
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ejercicios_kpis_propiedad ON ejercicios_kpis(propiedad_id);

---

-- 11. TABLA: DOCUMENTOS
-- =====================================================
CREATE TABLE IF NOT EXISTS documentos (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  cliente_id UUID REFERENCES clientes(id) ON DELETE CASCADE,
  propiedad_id UUID REFERENCES propiedades(id) ON DELETE CASCADE,
  unidad_catastral_id UUID REFERENCES unidades_catastrales(id) ON DELETE CASCADE,
  
  nombre TEXT NOT NULL,
  tipo TEXT, -- "Escritura", "Factura", "Modelo210", "Contrato", etc.
  url_storage TEXT NOT NULL, -- path Supabase Storage
  tamaño_bytes BIGINT,
  mime_type TEXT,
  
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_documentos_cliente ON documentos(cliente_id);
CREATE INDEX IF NOT EXISTS idx_documentos_propiedad ON documentos(propiedad_id);

---

-- FUNCIONES SQL HELPER
-- =====================================================

-- Función: Calcular imputación de renta
CREATE OR REPLACE FUNCTION calcular_imputacion_renta(
  p_valor_catastral_revisado BOOLEAN,
  p_valor_catastral NUMERIC,
  p_dias_propiedad INTEGER,
  p_dias_alquilados INTEGER,
  p_num_titulares INTEGER DEFAULT 1
)
RETURNS NUMERIC AS $$
DECLARE
  v_dias_no_alquilados INTEGER;
  v_porcentaje_imputacion NUMERIC;
  v_imputacion_total NUMERIC;
BEGIN
  -- Días no alquilados
  v_dias_no_alquilados := p_dias_propiedad - p_dias_alquilados;
  
  IF v_dias_no_alquilados <= 0 THEN
    RETURN 0;
  END IF;
  
  -- % según si está revisado o no
  IF p_valor_catastral_revisado THEN
    v_porcentaje_imputacion := 0.011; -- 1.1%
  ELSE
    v_porcentaje_imputacion := 0.02; -- 2%
  END IF;
  
  -- Fórmula: Valor catastral × % × (Días no alquilados / 365)
  v_imputacion_total := p_valor_catastral * v_porcentaje_imputacion * 
                        (v_dias_no_alquilados::NUMERIC / 365.0);
  
  -- Por titular
  RETURN v_imputacion_total / p_num_titulares;
END;
$$ LANGUAGE plpgsql;

---

-- Función: Calcular KPIs del ejercicio
CREATE OR REPLACE FUNCTION actualizar_kpis_ejercicio(
  p_ejercicio_fiscal_id UUID
)
RETURNS void AS $$
DECLARE
  v_ingresos NUMERIC;
  v_gastos NUMERIC;
  v_inversion NUMERIC;
  v_noches_vendidas INTEGER;
  v_noches_totales INTEGER;
BEGIN
  -- Obtener datos del ejercicio fiscal
  SELECT 
    COALESCE(ef.ingresos, 0),
    COALESCE(ef.gastos_directos, 0) + COALESCE(ef.gastos_fijos, 0) + COALESCE(ef.amortizacion_total, 0),
    ef.dias_alquilados,
    ef.dias_propiedad,
    (SELECT SUM(COALESCE(precio_compra, 0)) 
     FROM propiedades WHERE id = ef.propiedad_id) +
    (SELECT SUM(COALESCE(coste_adquisicion_total, 0)) 
     FROM unidades_catastrales WHERE propiedad_id = ef.propiedad_id)
  INTO v_ingresos, v_gastos, v_noches_vendidas, v_noches_totales, v_inversion;
  
  -- Actualizar KPIs
  UPDATE ejercicios_kpis
  SET 
    ingresos_totales = v_ingresos,
    gastos_totales = v_gastos,
    noches_vendidas = v_noches_vendidas,
    noches_totales = v_noches_totales,
    inversion_total = COALESCE(v_inversion, 0),
    updated_at = NOW()
  WHERE ejercicio_fiscal_id = p_ejercicio_fiscal_id;
END;
$$ LANGUAGE plpgsql;

---

-- Función: Prorrateo automático (vivienda/garaje)
CREATE OR REPLACE FUNCTION calcular_prorrateo(
  p_propiedad_id UUID,
  p_importe_total NUMERIC
)
RETURNS TABLE (importe_vivienda NUMERIC, importe_garaje NUMERIC) AS $$
DECLARE
  v_valor_vivienda NUMERIC;
  v_valor_garaje NUMERIC;
  v_total NUMERIC;
BEGIN
  -- Obtener valores catastrales por tipo
  SELECT 
    SUM(CASE WHEN tipo = 'vivienda' THEN valor_catastral ELSE 0 END),
    SUM(CASE WHEN tipo = 'garaje' THEN valor_catastral ELSE 0 END),
    SUM(valor_catastral)
  INTO v_valor_vivienda, v_valor_garaje, v_total
  FROM unidades_catastrales
  WHERE propiedad_id = p_propiedad_id AND activa = true;
  
  IF v_total = 0 THEN
    RETURN QUERY SELECT p_importe_total, 0::NUMERIC;
  ELSE
    RETURN QUERY SELECT 
      p_importe_total * (v_valor_vivienda / v_total),
      p_importe_total * (v_valor_garaje / v_total);
  END IF;
END;
$$ LANGUAGE plpgsql;

---

-- VISTAS ÚTILES
-- =====================================================

-- Vista: Resumen por ejercicio y propiedad
CREATE OR REPLACE VIEW v_resumen_ejercicios AS
SELECT 
  ef.id,
  ef.propiedad_id,
  p.cliente_id,
  c.nombre AS cliente_nombre,
  p.direccion,
  ef.ejercicio,
  ef.dias_propiedad,
  ef.dias_alquilados,
  ROUND(ef.dias_alquilados::NUMERIC / ef.dias_propiedad * 100, 2) AS porcentaje_ocupacion,
  ef.ingresos,
  ef.gastos_directos + ef.gastos_fijos AS gastos_totales,
  ef.amortizacion_total,
  ef.base_imponible,
  ef.cuota,
  ROUND(ef.cuota::NUMERIC / NULLIF(ef.ingresos, 0) * 100, 2) AS presion_fiscal_pct
FROM ejercicios_fiscales ef
JOIN propiedades p ON ef.propiedad_id = p.id
JOIN clientes c ON p.cliente_id = c.id;

---

-- Vista: KPIs principales por propiedad
CREATE OR REPLACE VIEW v_kpis_propiedades AS
SELECT 
  p.id,
  p.cliente_id,
  p.direccion,
  ef.ejercicio,
  ek.noches_vendidas,
  ek.noches_totales,
  ek.porcentaje_ocupacion,
  ek.adr,
  ek.revpar,
  ek.beneficio_neto,
  ek.margen_neto,
  ek.roi_anual,
  ek.presion_fiscal
FROM ejercicios_kpis ek
JOIN ejercicios_fiscales ef ON ek.ejercicio_fiscal_id = ef.id
JOIN propiedades p ON ef.propiedad_id = p.id;

---

-- Fin del script
-- ======================================================================