# 🏗️ Architecture & Design Decisions

## Overview

This fiscal management application is built with **Streamlit** (frontend) and **Supabase/PostgreSQL** (backend). The architecture prioritizes data accuracy, maintainability, and user experience for non-technical fiscal advisors.

## Key Design Decisions

### 1. Dynamic Calculation vs. Pre-Aggregation

**Decision:** Calculate fiscal values dynamically from source data rather than storing pre-aggregated totals.

**Rationale:**
- **Data Accuracy**: Always shows current, correct values based on actual transactions
- **Simplicity**: No complex triggers or batch jobs needed to keep aggregates in sync
- **Flexibility**: Easy to modify calculation formulas or add new fiscal rules
- **Auditability**: Every calculation can be traced back to source records

**Implementation:**
- Dashboard queries actual `ingresos`, `gastos_directos`, `gastos_fijos` records
- Calculations happen on-the-fly using `utils/calculations.py` functions
- Results are displayed but not necessarily persisted (except for caching in `ejercicios_kpis`)

**Trade-offs:**
- Slightly slower for large datasets (mitigated by Supabase query performance)
- Requires recalculation on each view (acceptable for typical usage patterns)

### 2. Separation of Cadastral Units

**Decision:** Use `unidades_catastrales` table separate from `propiedades`.

**Rationale:**
- Supports all 4 property modes from PRD:
  1. Solo vivienda (1 unit)
  2. Solo garaje (1 unit)
  3. Vivienda + garaje same ref (1 unit, marked as both)
  4. Vivienda + garaje separate refs (2 units)
- Each cadastral unit has its own fiscal values
- Enables proper prorating based on individual cadastral values
- Future-proof for properties with >2 cadastral units

### 3. Prorating Logic

**Decision:** Calculate prorating at display/calculation time, not at data entry.

**Formula:**
```python
porcentaje_unidad = valor_catastral_unidad / sum(valor_catastral_todas_unidades)
importe_prorrateado = importe_total * porcentaje_unidad
```

**Rationale:**
- Allows updating cadastral values without recalculating all historical records
- Transparent calculation that can be audited
- Consistent with Spanish fiscal regulations

### 4. Fiscal Calculation Functions

**Location:** `utils/calculations.py`

**Key Functions:**
- `calculate_amortization_inmueble()`: 3% annual, prorated by occupation
- `calculate_amortization_muebles()`: 10% annual, prorated by occupation
- `calculate_imputacion_renta()`: 1.1% or 2% based on cadastral value revision
- `calculate_base_imponible()`: Income - amortizations - expenses
- `calculate_kpis()`: ADR, RevPAR, ROI, fiscal pressure, etc.

**Design Principles:**
- Pure functions (no side effects)
- Well-documented formulas
- Easy to unit test
- Matches Spanish fiscal law requirements

### 5. Import/Export Architecture

**Import:**
- Excel/CSV via `pandas.read_excel()` / `pandas.read_csv()`
- Column mapping UI for flexibility
- Validation before insertion
- Batch insert for performance

**Export:**
- Excel via `openpyxl` (structured data export)
- PDF via `reportlab` (presentation-ready reports)
- Download buttons in Streamlit

### 6. Database Schema Design

**Key Tables:**
- `clientes`: Customer master data
- `propiedades`: Property master with acquisition costs
- `unidades_catastrales`: Individual cadastral units per property
- `ejercicios_fiscales`: Fiscal year definition per property
- `ingresos`: Rental income transactions
- `gastos_directos`: Direct expenses
- `gastos_fijos`: Fixed expenses (prorated by occupation)
- `amortizacion_muebles`: Furniture/equipment depreciation
- `ejercicios_kpis`: Cached KPI calculations (optional)

**Relationships:**
```
clientes (1) --> (N) propiedades
propiedades (1) --> (N) unidades_catastrales
propiedades (1) --> (N) ejercicios_fiscales
ejercicios_fiscales (1) --> (N) ingresos
ejercicios_fiscales (1) --> (N) gastos_directos
ejercicios_fiscales (1) --> (N) gastos_fijos
```

