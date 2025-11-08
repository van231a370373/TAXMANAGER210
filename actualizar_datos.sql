-- Actualizar las unidades catastrales con el valor de construcción
-- Vivienda: 105,000€ construcción (70% del valor catastral de 150,000€)
UPDATE unidades_catastrales 
SET valor_catastral_construccion = 105000.00
WHERE ref_catastral = '1234567VK1234N0001TW';

-- Garaje: 21,000€ construcción (70% del valor catastral de 30,000€)
UPDATE unidades_catastrales 
SET valor_catastral_construccion = 21000.00
WHERE ref_catastral = '1234567VK1234N0002AB';

SELECT 'Valores de construcción actualizados correctamente' AS resultado;
