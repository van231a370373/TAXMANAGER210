# CLAUDE.md - AI Assistant Guide for TAXMANAGER210

## Project Overview

**TAXMANAGER210** is a production-ready fiscal management system for Spanish tourist rental properties, designed for fiscal advisors working with non-resident clients. Built with Python/Streamlit and Supabase (PostgreSQL), it handles complex Spanish tax calculations including property amortization, rent imputation, and comprehensive KPI tracking.

**Tech Stack:**
- **Frontend:** Streamlit (Python web framework)
- **Backend:** Supabase (PostgreSQL + REST API)
- **Data Processing:** Pandas, Plotly
- **Export:** openpyxl (Excel), reportlab (PDF)
- **Language:** Spanish (UI and database)

**Total Codebase:** ~2,868 lines of Python across 14 files

---

## Quick Start for AI Assistants

### Essential Files to Know

| File | Purpose | When to Modify |
|------|---------|----------------|
| `/home/user/TAXMANAGER210/app.py` | Main entry point, routing, global state | Adding new pages, changing navigation |
| `/home/user/TAXMANAGER210/utils/calculations.py` | Pure fiscal calculation functions | Changing tax formulas, adding new calculations |
| `/home/user/TAXMANAGER210/utils/db.py` | Database connection | Database configuration changes |
| `/home/user/TAXMANAGER210/utils/formatters.py` | Display formatting | Changing number/currency formats |
| `/home/user/TAXMANAGER210/pages/*.py` | Individual page modules | Feature modifications, UI changes |
| `/home/user/TAXMANAGER210/attached_assets/fiscal-db-init_1762621418883.sql` | Complete database schema | Understanding data model |

### Running the Application

```bash
# Ensure .env file exists with Supabase credentials
streamlit run app.py --server.port 5000
```

### Database Setup (CRITICAL ORDER)

```sql
-- MUST run first or table creation fails
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Then run the main schema
-- Execute fiscal-db-init_1762621418883.sql
```

---

## Architecture & Structure

### Directory Layout

```
TAXMANAGER210/
├── app.py                          # Main entry, navigation, global state
├── utils/                          # Utility modules (pure functions)
│   ├── db.py                       # Supabase connection (@st.cache_resource)
│   ├── calculations.py             # Fiscal formulas (pure functions)
│   ├── formatters.py               # Display formatting (European style)
│   └── export.py                   # Excel/PDF generation
├── pages/                          # Streamlit pages (tab-based UI)
│   ├── clientes.py                 # Client CRUD
│   ├── propiedades.py              # Property + cadastral units
│   ├── ejercicios_fiscales.py      # Fiscal year management
│   ├── ingresos.py                 # Income tracking + Excel import
│   ├── gastos.py                   # Three expense types
│   ├── dashboard.py                # Fiscal reports + charts
│   └── kpis.py                     # Advanced analytics
├── migrations/                     # SQL migration scripts
├── attached_assets/                # Database schema SQL
└── .env                            # Supabase credentials (not committed)
```

### Application Flow

1. **Entry Point:** `app.py` loads, initializes Supabase, renders sidebar navigation
2. **Global State:** Client filter stored in `st.session_state.selected_cliente_id`
3. **Page Routing:** Radio button selection triggers conditional rendering
4. **Data Flow:** Pages → utils/db → Supabase → PostgreSQL
5. **Calculations:** Raw data → utils/calculations → formatted display

### Key Design Patterns

**Pattern 1: Global Client Filter**
```python
# Applied in sidebar (app.py)
st.session_state['selected_cliente_id'] = selected_client

# Used in all pages to filter queries
.eq('cliente_id', st.session_state.get('selected_cliente_id'))
```

**Pattern 2: Tab-Based Page Structure**
```python
def show():
    tab1, tab2, tab3 = st.tabs(["📋 Lista", "➕ Nuevo", "📤 Importar"])
    with tab1:
        show_list()
    with tab2:
        show_form()
    with tab3:
        show_import()
```

**Pattern 3: Recalculation After Mutations**
```python
# After inserting/updating income or expenses
from pages.ejercicios_fiscales import recalcular_ejercicio
recalcular_ejercicio(ejercicio_id)  # Aggregates totals
st.rerun()  # Refresh UI
```

