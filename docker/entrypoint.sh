#!/bin/bash
set -e

echo "=== Finance App — Iniciando ==="

# Esperar a que PostgreSQL esté listo
echo "Esperando PostgreSQL..."
MAX_TRIES=30
COUNT=0
until python -c "
import os, psycopg2, sys
try:
    psycopg2.connect(
        dbname=os.environ['POSTGRES_DB'],
        user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD'],
        host=os.environ['POSTGRES_HOST'],
        port=os.environ.get('POSTGRES_PORT', '5432'),
        connect_timeout=3,
    )
    sys.exit(0)
except Exception as e:
    sys.exit(1)
" 2>/dev/null; do
    COUNT=$((COUNT + 1))
    if [ $COUNT -ge $MAX_TRIES ]; then
        echo "ERROR: PostgreSQL no respondió después de $MAX_TRIES intentos."
        exit 1
    fi
    echo "  PostgreSQL no disponible, reintentando ($COUNT/$MAX_TRIES)..."
    sleep 2
done
echo "✓ PostgreSQL disponible"

# Ejecutar migraciones
echo "Ejecutando migraciones..."
python manage.py migrate --noinput

# Crear superusuario si está definido en env
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_EMAIL" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
    echo "Creando superusuario..."
    python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(username='$DJANGO_SUPERUSER_USERNAME').exists():
    User.objects.create_superuser(
        username='$DJANGO_SUPERUSER_USERNAME',
        email='$DJANGO_SUPERUSER_EMAIL',
        password='$DJANGO_SUPERUSER_PASSWORD',
    )
    print('Superusuario creado.')
else:
    print('Superusuario ya existe.')
" 2>/dev/null || true
fi

echo "✓ Listo. Iniciando servidor..."
exec "$@"
