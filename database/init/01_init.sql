-- Initial database setup for Estate Manager
-- This script is run on database container initialization

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Note: Initial data (roles, categories, plans) will be inserted via Alembic migrations
-- after the tables are created. See database/migrations/ for migration scripts.
