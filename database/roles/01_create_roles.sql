-- RapidoPulse Phase 2: Role Creation (Idempotent, Passwords Supplied via Runtime Parameters)
-- Never hardcode real credentials in version-controlled SQL files.

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rapidopulse_admin') THEN
        CREATE ROLE rapidopulse_admin WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rapidopulse_etl') THEN
        CREATE ROLE rapidopulse_etl WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rapidopulse_bi_ro') THEN
        CREATE ROLE rapidopulse_bi_ro WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
    END IF;
END
$$;
