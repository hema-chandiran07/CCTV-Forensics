#!/bin/bash
# Runs once, the first time the database volume is created.
# Creates the restricted role the running API uses (it can add log entries but never change them).
psql -v ON_ERROR_STOP=1 -v app_pw="$APP_DB_PASSWORD" -v db="$POSTGRES_DB" \
     --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'EOSQL'
CREATE ROLE forensics_app LOGIN PASSWORD :'app_pw';
GRANT CONNECT ON DATABASE :"db" TO forensics_app;
GRANT USAGE ON SCHEMA public TO forensics_app;
EOSQL
