#!/bin/bash
# docker/entrypoint.railway.sh
set -e

echo "=== Finance App — Railway Startup ==="

# ── 1. Exportar DJANGO_SETTINGS_MODULE explícitamente ──────────
export DJANGO_SETTINGS_MODULE="finance_app.settings.production"
export DJANGO_ENV="production"

# ── 2. Parsear DATABASE_URL → POSTGRES_* ───────────────────────
if [ -n "$DATABASE_URL" ]; then
    echo "Parseando DATABASE_URL..."
    # Soporta postgres:// y postgresql://
    _URL="${DATABASE_URL#postgres://}"
    _URL="${_URL#postgresql://}"
    _USERPASS="${_URL%%@*}"
    _HOSTPATH="${_URL#*@}"
    _HOSTPORT="${_HOSTPATH%%/*}"
    _DBNAME="${_HOSTPATH#*/}"

    export POSTGRES_USER="${_USERPASS%%:*}"
    export POSTGRES_PASSWORD="${_USERPASS#*:}"
    export POSTGRES_HOST="${_HOSTPORT%%:*}"
    _RAW_PORT="${_HOSTPORT##*:}"
    # Si host y port son iguales (no había puerto), usar 5432
    if [ "$_RAW_PORT" = "${_HOSTPORT%%:*}" ]; then
        export POSTGRES_PORT="5432"
    else
        export POSTGRES_PORT="$_RAW_PORT"
    fi
    export POSTGRES_DB="${_DBNAME%%\?*}"
    echo "  Host=$POSTGRES_HOST  Port=$POSTGRES_PORT  DB=$POSTGRES_DB"
fi

# ── 3. Validar variables críticas ──────────────────────────────
for VAR in DJANGO_SECRET_KEY POSTGRES_DB POSTGRES_USER POSTGRES_PASSWORD POSTGRES_HOST; do
    if [ -z "${!VAR}" ]; then
        echo "ERROR: $VAR no está definida."
        echo "  Verifica la pestaña Variables en Railway."
        exit 1
    fi
done
echo "✓ Variables de entorno OK"

# ── 4. Esperar PostgreSQL ───────────────────────────────────────
echo "Esperando PostgreSQL en $POSTGRES_HOST:${POSTGRES_PORT:-5432}..."
for i in $(seq 1 40); do
    python -c "
import os,psycopg2,sys
try:
    psycopg2.connect(dbname=os.environ['POSTGRES_DB'],user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD'],host=os.environ['POSTGRES_HOST'],
        port=os.environ.get('POSTGRES_PORT','5432'),connect_timeout=3)
    sys.exit(0)
except: sys.exit(1)
" 2>/dev/null && break
    echo "  Intento $i/40 — esperando 3s..."
    sleep 3
    if [ "$i" -eq 40 ]; then echo "ERROR: PostgreSQL no responde."; exit 1; fi
done
echo "✓ PostgreSQL listo"

# ── 5. Migraciones ─────────────────────────────────────────────
echo "Ejecutando migraciones..."
python manage.py migrate --noinput
echo "✓ Migraciones OK"

# ── 6. Estáticos ───────────────────────────────────────────────
echo "Recolectando estáticos..."
python manage.py collectstatic --noinput 2>&1 | tail -2
echo "✓ Estáticos OK"

# ── 7. Superusuario (primera vez) ──────────────────────────────
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    python manage.py shell -c "
from django.contrib.auth import get_user_model; U=get_user_model()
if not U.objects.filter(username='${DJANGO_SUPERUSER_USERNAME}').exists():
    U.objects.create_superuser('${DJANGO_SUPERUSER_USERNAME}','${DJANGO_SUPERUSER_EMAIL:-admin@app.com}','${DJANGO_SUPERUSER_PASSWORD}')
    print('Superusuario creado.')
" 2>/dev/null || true
fi

# ── 8. Gunicorn ────────────────────────────────────────────────
PORT="${PORT:-8000}"
echo "✓ Iniciando Gunicorn en 0.0.0.0:$PORT"
exec gunicorn finance_app.wsgi:application \
    --bind "0.0.0.0:$PORT" \
    --workers 2 \
    --worker-class sync \
    --worker-tmp-dir /dev/shm \
    --timeout 120 \
    --keep-alive 5 \
    --max-requests 1000 \
    --max-requests-jitter 50 \
    --log-level info \
    --access-logfile - \
    --error-logfile -