**Pattern 4: Pure Calculation Functions**
```python
# All calculations are pure functions (no side effects)
def calculate_amortization_inmueble(valor_amortizable, dias_propiedad, dias_alquilados):
    """3% annual property amortization, prorated by occupation"""
    return valor_amortizable * 0.03 * (dias_alquilados / dias_propiedad)
```

---

## Database Schema Overview

### Core Tables and Relationships

```
clientes (NIF unique)
    ↓ (1:N)
propiedades (direccion, fecha_compra, costes)
    ↓ (1:N)
unidades_catastrales (ref_catastral, tipo, valor_catastral)
    ↓ (1:N)
ejercicios_fiscales (ejercicio/año, dias_propiedad, dias_alquilados)
    ↓ (1:N)
├── ingresos (check_in, check_out, importe)
├── gastos_directos (clasificacion, importe, 100% deducible)
├── gastos_fijos (tipo, importe_total, importe_deducible)
└── amortizacion_muebles (10% annual)

ejercicios_kpis (cached KPI values)
```

### Critical Fields to Understand

**unidades_catastrales:**
- `tipo`: 'vivienda' or 'garaje'
- `valor_catastral_revisado`: BOOLEAN (affects imputed rent: 1.1% vs 2%)
- `porcentaje_amortizable`: Decimal (e.g., 0.3376 = 33.76%)
- `valor_amortizable`: GENERATED COLUMN (coste_adquisicion × porcentaje)

**ejercicios_fiscales:**
- `ejercicio`: INTEGER year (2024, 2025, etc.)
- `dias_propiedad`: Days owned during the year
- `dias_alquilados`: Days rented (must be ≤ dias_propiedad)
- `tipo_impositivo`: NUMERIC(5,4) DEFAULT 0.19 (19% tax rate)
- Aggregated fields: `ingresos`, `gastos_directos`, `gastos_fijos`, `amortizacion_total`

**ingresos:**
- `importe`: Total income
- `importe_vivienda`, `importe_garaje`: Auto-prorated based on cadastral values

**gastos_fijos:**
- `importe_total`: Total expense (e.g., full year IBI)
- `importe_deducible`: Prorated amount (total × dias_alquilados / dias_propiedad)

### Database Functions (PostgreSQL)

1. **calcular_imputacion_renta()**: Calculates imputed rent for non-rented days
2. **actualizar_kpis_ejercicio()**: Updates cached KPI values
3. **calcular_prorrateo()**: Prorates amounts between dwelling and garage

### Unique Constraints

- `clientes.nif`: UNIQUE (Spanish Tax ID)
- `unidades_catastrales.ref_catastral`: UNIQUE
- `ejercicios_fiscales.(propiedad_id, ejercicio)`: UNIQUE (one exercise per property per year)

---

## Spanish Fiscal Law Requirements

### Hardcoded Tax Rates (Spanish Law)

**Amortization:**
- Property construction: **3% annual** (33-year straight line)
- Furniture/equipment: **10% annual** (10-year straight line)

**Imputed Rent (Imputación de Renta):**
- **1.1%** of cadastral value if revised after 1994
- **2.0%** of cadastral value if not revised
- Applied to non-rented days only
- Formula: `valor_catastral × coeficiente × (dias_no_alquilados / 365) / num_titulares`

**Tax Rate:**
- **19%** for non-residents (configurable per exercise in `tipo_impositivo`)

**Prorating Rules:**
- Fixed expenses (IBI, utilities, community fees) **must be prorated** by occupation %
- Direct expenses (commissions, cleaning, repairs) are **100% deductible**
- Multi-unit properties (dwelling + garage) prorate income/expenses by cadastral value ratio

### Key Calculations (from utils/calculations.py)

```python
# Base Imponible (Taxable Base)
base_imponible = (
    ingresos +
    imputacion_renta -
    amortizacion_inmueble -
    amortizacion_muebles -
    gastos_directos -
    gastos_fijos_deducibles
)

# Cuota (Tax Amount)
cuota = base_imponible × tipo_impositivo  # Default 19%

# KPIs
ADR = ingresos_totales / noches_vendidas  # Average Daily Rate
RevPAR = ingresos_totales / noches_totales  # Revenue Per Available Room
ROI_neto = (beneficio_neto / inversion_total) × 100
presion_fiscal = (cuota / ingresos_totales) × 100
```

---

## Development Workflows

### Adding a New Feature

**Example: Add a new expense classification**

