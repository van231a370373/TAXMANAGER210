-- ============================================
-- DATOS DE PRUEBA FISCAL MANAGER
-- Cliente con vivienda + garaje, año 2024
-- ============================================

-- 1. CLIENTE
INSERT INTO clientes (nombre, nif, email, telefono, pais_residencia, residente_ue)
VALUES (
  'María García López',
  '12345678Z',
  'maria.garcia@email.com',
  '+34 655 123 456',
  'España',
  true
);

-- 2. PROPIEDAD (299.000€, comprada sep 2023)
INSERT INTO propiedades (
  cliente_id,
  direccion,
  fecha_compra,
  precio_compra,
  num_titulares,
  coste_notario,
  coste_registro,
  coste_ajd_itp,
  coste_gestoria
)
SELECT 
  id,
  'Calle del Mar 45, 3º B, Málaga',
  '2023-09-15',
  299000.00,
  1,
  1200.00,
  450.00,
  26910.00,
  600.00
FROM clientes WHERE nif = '12345678Z';

-- 3. UNIDADES CATASTRALES (Vivienda + Garaje separados)
-- Vivienda: 150.000€ valor catastral
INSERT INTO unidades_catastrales (
  propiedad_id,
  ref_catastral,
  tipo,
  valor_catastral,
  valor_catastral_revisado,
  porcentaje_amortizable,
  precio_compra_unitario
)
SELECT 
  p.id,
  '1234567VK1234N0001TW',
  'vivienda',
  150000.00,
  true,
  0.7000,
  250000.00
FROM propiedades p
JOIN clientes c ON p.cliente_id = c.id
WHERE c.nif = '12345678Z';

-- Garaje: 30.000€ valor catastral
INSERT INTO unidades_catastrales (
  propiedad_id,
  ref_catastral,
  tipo,
  valor_catastral,
  valor_catastral_revisado,
  porcentaje_amortizable,
  precio_compra_unitario
)
SELECT 
  p.id,
  '1234567VK1234N0002AB',
  'garaje',
  30000.00,
  true,
  0.3000,
  49000.00
FROM propiedades p
JOIN clientes c ON p.cliente_id = c.id
WHERE c.nif = '12345678Z';

-- 4. EJERCICIO FISCAL 2024 (243 días alquilados de 365)
INSERT INTO ejercicios_fiscales (
  propiedad_id,
  ejercicio,
  dias_propiedad,
  dias_alquilados
)
SELECT 
  p.id,
  2024,
  365,
  243
FROM propiedades p
JOIN clientes c ON p.cliente_id = c.id
WHERE c.nif = '12345678Z';

-- 5. INGRESOS (Total: 22.300€)
-- Temporada Alta (julio-agosto): 12 reservas × 850€/semana
INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT 
  p.id,
  ef.id,
  '2024-01-15',
  'Familia Johnson',
  '2024-01-15',
  '2024-01-22',
  7,
  600.00
FROM propiedades p
JOIN clientes c ON p.cliente_id = c.id
JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-02-10', 'Lars Schmidt', '2024-02-10', '2024-02-17', 7, 650.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-03-05', 'Sophie Martin', '2024-03-05', '2024-03-12', 7, 700.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-04-12', 'David Brown', '2024-04-12', '2024-04-26', 14, 1400.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-05-08', 'Anna Müller', '2024-05-08', '2024-05-15', 7, 750.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-06-01', 'Pierre Dubois', '2024-06-01', '2024-06-08', 7, 800.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- Temporada ALTA (julio-agosto)
INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-07-06', 'Marco Rossi', '2024-07-06', '2024-07-13', 7, 1050.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-07-15', 'Emma Wilson', '2024-07-15', '2024-07-29', 14, 2200.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-08-01', 'Hans Weber', '2024-08-01', '2024-08-15', 14, 2400.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-08-17', 'Claire Dupont', '2024-08-17', '2024-08-31', 14, 2300.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- Temporada media/baja (sept-dic)
INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-09-10', 'Oliver Taylor', '2024-09-10', '2024-09-24', 14, 1400.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-10-05', 'Luca Bianchi', '2024-10-05', '2024-10-19', 14, 1300.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-11-02', 'Isabella García', '2024-11-02', '2024-11-09', 7, 650.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO ingresos (propiedad_id, ejercicio_fiscal_id, fecha, inquilino, check_in, check_out, noches, importe)
SELECT p.id, ef.id, '2024-12-20', 'Thomas Anderson', '2024-12-20', '2024-12-27', 7, 800.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- 6. GASTOS DIRECTOS
-- Comisiones intermediación (15% de cada reserva)
INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-01-31', 'Comisión Airbnb - Enero', 90.00, 'Comisión'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-02-28', 'Comisión Airbnb - Febrero', 97.50, 'Comisión'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-07-31', 'Comisión Airbnb - Julio-Agosto', 855.00, 'Comisión'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-12-31', 'Comisión Airbnb - Sep-Dic', 577.50, 'Comisión'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- Limpieza
INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-12-31', 'Servicio limpieza (14 cambios × 45€)', 630.00, 'Limpieza'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- Reparaciones
INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-03-15', 'Reparación lavadora', 180.00, 'Reparación'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_directos (propiedad_id, ejercicio_fiscal_id, fecha, concepto, importe, clasificacion)
SELECT p.id, ef.id, '2024-06-20', 'Fontanero - fuga grifo', 95.00, 'Reparación'
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

-- 7. GASTOS FIJOS (prorrateados por ocupación 243/365 = 66.58%)
INSERT INTO gastos_fijos (propiedad_id, ejercicio_fiscal_id, fecha, tipo, importe_total, importe_deducible)
SELECT p.id, ef.id, '2024-12-31', 'IBI', 850.00, 566.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_fijos (propiedad_id, ejercicio_fiscal_id, fecha, tipo, importe_total, importe_deducible)
SELECT p.id, ef.id, '2024-12-31', 'Comunidad', 1200.00, 799.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_fijos (propiedad_id, ejercicio_fiscal_id, fecha, tipo, importe_total, importe_deducible)
SELECT p.id, ef.id, '2024-12-31', 'Luz', 720.00, 479.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_fijos (propiedad_id, ejercicio_fiscal_id, fecha, tipo, importe_total, importe_deducible)
SELECT p.id, ef.id, '2024-12-31', 'Internet', 480.00, 320.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

INSERT INTO gastos_fijos (propiedad_id, ejercicio_fiscal_id, fecha, tipo, importe_total, importe_deducible)
SELECT p.id, ef.id, '2024-12-31', 'Seguro hogar', 380.00, 253.00
FROM propiedades p JOIN clientes c ON p.cliente_id = c.id JOIN ejercicios_fiscales ef ON ef.propiedad_id = p.id
WHERE c.nif = '12345678Z' AND ef.ejercicio = 2024;

SELECT 'Datos de prueba cargados correctamente' AS resultado;
