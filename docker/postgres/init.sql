-- Configuración inicial de PostgreSQL para Finance App
-- Se ejecuta solo la primera vez que se crea la base de datos

-- Extensiones útiles
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";  -- Monitoreo de queries lentas
CREATE EXTENSION IF NOT EXISTS "unaccent";             -- Búsquedas sin acentos

-- Ajustes de rendimiento (override por el entorno)
-- ALTER SYSTEM SET shared_buffers = '256MB';
-- ALTER SYSTEM SET effective_cache_size = '768MB';
-- ALTER SYSTEM SET maintenance_work_mem = '64MB';
-- ALTER SYSTEM SET checkpoint_completion_target = '0.9';
-- ALTER SYSTEM SET wal_buffers = '16MB';
-- ALTER SYSTEM SET default_statistics_target = '100';
-- SELECT pg_reload_conf();
