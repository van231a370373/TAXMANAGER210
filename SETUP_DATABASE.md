# 🗄️ Database Setup Guide

## ⚠️ IMPORTANT: Execute in This Order

### Step 1: Enable Extensions (REQUIRED FIRST)

Go to Supabase SQL Editor and run:

```sql
-- Enable UUID extension (REQUIRED for table creation)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable other useful extensions
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- For text search
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- For indexing
```

**⚠️ WARNING:** If you skip this step, table creation will fail with:
```
ERROR: function uuid_generate_v4() does not exist
```

### Step 2: Create Tables

After enabling extensions, run the complete SQL script from:
`attached_assets/fiscal-db-init_1762621418883.sql`

### Step 3: Verify Tables

Check that all tables were created:

```sql
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
ORDER BY table_name;
```

You should see:
- amortizacion_muebles
- amortizaciones
- clientes
- documentos
- ejercicios_fiscales
- ejercicios_kpis
- gastos_directos
- gastos_fijos
- ingresos
- propiedades
- unidades_catastrales

### Step 4: Test Connection

In your application, the connection will be tested automatically on startup.

## Alternative: Run from Command Line

If you prefer using psql:

```bash
# Enable extensions
psql $DATABASE_URL -f migrations/00_enable_extensions.sql

# Create tables
psql $DATABASE_URL -f attached_assets/fiscal-db-init_1762621418883.sql
```

## Troubleshooting

### Error: uuid_generate_v4() does not exist
**Solution:** Run Step 1 first to enable uuid-ossp extension

### Error: relation "propiedades" does not exist
**Solution:** The foreign key constraints require tables to be created in order. Run the complete script.

### Error: permission denied
**Solution:** Make sure you're using the service_role key or have proper permissions in Supabase

## RLS (Row Level Security)

The script automatically enables RLS on all tables. For development, you may want to disable it:

```sql
-- Disable RLS for all tables (DEVELOPMENT ONLY)
ALTER TABLE clientes DISABLE ROW LEVEL SECURITY;
ALTER TABLE propiedades DISABLE ROW LEVEL SECURITY;
ALTER TABLE unidades_catastrales DISABLE ROW LEVEL SECURITY;
ALTER TABLE ejercicios_fiscales DISABLE ROW LEVEL SECURITY;
ALTER TABLE ingresos DISABLE ROW LEVEL SECURITY;
ALTER TABLE gastos_directos DISABLE ROW LEVEL SECURITY;
ALTER TABLE gastos_fijos DISABLE ROW LEVEL SECURITY;
ALTER TABLE amortizacion_muebles DISABLE ROW LEVEL SECURITY;
ALTER TABLE amortizaciones DISABLE ROW LEVEL SECURITY;
ALTER TABLE ejercicios_kpis DISABLE ROW LEVEL SECURITY;
ALTER TABLE documentos DISABLE ROW LEVEL SECURITY;
```

**⚠️ IMPORTANT:** Only disable RLS in development. Always keep it enabled in production!