1. **Update UI** (`pages/gastos.py`):
   ```python
   clasificacion = st.selectbox("Clasificación", [
       "Comisión",
       "Limpieza",
       "NEW_CATEGORY"  # Add here
   ])
   ```

2. **Update filters** (in list view):
   ```python
   filter_clasificacion = st.multiselect("Filtrar por clasificación", [
       "Comisión",
       "Limpieza",
       "NEW_CATEGORY"  # Add here
   ])
   ```

3. **No database changes needed** (TEXT field accepts any value)

**Example: Add a new KPI**

1. **Add calculation** (`utils/calculations.py`):
   ```python
   def calculate_new_kpi(ingresos, gastos):
       """Documentation with formula"""
       return ingresos / gastos if gastos > 0 else 0

   # Add to calculate_kpis() return dict
   def calculate_kpis(...):
       return {
           # ... existing KPIs
           'new_kpi': calculate_new_kpi(ingresos, gastos)
       }
   ```

2. **Display in UI** (`pages/kpis.py`):
   ```python
   st.metric("New KPI", format_number(kpis['new_kpi']))
   ```

3. **Optional: Cache in database** (add column to `ejercicios_kpis` table)

### Modifying Database Schema

**ALWAYS follow this pattern:**

1. **Write migration SQL** (`migrations/XX_description.sql`)
2. **Test locally** in Supabase SQL Editor
3. **Document in SETUP_DATABASE.md**
4. **Update affected Python code**
5. **Test with sample data** (`datos_prueba.sql`)

**Example: Add a new field**

```sql
-- migrations/03_add_notes_to_properties.sql
ALTER TABLE propiedades
ADD COLUMN notas TEXT;

COMMENT ON COLUMN propiedades.notas IS 'Internal notes about the property';
```

Then update `pages/propiedades.py` to include the field in forms.

### Code Style Guidelines

**Naming Conventions:**
- Variables/functions: `snake_case` (Spanish or English, be consistent within module)
- Database tables/columns: Spanish, lowercase (`clientes`, `ejercicios_fiscales`)
- Constants: Inline or UPPER_CASE if extracted
- Boolean fields: `tiene_*`, `es_*` prefix (e.g., `tiene_hipoteca`, `residente_ue`)

**Import Order:**
```python
# 1. Standard library
import os
from datetime import datetime

# 2. Third-party
import streamlit as st
import pandas as pd

# 3. Local modules
from utils.db import get_supabase
from utils.formatters import format_currency
```

**Error Handling:**
```python
try:
    response = supabase.table('table').select('*').execute()
    if response.data:
        # Process data
    else:
        st.warning("No se encontraron datos")
except Exception as e:
    st.error(f"Error: {str(e)}")
    # Optionally log to console
```

**Form Validation:**
```python
# 1. Check required fields
if not field1 or not field2:
    st.error("⚠️ Por favor completa los campos obligatorios (*)")
    return

# 2. Check business rules
if dias_alquilados > dias_propiedad:
    st.error("⚠️ Los días alquilados no pueden superar los días de propiedad")
    return

# 3. Check uniqueness
existing = supabase.table('table').select('id').eq('field', value).execute()
if existing.data:
    st.error(f"⚠️ Ya existe un registro con este valor")
    return

# 4. Proceed with operation
```

---

## Common Tasks & How-To

### Task: Recalculate a Fiscal Exercise

**When:** After adding/modifying income, expenses, or property data

**How:**
```python
from pages.ejercicios_fiscales import recalcular_ejercicio

# This function:
# 1. Aggregates all ingresos for the exercise
# 2. Aggregates all gastos_directos
# 3. Aggregates all gastos_fijos (calculates deducible amounts)
# 4. Calculates amortizacion from unidades_catastrales
# 5. Calculates imputacion_renta
# 6. Calculates base_imponible and cuota
# 7. Updates ejercicios_fiscales record

recalcular_ejercicio(ejercicio_fiscal_id)
```

**Location:** `pages/ejercicios_fiscales.py:56`

### Task: Import Income from Excel

**Format Required:**
- Columns: Inquilino, Check-in, Check-out, Noches, Importe
- Date format: DD/MM/YYYY or YYYY-MM-DD
- Decimal separator: Dot or comma

**Flow:**
1. User uploads Excel file
2. `pandas.read_excel()` loads data
3. User maps columns (in case of different names)
4. Validation: dates within exercise year, positive amounts
5. Batch insert with automatic prorating
6. `recalcular_ejercicio()` updates totals

