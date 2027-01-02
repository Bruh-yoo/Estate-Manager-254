#!/bin/sh
set -eu

: "${TEST_DATABASE_PASSWORD:?TEST_DATABASE_PASSWORD must be set}"

psql \
  --set=ON_ERROR_STOP=1 \
  --set=test_password="$TEST_DATABASE_PASSWORD" \
  --username "$POSTGRES_USER" \
  --dbname "$POSTGRES_DB" <<'SQL'
CREATE ROLE estate_test_runner
  LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS
  PASSWORD :'test_password';

REVOKE CONNECT ON DATABASE postgres FROM PUBLIC;
REVOKE CONNECT ON DATABASE template1 FROM PUBLIC;
REVOKE CONNECT ON DATABASE test_estate_db FROM PUBLIC;
GRANT CONNECT ON DATABASE test_estate_db TO estate_test_runner;
GRANT USAGE, CREATE ON SCHEMA public TO estate_test_runner;
SQL