**Referential Integrity:**
- Foreign keys with CASCADE DELETE
- Unique constraints on NIF, cadastral references
- NOT NULL on critical fields

### 7. Security Model

**Row Level Security (RLS):**
- Enabled on all tables
- Policies filter by `user_id`
- Each user sees only their own data

**Development Mode:**
- RLS can be disabled for testing (see SETUP_DATABASE.md)
- Never disable in production

**Credentials:**
- Stored in `.env` file (never committed)
- Accessed via `python-dotenv`
- Supabase handles connection security

### 8. User Interface Design

**Principles:**
- **Non-technical users**: Clear labels, help text, examples
- **Professional appearance**: Color-coded metrics, formatted currency
- **Guided workflow**: Logical progression (client → property → exercise → transactions)
- **Immediate feedback**: Success/error messages, validation warnings

**Navigation:**
- Sidebar menu for main sections
- Tabs within sections for related actions (list/create)
- Breadcrumbs via expanders and headers

**Data Display:**
- Formatted currency: `23.841,35 €` (European format)
- Formatted percentages: `66,30%`
- Color coding: Green (income/positive), Red (expenses/negative), Blue (results)
- Interactive charts via Plotly

### 9. Error Handling

**Strategy:**
- Try/except blocks around all database operations
- User-friendly error messages (no technical jargon)
- Validation before database insertion
- Graceful degradation (show what works, note what doesn't)

**Common Errors Handled:**
- Database connection failures
- Unique constraint violations (duplicate NIF, cadastral ref)
- Invalid data types / ranges
- Missing required fields

### 10. Performance Considerations

**Optimization Techniques:**
- Limit queries (`.limit(100)` for large lists)
- Index on frequently queried fields (NIF, dates)
- Streamlit caching for database client
- Efficient Plotly chart rendering

**Scalability:**
- Current design handles 100s of properties easily
- For 1000s of properties, consider:
  - Materialized views for KPIs
  - Pagination on list views
  - Background job for heavy calculations

## Technology Stack

### Frontend
- **Streamlit 1.x**: Rapid web app development
- **Plotly 6.x**: Interactive charts
- **Pandas 2.x**: Data manipulation

### Backend
- **Supabase**: PostgreSQL database + Auth + Storage
- **PostgreSQL 15+**: Relational database
- **Python 3.11**: Core language

### Libraries
- **supabase-py**: Database client
- **openpyxl**: Excel export
- **reportlab**: PDF generation
- **pydantic**: Data validation
- **python-dotenv**: Environment management

## Future Enhancements

### Planned
- [ ] Multi-user authentication (Supabase Auth)
- [ ] Document upload to Supabase Storage
- [ ] Email notifications for fiscal deadlines
- [ ] Mobile-responsive improvements
- [ ] Advanced filters and search

### Possible
- [ ] Integration with Spanish tax authority APIs
- [ ] Automated backup to cloud storage
- [ ] Multi-language support
- [ ] WhatsApp notifications
- [ ] Bulk operations (delete, update)

## Maintenance

### Regular Tasks
- Monitor Supabase usage and quotas
- Backup database (Supabase handles automatically)
- Review and update fiscal calculation formulas per law changes
- Test export functionality with real data

### Updates
- Keep dependencies updated: `pip install --upgrade -r requirements.txt`
- Review Streamlit/Supabase changelog for breaking changes
- Test thoroughly before updating production

## Development Guidelines

### Code Style
- Follow PEP 8 for Python
- Use type hints where beneficial
- Document functions with docstrings
- Keep functions focused (single responsibility)

### Testing
- Test all CRUD operations manually
- Verify calculations with known values
- Test import with sample Excel files
- Cross-check export files

### Git Workflow
- Feature branches for new functionality
- Clear commit messages
- Review before merging to main

---

**Version:** 1.0.0  
**Last Updated:** November 2025  
**Maintained By:** Development Team