**Location:** `pages/ingresos.py` (tab 3)

### Task: Generate a PDF Report

**How:**
```python
from utils.export import export_ejercicio_to_pdf

# Requires: ejercicio data, ingresos list, gastos list, amortizacion
pdf_bytes = export_ejercicio_to_pdf(ejercicio, ingresos, gastos, amortizacion)

# Provide download button
st.download_button(
    label="📄 Descargar PDF",
    data=pdf_bytes,
    file_name=f"informe_fiscal_{ejercicio['ejercicio']}.pdf",
    mime="application/pdf"
)
```

**Location:** `utils/export.py:123`, used in `pages/dashboard.py`

### Task: Add a New Page

**Steps:**

1. **Create page file** (`pages/new_page.py`):
   ```python
   import streamlit as st
   from utils.db import get_supabase

   def show():
       st.title("🆕 New Page")
       # Page content
   ```

2. **Register in app.py**:
   ```python
   menu_options = {
       # ... existing options
       "🆕 New Page": "new_page"
   }

   # In routing section
   elif selected_option == "new_page":
       from pages.new_page import show
       show()
   ```

3. **Apply global client filter** (if needed):
   ```python
   selected_cliente_id = st.session_state.get('selected_cliente_id')
   if selected_cliente_id:
       query = query.eq('cliente_id', selected_cliente_id)
   ```

### Task: Query with Joins

**Pattern:**
```python
supabase = get_supabase()

# Select with nested objects
response = (supabase
    .table('ejercicios_fiscales')
    .select('*, propiedades(direccion, clientes(nombre))')
    .eq('ejercicio', 2024)
    .execute()
)

# Access nested data
for ej in response.data:
    direccion = ej['propiedades']['direccion']
    nombre_cliente = ej['propiedades']['clientes']['nombre']
```

**Note:** Supabase uses PostgREST notation for joins (nested object syntax)

---

## Gotchas & Important Considerations

### 1. **Prorating Happens at Display Time, Not Insert Time**

When inserting income or expenses, the `importe_vivienda` and `importe_garaje` fields may be NULL. Prorating is calculated by `calcular_prorrateo()` function or at display time.

**Implication:** Always check if a property has multiple units before displaying split amounts.

### 2. **Global Client Filter Affects All Queries**

The sidebar client selector modifies `st.session_state.selected_cliente_id`, which is used as a filter in EVERY page.

**Implication:** When testing or debugging, ensure the correct client is selected, or queries will return empty results.

### 3. **Database Extension Must Be Enabled First**

The PostgreSQL extension `uuid-ossp` MUST be enabled before running the main schema, or table creation will fail with:
```
ERROR: function uuid_generate_v4() does not exist
```

**Solution:** Always run `CREATE EXTENSION IF NOT EXISTS "uuid-ossp";` first.

### 4. **Streamlit Reruns Reset Variables**

Streamlit reruns the entire script on every interaction. Use `st.session_state` for persistent data.

**Example:**
```python
# ❌ This won't persist
selected_item = None

# ✅ This persists across reruns
if 'selected_item' not in st.session_state:
    st.session_state.selected_item = None
```

### 5. **Date Formats Are Spanish (DD/MM/YYYY)**

Forms use `date_input()` which returns Python `date` objects, but manual input (e.g., Excel import) expects DD/MM/YYYY.

**Conversion:**
```python
from datetime import datetime

# Parse Spanish format
fecha = datetime.strptime("31/12/2024", "%d/%m/%Y").date()

# Format for database (ISO)
fecha_iso = fecha.isoformat()  # "2024-12-31"
```

### 6. **Cached Supabase Client**

The Supabase client is cached with `@st.cache_resource` in `utils/db.py`. Changes to `.env` won't take effect until cache is cleared.

**Clear cache:** Restart Streamlit or use "Clear cache" button in development.

### 7. **No Authentication = Single User Mode**

The application has Row Level Security (RLS) enabled in Supabase, but no authentication is implemented. All data is accessible to anyone with the URL.

**Production deployment requires:** Implementing Supabase Auth and proper RLS policies.

### 8. **Magic Numbers in Code**

Tax rates and percentages are hardcoded:
- 0.19 (19% tax rate)
- 0.03 (3% property amortization)
- 0.10 (10% furniture amortization)
- 0.011 / 0.02 (imputed rent coefficients)

