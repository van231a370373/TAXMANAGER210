-- ======================================================================
-- FISCAL MANAGER - ENABLE REQUIRED EXTENSIONS
-- Must be run FIRST before any table creation
-- ======================================================================

-- Enable UUID extension for uuid_generate_v4()
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enable other useful extensions
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- For text search
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- For indexing
