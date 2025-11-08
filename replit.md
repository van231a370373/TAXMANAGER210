# Fiscal Manager - Property Rental Tax Management

## Overview

Fiscal Manager is a comprehensive web application for managing tax obligations related to tourist rental properties in Spain. Built for tax advisors working with international clients, it automates fiscal calculations, tracks income and expenses, and generates tax reports for rental properties.

The application handles complex scenarios including properties with separate cadastral units (housing + garage), automatic proration of expenses, depreciation calculations, and rental income imputation for vacant days. It provides real-time KPI dashboards showing occupancy rates, ROI, tax pressure, and other key metrics.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Framework
- **Streamlit** - Python-based web framework for rapid UI development
- Multi-page application structure with tab-based navigation
- Responsive layout with custom CSS styling for professional appearance
- Real-time data visualization using Plotly for interactive charts

**Rationale**: Streamlit was chosen for its simplicity and speed of development, allowing quick iteration on UI/UX without complex frontend tooling. The framework handles session state management and provides built-in components for forms, tables, and data display.

### Backend & Database
- **Supabase/PostgreSQL** - Cloud-hosted PostgreSQL database with REST API
- Client library: `@supabase/supabase-js` (Python SDK)
- Connection pooling and caching via Streamlit's `@st.cache_resource` decorator

**Database Schema Design Decisions**:
1. **Dynamic calculation over pre-aggregation** - Fiscal values are calculated on-the-fly from source transactions rather than storing totals. This ensures data accuracy and eliminates sync issues.
2. **Separate cadastral units table** - `unidades_catastrales` table supports 4 property modes: housing only, garage only, both with same reference, or both with separate references. Each unit has independent fiscal values.
3. **Normalized structure** - Entities separated into: `clientes` → `propiedades` → `ejercicios_fiscales` → `ingresos`/`gastos_directos`/`gastos_fijos`

### Data Calculation Layer
**Module**: `utils/calculations.py`

Core fiscal calculation functions:
- `calculate_amortization_inmueble()` - 3% annual property depreciation, prorated by occupancy
- `calculate_amortization_muebles()` - 10% annual furniture depreciation, prorated by occupancy  
- `calculate_imputacion_renta()` - Rental income imputation for vacant days (2% or 1.1% based on revised cadastral value)
- `calculate_base_imponible()` - Tax base = income - expenses - depreciation
- `calculate_cuota()` - Tax amount at 19% rate
- `calculate_prorrateo()` - Expense/income allocation between housing and garage based on cadastral values

**Formula**: `porcentaje_unidad = valor_catastral_unidad / sum(valor_catastral_todas_unidades)`

### Application Structure
```
/pages/               # Streamlit multi-page modules
  - clientes.py       # Client management
  - propiedades.py    # Property & cadastral units
  - ejercicios_fiscales.py  # Fiscal year exercises
  - ingresos.py       # Income tracking with Excel import
  - gastos.py         # Direct/fixed expenses + furniture depreciation
  - dashboard.py      # Fiscal summary per exercise
  - kpis.py          # Performance metrics (ADR, RevPAR, ROI, etc.)

/utils/
  - db.py            # Supabase client initialization
  - calculations.py  # Fiscal calculation logic
  - formatters.py    # Display formatting (currency, percentages)
  - export.py        # PDF/Excel report generation

app.py              # Main entry point with navigation
```

### Key Features

**Multi-entity support**:
- Unique NIF validation for clients
- EU/non-EU resident tracking
- Multiple properties per client
- Multiple fiscal years per property

**Automated calculations**:
- Prorating between cadastral units by value proportion
- Occupancy-based expense allocation
- Depreciation schedules
- Tax base and quota computation

**Data import/export**:
- Excel/CSV bulk import for income records
- Copy-paste support for quick data entry
- PDF and Excel report generation
- Interactive chart exports (PNG)

**KPI Dashboard**:
- ADR (Average Daily Rate)
- RevPAR (Revenue Per Available Room)
- Occupancy rate percentage
- Gross/Net ROI on investment
- Tax pressure ratio
- Expense breakdown by category
- Year-over-year comparisons
- Property ranking

### State Management
- Streamlit session state for Supabase client caching
- `@st.cache_resource` decorator prevents redundant database connections
- Form state managed through Streamlit widgets

### Data Validation
- NIF uniqueness enforced at database level
- Required fields: rental days, EU residency status, cadastral values
- Date range validation for fiscal exercises
- Numeric validation for financial inputs