**If Spanish tax law changes:** Search codebase for these literals and update.

### 9. **No Automated Tests**

The codebase has no unit or integration tests. All testing is manual through the UI.

**When making changes:** Manually test affected workflows end-to-end.

### 10. **European Number Formatting**

All numbers use European format: `23.841,35 €` (dot for thousands, comma for decimals).

**Functions:** `utils/formatters.py` handles all formatting. Don't use Python's default `{:,.2f}` format.

---

## Testing Strategy

### Manual Testing Checklist

When modifying the application, test these critical workflows:

**Client Management:**
- [ ] Create client with unique NIF
- [ ] Edit client details
- [ ] Delete client (verify cascade to properties)
- [ ] Search/filter clients

**Property Management:**
- [ ] Create property with acquisition costs
- [ ] Add cadastral units (dwelling, garage, both)
- [ ] Edit property/unit values
- [ ] Delete property (verify cascade to exercises)

**Fiscal Exercise:**
- [ ] Create exercise for property
- [ ] Verify dias_alquilados ≤ dias_propiedad validation
- [ ] Recalculate exercise (verify totals update)
- [ ] Delete exercise (verify cascade to income/expenses)

**Income Tracking:**
- [ ] Add income manually
- [ ] Import from Excel
- [ ] Verify automatic prorating (multi-unit properties)
- [ ] Verify exercise totals update

**Expense Management:**
- [ ] Add direct expense (100% deducible)
- [ ] Add fixed expense (verify prorated deducible amount)
- [ ] Add furniture depreciation (verify 10% calculation)
- [ ] Verify exercise totals update

**Dashboard:**
- [ ] View fiscal summary
- [ ] Verify all calculations match formulas
- [ ] Generate Excel export
- [ ] Generate PDF report
- [ ] View charts (expense breakdown, monthly income)

**KPIs:**
- [ ] View individual exercise KPIs
- [ ] Compare multiple years
- [ ] View property ranking
- [ ] Verify ADR, RevPAR, ROI calculations

### Unit Testing (Recommended)

The `utils/calculations.py` module contains pure functions ideal for unit testing:

```python
# Example test
def test_calculate_amortization_inmueble():
    # Given: 100,000€ amortizable value, 365 days owned, 200 days rented
    result = calculate_amortization_inmueble(100000, 365, 200)

    # Expected: 100,000 × 0.03 × (200/365) = 1,643.84€
    assert abs(result - 1643.84) < 0.01

def test_calculate_imputacion_renta():
    # Given: 50,000€ cadastral, revised, 365 days owned, 200 rented, 1 owner
    result = calculate_imputacion_renta(50000, True, 365, 200, 1)

    # Expected: 50,000 × 0.011 × (165/365) = 248.63€
    assert abs(result - 248.63) < 0.01
```

---

## Performance Considerations

### Current Bottlenecks

1. **Dashboard Aggregations:** All transactions aggregated on every page load
   - **Impact:** Slow with 1000+ transactions
   - **Solution:** Use cached KPIs in `ejercicios_kpis` table

2. **No Pagination:** Lists have hardcoded `LIMIT 100`
   - **Impact:** Can't view more than 100 items
   - **Solution:** Implement offset-based pagination

3. **No Query Optimization:** Multiple separate queries instead of joins
   - **Impact:** N+1 query problem in some pages
   - **Solution:** Use Supabase nested selects

### Scalability Limits

| Scale | Performance | Recommendation |
|-------|-------------|----------------|
| < 100 properties | Excellent | Current architecture fine |
| 100-1000 properties | Good | Add pagination, use KPI cache |
| 1000+ properties | Slow | Need materialized views, background jobs |

### Caching Strategy

**Already Cached:**
- Supabase client (`@st.cache_resource`)
- KPIs in `ejercicios_kpis` table (database-level)

**Could Cache:**
- Client list (changes infrequently)
- Property aggregates (recalculate on mutations only)
- Chart data (24-hour TTL)

**Don't Cache:**
- Current exercise data (changes frequently)
- User session state (must be per-session)

---

## Environment & Configuration

### Environment Variables (.env)

**Required:**
```env
SUPABASE_URL=https://xxxxxxxxxxx.supabase.co
SUPABASE_KEY=your-anon-public-key
```

**Optional (future):**
```env
SUPABASE_SERVICE_KEY=your-service-role-key  # For admin operations
ENVIRONMENT=development|production
LOG_LEVEL=INFO|DEBUG
```

