-- Agregar columna valor_catastral_construccion a unidades_catastrales
ALTER TABLE unidades_catastrales 
ADD COLUMN IF NOT EXISTS valor_catastral_construccion NUMERIC(12,2);

-- Actualizar las unidades existentes con el valor de construcción
-- Vivienda: 105,000€ construcción (70% del valor catastral de 150,000€)
UPDATE unidades_catastrales 
SET valor_catastral_construccion = 105000.00
WHERE ref_catastral = '1234567VK1234N0001TW';

-- Garaje: 21,000€ construcción (70% del valor catastral de 30,000€)
UPDATE unidades_catastrales 
SET valor_catastral_construccion = 21000.00
WHERE ref_catastral = '1234567VK1234N0002AB';

SELECT 'Columna y valores actualizados correctamente' AS resultado;
