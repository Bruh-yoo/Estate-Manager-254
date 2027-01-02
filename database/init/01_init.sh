#!/bin/bash
set -e

: "${APP_DB_PASSWORD:?APP_DB_PASSWORD must be set}"
: "${SUPERADMIN_DB_PASSWORD:?SUPERADMIN_DB_PASSWORD must be set}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    CREATE EXTENSION IF NOT EXISTS "pgcrypto";

    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'estate_app_role') THEN
            CREATE ROLE estate_app_role NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
        END IF;
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'estate_superadmin_role') THEN
            CREATE ROLE estate_superadmin_role NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
        END IF;
    END \$\$;

    DO \$\$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${APP_DB_USER:-estate_app_login}') THEN
            CREATE ROLE ${APP_DB_USER:-estate_app_login}
                LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT
                PASSWORD '${APP_DB_PASSWORD}';
        ELSE
            ALTER ROLE ${APP_DB_USER:-estate_app_login} PASSWORD '${APP_DB_PASSWORD}';
        END IF;

        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '${SUPERADMIN_DB_USER:-estate_superadmin_login}') THEN
            CREATE ROLE ${SUPERADMIN_DB_USER:-estate_superadmin_login}
                LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT
                PASSWORD '${SUPERADMIN_DB_PASSWORD}';
        ELSE
            ALTER ROLE ${SUPERADMIN_DB_USER:-estate_superadmin_login} PASSWORD '${SUPERADMIN_DB_PASSWORD}';
        END IF;
    END \$\$;

    GRANT estate_app_role TO ${APP_DB_USER:-estate_app_login};
    GRANT estate_superadmin_role TO ${SUPERADMIN_DB_USER:-estate_superadmin_login};

    GRANT CONNECT ON DATABASE ${POSTGRES_DB:-estate_db} TO estate_app_role, estate_superadmin_role;
    GRANT USAGE ON SCHEMA public TO estate_app_role, estate_superadmin_role;
EOSQL