### Streamlit Configuration (.streamlit/config.toml)

```toml
[server]
headless = true          # No browser auto-open
address = "0.0.0.0"      # Bind to all interfaces
port = 5000              # Custom port

[theme]
# Currently uses default theme
# Can customize: primaryColor, backgroundColor, etc.
```

### Git Configuration

**Branch Naming:** `claude/claude-md-{session-id}`

**Commit Message Style:** Imperative mood
- ✅ "Add client filtering feature"
- ✅ "Fix KPI calculation for multi-unit properties"
- ✅ "Update database schema to support mortgage data"
- ❌ "Added new feature"
- ❌ "Fixed bug"

**Pre-commit Checklist:**
- [ ] Code runs without errors
- [ ] Manual testing completed
- [ ] No sensitive data (credentials, API keys)
- [ ] README updated if user-facing changes

---

## Troubleshooting

### Common Issues

**Issue:** "Error al conectar con Supabase"
- **Cause:** Invalid credentials or network issue
- **Solution:** Verify `.env` file exists and contains correct `SUPABASE_URL` and `SUPABASE_KEY`

**Issue:** "function uuid_generate_v4() does not exist"
- **Cause:** PostgreSQL extension not enabled
- **Solution:** Run `CREATE EXTENSION IF NOT EXISTS "uuid-ossp";` in Supabase SQL Editor

**Issue:** "Ya existe un cliente con el NIF X"
- **Cause:** Unique constraint violation
- **Solution:** Check if client already exists, or update existing client instead

**Issue:** "Los días alquilados no pueden superar los días de propiedad"
- **Cause:** Business rule validation
- **Solution:** Verify correct days entered (dias_alquilados ≤ dias_propiedad)

**Issue:** Empty results when expected data exists
- **Cause:** Global client filter active
- **Solution:** Check sidebar client selector, or clear filter (select "Todos los clientes")

**Issue:** "None" displayed instead of zero
- **Cause:** NULL values from database
- **Solution:** Use `value or 0` pattern or handle NULLs in SQL with `COALESCE(field, 0)`

**Issue:** Cached Supabase client using old credentials
- **Cause:** `@st.cache_resource` persists client
- **Solution:** Restart Streamlit app or clear cache via UI

**Issue:** Excel import fails with date errors
- **Cause:** Incorrect date format
- **Solution:** Ensure dates are DD/MM/YYYY or YYYY-MM-DD, not MM/DD/YYYY

---

## Security Considerations

### Current Security Posture

**Strengths:**
- ✅ Row Level Security (RLS) enabled on all tables
- ✅ Environment variables for credentials (not hardcoded)
- ✅ SQL injection protected (Supabase uses parameterized queries)
- ✅ `.env` file excluded from git (`.gitignore`)

**Weaknesses:**
- ⚠️ No authentication (single-user mode)
- ⚠️ No authorization (anyone with URL can access)
- ⚠️ No audit logging
- ⚠️ No input sanitization for file uploads
- ⚠️ Anon key exposed in client-side code (by design for Supabase)

### Production Deployment Requirements

**Before going to production:**

1. **Implement Authentication:**
   ```python
   # Use Supabase Auth
   from supabase import create_client, Client

   user = supabase.auth.sign_in_with_password({
       "email": email,
       "password": password
   })
   ```

2. **Enable RLS Policies:**
   ```sql
   -- Example: Users can only see their own clients
   CREATE POLICY "Users can view own clients"
   ON clientes FOR SELECT
   USING (auth.uid() = user_id);
   ```

3. **Validate File Uploads:**
   ```python
   # Validate Excel files
   if uploaded_file.type not in ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']:
       st.error("Solo se permiten archivos .xlsx")
       return
   ```

4. **Implement Rate Limiting:**
   - Use Supabase rate limiting features
   - Add cloudflare or similar in front

5. **Enable HTTPS:**
   - Supabase already uses HTTPS
   - Ensure Streamlit deployment uses HTTPS

6. **Audit Logging:**
   ```sql
   -- Add audit columns
   ALTER TABLE clientes ADD COLUMN updated_at TIMESTAMPTZ DEFAULT NOW();
   ALTER TABLE clientes ADD COLUMN updated_by UUID REFERENCES auth.users(id);
   ```

---

## Future Enhancements

### Recommended Improvements

**High Priority:**
1. **Add unit tests** for `utils/calculations.py` (pure functions)
2. **Implement authentication** (Supabase Auth)
3. **Add pagination** to list views
4. **Extract magic numbers** to constants file
5. **Add type hints** (already have pydantic dependency)

**Medium Priority:**
6. **Implement caching** for expensive queries
7. **Add audit logging** (who changed what when)
8. **Bulk operations** (delete multiple items)
9. **Advanced filters** (date ranges, amount ranges)
10. **Export templates** (customizable Excel/PDF)

**Low Priority:**
11. **Multi-language support** (English translation)
12. **Dark mode** (Streamlit theme)
13. **Mobile responsive** design improvements
14. **Email reports** (scheduled or on-demand)
15. **API endpoints** (REST API for integrations)

### Architecture Evolution

**Current:** Monolithic Streamlit app
**Future:** Could evolve to:
- **Backend:** FastAPI for REST API
- **Frontend:** Streamlit for internal use, React for client portal
- **Background Jobs:** Celery for async calculations
- **Data Warehouse:** Export to BigQuery/Snowflake for analytics

---

## Key Files Reference

### Essential Functions

| Function | File | Line | Purpose |
|----------|------|------|---------|
| `calculate_base_imponible()` | utils/calculations.py | ~150 | Taxable base calculation |
| `calculate_kpis()` | utils/calculations.py | ~200 | All KPI calculations |
| `recalcular_ejercicio()` | pages/ejercicios_fiscales.py | ~56 | Aggregate exercise totals |
| `format_currency()` | utils/formatters.py | ~10 | European currency format |
| `export_ejercicio_to_pdf()` | utils/export.py | ~123 | PDF report generation |
| `init_supabase()` | utils/db.py | ~15 | Cached Supabase client |

### Database Schema Files

| File | Purpose |
|------|---------|
| `attached_assets/fiscal-db-init_1762621418883.sql` | Complete schema with all tables |
| `migrations/00_enable_extensions.sql` | Enable uuid-ossp extension |
| `datos_prueba.sql` | Sample test data |
| `actualizar_datos.sql` | Schema update scripts |
| `agregar_valor_construccion.sql` | Add construction value column |

---

## Working with This Codebase

### Best Practices for AI Assistants

1. **Always recalculate exercises** after modifying income/expenses
2. **Apply global client filter** when adding queries
3. **Use pure functions** from `utils/calculations.py` instead of inline calculations
4. **Follow Spanish naming** for database fields and UI labels
5. **Test with multiple scenarios**: single unit, multi-unit, edge cases
6. **Maintain European formatting** for all numbers and currencies
7. **Check cascade deletes** before removing records
8. **Validate business rules** before database operations
9. **Use session state** for persistent data across reruns
10. **Clear and descriptive** commit messages in imperative mood

### Before Making Changes

**Checklist:**
- [ ] Read relevant section of this CLAUDE.md
- [ ] Review affected files (see Key Files Reference)
- [ ] Understand data flow (which tables/functions involved)
- [ ] Check for business logic in `utils/calculations.py`
- [ ] Verify Spanish fiscal law requirements (if tax-related)
- [ ] Plan database migrations (if schema changes)
- [ ] Identify manual testing scenarios

### After Making Changes

**Checklist:**
- [ ] Code runs without errors
- [ ] Manual testing completed (see Testing Strategy)
- [ ] Recalculation works correctly
- [ ] Global client filter still functional
- [ ] European formatting preserved
- [ ] No hardcoded values (use constants or config)
- [ ] Update README.md if user-facing changes
- [ ] Commit with clear message
- [ ] Push to feature branch

---

## Additional Resources

### Documentation Files

- **README.md**: User guide, installation, usage instructions
- **ARCHITECTURE.md**: Architectural decisions and rationale
- **SETUP_DATABASE.md**: Database setup troubleshooting
- **replit.md**: Replit-specific setup instructions

### External Documentation

- **Streamlit:** https://docs.streamlit.io
- **Supabase:** https://supabase.com/docs
- **Plotly:** https://plotly.com/python/
- **Spanish Tax Law:** https://www.agenciatributaria.es

### Contact & Support

For questions about Spanish fiscal requirements, consult with domain experts (fiscal advisors).
For technical questions, refer to the README.md or create an issue in the repository.

---

**Last Updated:** November 2025
**Version:** 1.0.0
**Maintained by:** Claude AI Assistant
