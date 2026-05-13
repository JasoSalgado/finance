# Guía de Mantenimiento, Deployment y Troubleshooting

## Tabla de Contenidos
1. [Mantenimiento Regular](#mantenimiento-regular)
2. [Deployment a Producción](#deployment-a-producción)
3. [Monitoreo y Alertas](#monitoreo-y-alertas)
4. [Troubleshooting Común](#troubleshooting-común)
5. [Recuperación de Desastres](#recuperación-de-desastres)
6. [Backup y Restauración](#backup-y-restauración)

---

## Mantenimiento Regular

### Diario

```bash
# Verificar logs de errores
tail -f logs/django.log | grep ERROR

# Verificar conexión DB
python manage.py dbshell
SELECT 1;  # Ctrl+D para salir

# Estado general
python manage.py check
```

### Semanal

```bash
# Ejecutar tests
python manage.py test --verbosity=2

# Limpiar sesiones expiradas
python manage.py clearsessions

# Actualizar precios de Bitcoin (si tienes script)
python manage.py shell
>>> from investments.services import fetch_and_store_btc_price
>>> fetch_and_store_btc_price()

# Verificar espacio en disco
df -h
du -sh /path/to/finance_app

# Backup incremental
pg_dump finance_db > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Mensual

```bash
# Revisar logs de seguridad
grep "WARNING\|ERROR\|CRITICAL" logs/django.log | tail -100

# Actualizar dependencias
pip list --outdated
# Evaluar actualizaciones con cuidado en prod

# Análisis de rendimiento
python manage.py shell
>>> from django.test.utils import override_settings
>>> # Ejecutar queries complejas y analizar

# Limpiar archivos temporales
rm -f /tmp/django_*.tmp

# Verificar integridad de BD
python manage.py dumpdata > backup_latest.json  # Sirve como check

# Revisar migraciones pendientes
python manage.py showmigrations --list | grep "\[ \]"
```

### Anual

```bash
# Grandes actualizaciones (Django, Python)
# Primero en staging!

# Auditoría de seguridad
python manage.py check --deploy  # Verificaciones de seguridad

# Análisis de datos (archivos grandes a eliminar)
find . -type f -size +100M -exec ls -lh {} \;

# Documentación actualizada
# Revisar README, API_DOCUMENTATION.md, etc.
```

---

## Deployment a Producción

### Pre-Deployment Checklist

```python
# 1. Configuración (settings.py)
DEBUG = False                                    # ✓ Nunca True en prod
SECRET_KEY = "tu-clave-secreta-muy-larga"      # ✓ Única y segura
ALLOWED_HOSTS = ['todedominios.com']            # ✓ Dominios reales
SECURE_SSL_REDIRECT = True                      # ✓ Forzar HTTPS
SESSION_COOKIE_SECURE = True                    # ✓ Cookie seguro
CSRF_COOKIE_SECURE = True                       # ✓ CSRF seguro
SECURE_HSTS_SECONDS = 31536000                  # ✓ HSTS
SECURE_BROWSER_XSSFILTER = True                 # ✓ XSS protection
X_FRAME_OPTIONS = 'DENY'                        # ✓ Clickjacking
SECURE_CONTENT_SECURITY_POLICY = {...}          # ✓ CSP headers

# 2. Dependencias
pip freeze > requirements.txt                   # ✓ Versiones actualizadas

# 3. Variables de entorno
# .env en prod (no en repo)
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=...
POSTGRES_DB=...
POSTGRES_HOST=...  # NO localhost

# 4. Base de datos
# Backup antes de migrar
python manage.py migrate --dry-run              # ✓ Ver qué cambia

# 5. Archivos estáticos
python manage.py collectstatic --noinput        # ✓ Compilado

# 6. Tests finales
python manage.py test                           # ✓ Todos pasan
coverage report --fail-under=80                 # ✓ Cobertura OK
```


### Deployment en Railway (Recomendado — Free Tier)

Railway es la forma más rápida de desplegar esta app. Incluye PostgreSQL + Redis + HTTPS automático dentro del crédito gratuito de $5/mes.

#### Prerequisitos
- Repositorio en GitHub (privado recomendado)
- Cuenta en [railway.app](https://railway.app)

#### Pasos

```bash
# 1. Subir a GitHub
git init && git add . && git commit -m "Initial commit"
git remote add origin https://github.com/TU_USUARIO/finance-app.git
git push -u origin main

# 2. En railway.app → New Project → Deploy from GitHub → selecciona el repo
# 3. + New → Database → PostgreSQL   (DATABASE_URL se inyecta automáticamente)
# 4. + New → Database → Redis        (REDIS_URL se inyecta automáticamente)
# 5. Django service → Variables → añadir todas las vars de .env.railway
# 6. Generar SECRET_KEY:
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# 7. Disparar el primer deploy:
git commit --allow-empty -m "Deploy" && git push
```

#### Variables requeridas en Railway

| Variable | Descripción |
|---|---|
| `DJANGO_SECRET_KEY` | 50-char random string |
| `DJANGO_ENV` | `production` |
| `DJANGO_ALLOWED_HOSTS` | e.g. `myapp.up.railway.app` |
| `CSRF_TRUSTED_ORIGINS` | e.g. `https://myapp.up.railway.app` |
| `DATABASE_URL` | Injected automatically by Railway |
| `CACHE_URL` | Copy from Railway's `REDIS_URL` |
| `ANTHROPIC_API_KEY` | Required for AI advisor |
| `DJANGO_SUPERUSER_USERNAME` | Admin username |
| `DJANGO_SUPERUSER_PASSWORD` | Admin password |

Los archivos `railway.toml` y `Dockerfile.railway` ya están incluidos en el proyecto y manejan todo automáticamente: parseo de `DATABASE_URL`, migraciones, collectstatic, y Gunicorn en el puerto dinámico `$PORT`.

---

### Deployment con Docker Compose (VPS propio)

Para desplegar en tu propio servidor (DigitalOcean, Hetzner, etc.) con Docker:

```bash
# 1. Copiar el proyecto al servidor
scp -r finance_app_fixed/ user@tu-servidor:/app/

# 2. En el servidor
cd /app/finance_app_fixed
cp .env.example .env
# Editar .env con valores reales de producción

# 3. Levantar el stack completo
docker compose up -d

# 4. Verificar
docker compose ps
docker compose logs -f web
```

El `docker-compose.yml` incluye: Django + PostgreSQL + Redis + Nginx + Certbot (SSL automático) + Cron worker para recurrentes.

---
### Deployment con Gunicorn

#### 1. Instalar Gunicorn
```bash
pip install gunicorn
```

#### 2. Configurar Systemd (en /etc/systemd/system/gunicorn.service)
```ini
[Unit]
Description=Gunicorn daemon para Finance App
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/finance_app

Environment="PATH=/var/www/finance_app/venv/bin"
ExecStart=/var/www/finance_app/venv/bin/gunicorn \
    --workers 4 \
    --threads 2 \
    --timeout 60 \
    --bind unix:/var/run/gunicorn.sock \
    finance_app.wsgi:application

[Install]
WantedBy=multi-user.target
```

#### 3. Habilitar y Iniciar Servicio
```bash
sudo systemctl daemon-reload
sudo systemctl start gunicorn
sudo systemctl enable gunicorn  # Para arrancar al boot

# Estado
sudo systemctl status gunicorn
sudo journalctl -u gunicorn -n 50  # Ver logs
```

### Configurar Nginx (Reverse Proxy)

#### En /etc/nginx/sites-available/finance_app
```nginx
upstream gunicorn {
    server unix:/var/run/gunicorn.sock fail_timeout=0;
}

server {
    listen 80;
    server_name your_domain.com;
    
    # Redirigir a HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your_domain.com;
    
    # SSL certificates (Let's Encrypt)
    ssl_certificate /etc/letsencrypt/live/your_domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your_domain.com/privkey.pem;
    
    # Seguridad SSL
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # Headers de seguridad
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    client_max_body_size 10M;
    
    location / {
        proxy_pass http://gunicorn;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Archivos estáticos
    location /static/ {
        alias /var/www/finance_app/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
    
    # Media files
    location /media/ {
        alias /var/www/finance_app/media/;
        expires 7d;
    }
}
```

#### Habilitar el sitio
```bash
sudo ln -s /etc/nginx/sites-available/finance_app /etc/nginx/sites-enabled/
sudo nginx -t  # Probar configuración
sudo systemctl restart nginx
```

### SSL con Let's Encrypt

```bash
# Instalar Certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtener certificado
sudo certbot certonly --nginx -d your_domain.com

# Auto-renovación
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer

# Verificar
sudo certbot certificates
```

### Deployment Final

```bash
# 1. Conexión SSH al servidor
ssh user@your_server_ip

# 2. Actualizar código
cd /var/www/finance_app
git pull origin main

# 3. Instalar dependencias
source venv/bin/activate
pip install -r requirements.txt

# 4. Migraciones
python manage.py migrate

# 5. Estáticos
python manage.py collectstatic --noinput

# 6. Reiniciar aplicación
sudo systemctl restart gunicorn

# 7. Verificar
curl https://your_domain.com
```

---

## Monitoreo y Alertas

### Health Check Endpoint

```python
# En finance_app/urls.py
path('health/', HealthCheckView.as_view(), name='health'),

# En core/views.py
from django.http import JsonResponse
from django.views import View
from django.db import connection

class HealthCheckView(View):
    def get(self, request):
        # Verificar conectividad BD
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT 1')
        except Exception as e:
            return JsonResponse(
                {'status': 'error', 'detail': str(e)},
                status=503
            )
        
        return JsonResponse({
            'status': 'ok',
            'database': 'connected',
            'timestamp': now().isoformat()
        })
```

### Monitoring Stack

```bash
# Instalar herramientas
pip install prometheus-django
pip install django-health-check

# metrics en /metrics/
# health check en /ht/

# Enviar a Datadog/New Relic (opcional)
pip install datadog  # Si usas Datadog
```

### Alertas por Email

```python
# settings.py
ADMINS = [('Alert', 'alert@company.com')]

LOGGING = {
    'handlers': {
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
            'include_html': True,
        }
    },
    'loggers': {
        'django': {
            'handlers': ['mail_admins'],
            'level': 'ERROR',
        }
    }
}

# Automático: Django envía email en ERROR/CRITICAL
```

### Alertas por Logs

```bash
# Monitorear errores en tiempo real
tail -f logs/django.log | grep ERROR

# Alertar si hay picos
logwatch --conf=/etc/logwatch/conf/logwatch.conf

# Integración con Sentry (recomendado)
pip install sentry-sdk

# En settings.py
import sentry_sdk
sentry_sdk.init(
    dsn="https://..@sentry.io/...",
    traces_sample_rate=0.1,
    environment="production"
)
```

---

## Troubleshooting Común

### Error: "could not translate host name "postgres" to address"

**Causa**: PostgreSQL no está accesible

**Soluciones**:
```bash
# 1. Verificar si PostgreSQL está corriendo
sudo systemctl status postgresql
sudo systemctl start postgresql

# 2. Verificar conexión
psql -h localhost -U postgres -d postgres
# Si funciona, problema de host en settings

# 3. En settings.py, verificar POSTGRES_HOST
# Cambiar "postgres" por "localhost" o IP real
POSTGRES_HOST=os.environ.get("POSTGRES_HOST", "localhost")

# 4. Probar manualmente
python -c "import psycopg2; conn = psycopg2.connect('dbname=finance_db user=postgres')"
```

### Error: "no such table: users_user"

**Causa**: Base de datos no has migrada

**Soluciones**:
```bash
# 1. Ejecutar migraciones
python manage.py migrate

# 2. Si persiste, revisar estado
python manage.py showmigrations

# 3. Si está corrupta, reset (PELIGRO):
python manage.py migrate users zero  # Revierte a inicial
python manage.py migrate users       # Vuelve a aplicar
```

### Error: "ModuleNotFoundError: No module named 'django'"

**Causa**: Virtual env no activado o dependencias no instaladas

**Soluciones**:
```bash
# 1. Activar venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Verificar instalación
python -c "import django; print(django.VERSION)"
```

### Error: "Secret key too short" o revelación de SECRET

**Causa**: SECRET_KEY débil o expuesto

**Soluciones**:
```bash
# 1. Generar nueva SECRET_KEY
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# 2. Guardar en .env (nunca en código)
DJANGO_SECRET_KEY=tu-nueva-clave-aqui

# 3. Reiniciar aplicación
sudo systemctl restart gunicorn
```

### Error: "Connection refused" (Nginx → Gunicorn)

**Causa**: Socket Unix no exists o permisos incorrectos

**Soluciones**:
```bash
# 1. Verificar gunicorn está corriendo
sudo systemctl status gunicorn

# 2. Ver socket
ls -la /var/run/gunicorn.sock

# 3. Permisos correctos
sudo chown www-data:www-data /var/run/gunicorn.sock
sudo chmod 660 /var/run/gunicorn.sock

# 4. Logs de gunicorn
sudo journalctl -u gunicorn -f
```

### Error: Bitcoin prices not updating

**Causa**: CoinGecko API inaccesible o timeout

**Soluciones**:
```bash
# 1. Probar API manualmente
curl -s "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd"

# 2. Verificar internet en servidor
ping google.com

# 3. Verificar timeout en services.py
# Aumentar timeout: fetch_and_store_btc_price(timeout=10)

# 4. Crear task cron para actualizar
# En shell: python manage.py shell
# >>> from investments.services import fetch_and_store_btc_price
# >>> fetch_and_store_btc_price()

# En crontab:
# */5 * * * * cd /var/www/finance_app && source venv/bin/activate && python manage.py shell -c "from investments.services import fetch_and_store_btc_price; fetch_and_store_btc_price()"
```

### Error: "PermissionError: Permission denied" en collectstatic

**Causa**: Permisos insuficientes en directorio

**Soluciones**:
```bash
# 1. Cambiar propietario
sudo chown -R www-data:www-data /var/www/finance_app

# 2. Permisos correctos
sudo chmod -R 755 /var/www/finance_app
sudo chmod -R 775 /var/www/finance_app/staticfiles

# 3. Ejecutar collectstatic con www-data
sudo -u www-data python manage.py collectstatic --noinput
```

### Error: 404 en /admin/

**Causa**: Django admin no registrado o URLs no configurado

**Soluciones**:
```bash
# 1. Verificar finance_app/urls.py tiene:
# path("admin/", admin.site.urls),

# 2. Verificar migraciones:
python manage.py migrate

# 3. Acceder a:
# http://localhost:8000/admin/
```

### Error: "FATAL: password authentication failed"

**Causa**: Credenciales PostgreSQL incorrectas

**Soluciones**:
```bash
# 1. Verificar credentials en .env
cat .env | grep POSTGRES

# 2. Resetear contraseña (como super user postgres):
sudo -u postgres psql
ALTER USER finance_user WITH PASSWORD 'new_password';
\q

# 3. Actualizar .env con nueva contraseña

# 4. Reiniciar app
sudo systemctl restart gunicorn
```

---

## Recuperación de Desastres

### Plan de Recuperación por Tipo de Fallo

#### 1. Fallo de Aplicación

```bash
# Síntoma: Páginas de error 500

# Diagnóstico
tail -f logs/django.log
sudo journalctl -u gunicorn -f

# Recovery
# 1. Revisar últimos cambios (git)
git log --oneline -n 5

# 2. Si fue cambio reciente, revertir
git revert HEAD

# 3. Reiniciar
python manage.py runserver  # Testing local
sudo systemctl restart gunicorn  # Producción

# 4. Si no funciona, restaurar desde backup
# Ver sección "Backup y Restauración"
```

#### 2. Fallo de Base de Datos

```bash
# Síntoma: Conexión rechazada, tables missing

# Diagnóstico
python manage.py dbshell
SELECT 1;  # Verifica conexión

# Recovery
# 1. Reiniciar PostgreSQL
sudo systemctl restart postgresql

# 2. Si no funciona, restaurar
sudo systemctl stop gunicorn
# Ver "Backup y Restauración"

# 3. Reiniciar aplicación
python manage.py migrate
sudo systemctl start gunicorn
```

#### 3. Fallo de Servidor (Crash/OOM)

```bash
# Síntoma: Servidor no responde

# Diagnóstico
ssh user@server  # Si puedes conectar
free -h          # Ver memoria
df -h            # Ver disco

# Recovery
# 1. Limpiar espacio
rm -rf /tmp/*    # Archivos temp
python manage.py clearsessions  # Sessions antiguas

# 2. Reiniciar servicios
sudo systemctl restart gunicorn
sudo systemctl restart nginx

# 3. Si persiste, reboot
sudo reboot

# 4. Después del reboot:
sudo systemctl restart gunicorn
sudo systemctl restart postgresql
```

#### 4. Compromiso de Seguridad

```bash
# Síntoma: Credenciales expuestas, ataque detectado

# Respuesta inmediata
# 1. CAMBIAR SECRET_KEY
# Ver "Troubleshooting: Secret key too short"

# 2. Resetear contraseñas de users
python manage.py shell
>>> from users.models import User
>>> u = User.objects.get(username='admin')
>>> u.set_password('new_secure_password')
>>> u.save()

# 3. Revisar logs de sospechoso
grep "2026-02-16.*error\|warning" logs/django.log

# 4. Si código comprometido:
git log --all --oneline
git diff <commit_sano>..<commit_sospechoso>
# Revertir si necesario

# 5. Escanear por backdoors
grep -r "eval\|exec" .
grep -r "import os" . --include="*.py"
```

---

## Backup y Restauración

### Estrategia de Backup

```bash
# Daily backup de BD (cron job)
# En /usr/local/bin/backup_finance.sh
#!/bin/bash

BACKUP_DIR="/backups/finance_app"
DB_NAME="finance_db"
DB_USER="finance_user"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/finance_$DATE.sql.gz"

mkdir -p $BACKUP_DIR

# Backup
pg_dump -U $DB_USER $DB_NAME | gzip > $BACKUP_FILE

# Mantener solo últimos 30 días
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete

# Log
echo "Backup completado: $BACKUP_FILE" >> /var/log/backup_finance.log

# En crontab:
# 0 2 * * * /usr/local/bin/backup_finance.sh
```

### Backup Manual

```bash
# Base de datos
pg_dump -U finance_user finance_db > backup_manual.sql

# Con compresión
pg_dump -U finance_user finance_db | gzip > backup_manual.sql.gz

# Archivos de la app
tar -czf backup_app_$(date +%Y%m%d).tar.gz /var/www/finance_app/

# Media files
tar -czf backup_media_$(date +%Y%m%d).tar.gz /var/www/finance_app/media/
```

### Restaurar desde Backup

```bash
# 1. Copiar archivo de backup
scp backup_manual.sql.gz user@server:/tmp/

# 2. Conectarse al servidor
ssh user@server

# 3. Detener aplicación (para no perder datos nuevos)
sudo systemctl stop gunicorn

# 4. Restaurar BD
gunzip < /tmp/backup_manual.sql.gz | psql -U finance_user finance_db

# 5. Restaurar app files (si es necesario)
cd /var/www
tar -xzf /tmp/backup_app_*.tar.gz

# 6. Reiniciar
sudo systemctl start gunicorn

# 7. Verificar
curl https://your_domain.com/health/
```

### Backup Incremental con AWS S3

```bash
# Instalar boto3
pip install boto3

# Script Python (backup_to_s3.py)
import boto3
import subprocess
from datetime import datetime

s3_client = boto3.client('s3')
bucket = 'finance-app-backups'

# Backup BD
backup_name = f"backup_{datetime.now().isoformat()}.sql.gz"
subprocess.run([
    'pg_dump', '-U', 'finance_user', 'finance_db'
], stdout=subprocess.PIPE) | gzip > backup_name

# Upload a S3
s3_client.upload_file(backup_name, bucket, backup_name)

# Cleanup local
import os
os.remove(backup_name)

print(f"Backup {backup_name} subido a S3")

# En crontab:
# 0 3 * * * /var/www/finance_app/venv/bin/python /var/www/finance_app/backup_to_s3.py
```

### Verificar Integridad de Backup

```bash
# 1. Probar restore en ambiente staging
pg_restore -d test_db backup_filename.dump

# 2. Verificar tablas
SELECT COUNT(*) FROM users_user;
SELECT COUNT(*) FROM income_income;
# ... etc para cada tabla

# 3. Verificar datos más nuevo
SELECT MAX(created_at) FROM income_income;

# 4. Si todo OK, guardar como válido
```

---

## Automatización con Celery (Tareas Asincrónicas)

### Configuración Básica

```python
# requirements.txt
celery==5.3.0
redis==5.0.0

# settings.py
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_RESULTS_BACKEND = 'redis://localhost:6379/0'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

# finance_app/celery.py (nuevo archivo)
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finance_app.settings')

app = Celery('finance_app')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Tareas programadas
app.conf.beat_schedule = {
    'fetch-btc-price-every-5-min': {
        'task': 'investments.tasks.fetch_btc_price_task',
        'schedule': crontab(minute='*/5'),  # Cada 5 minutos
    },
    'daily-backup-8am': {
        'task': 'core.tasks.backup_database',
        'schedule': crontab(hour=8, minute=0),  # Cada día a las 8am
    },
}

# investments/tasks.py (nuevo archivo)
from celery import shared_task
from investments.services import fetch_and_store_btc_price

@shared_task
def fetch_btc_price_task():
    """Tarea asincrónica para obtener precio de Bitcoin"""
    return fetch_and_store_btc_price()

# core/tasks.py (nuevo archivo)
from celery import shared_task
import subprocess

@shared_task
def backup_database():
    """Ejecutar backup automático"""
    subprocess.run(['/usr/local/bin/backup_finance.sh'])
```

### Ejecutar Celery

```bash
# Terminal 1: Worker
celery -A finance_app worker -l info

# Terminal 2: Beat (scheduler)
celery -A finance_app beat -l info

# Producción: usar Supervisor o Systemd
```

---

## Referencia rápida — Comandos reales del proyecto

Este proyecto incluye un `Makefile` con todos los comandos necesarios.

```bash
make help              # Ver todos los comandos disponibles
```

### Comandos más usados

```bash
# Desarrollo
make dev               # Servidor de desarrollo (SQLite)
make dev-postgres      # Servidor de desarrollo (PostgreSQL)
make test              # Ejecutar todos los tests
make test-coverage     # Tests + reporte de cobertura
make migrate           # Aplicar migraciones
make demo-data         # Cargar datos de demostración

# Producción Docker
make build             # Construir imágenes
make up                # Iniciar todos los servicios
make down              # Detener todo
make restart           # Reiniciar contenedor web
make logs              # Ver logs en tiempo real
make health            # Verificar estado del sistema
make deploy            # Desplegar nueva versión (pull + build + migrate + restart)

# Backups
make backup            # Crear backup manual de PostgreSQL
make restore FILE=backups/backup_FECHA.sql.gz   # Restaurar backup

# Tareas programadas
make process-recurring              # Generar transacciones recurrentes
make weekly-email                   # Enviar resúmenes semanales
make weekly-email-test USER=admin   # Enviar resumen solo a un usuario
```

### Script de backup automático

El archivo `docker/scripts/backup.sh` gestiona backups con:
- Compresión gzip automática
- Rotación de backups antiguos (configurable con `BACKUP_RETAIN_DAYS`, default: 14 días)
- Upload opcional a S3 (configura `S3_BUCKET` en `.env`)

Para activar backup automático diario (crontab del servidor):
```bash
crontab -e
# Agregar:
0 3 * * * cd /home/financeapp/finance_app && ./docker/scripts/backup.sh >> logs/backup.log 2>&1
```

### Cron jobs de Django (sin Celery)

Este proyecto usa management commands en lugar de Celery para mantener la simplicidad:

```bash
# Transacciones recurrentes — ejecutar diariamente a las 6am
0 6 * * * cd /ruta/proyecto && docker compose exec -T web python manage.py process_recurring

# Resumen semanal por email — lunes a las 8am
0 8 * * 1 cd /ruta/proyecto && docker compose exec -T web python manage.py send_weekly_summary

# Limpiar sesiones expiradas — domingos a las 2am
0 2 * * 0 cd /ruta/proyecto && docker compose exec -T web python manage.py clearsessions
```

### Servidores recomendados por precio/rendimiento

| Proveedor | Plan | RAM | Precio/mes | Ideal para |
|-----------|------|-----|------------|------------|
| **Hetzner** | CX22 | 4 GB | ~$5 | Mejor relación precio |
| DigitalOcean | Basic | 2 GB | $12 | Fácil de usar |
| Vultr | Regular | 2 GB | $12 | Global coverage |
| AWS Lightsail | Bundle | 2 GB | $10 | AWS ecosystem |

---

**Última actualización**: Marzo 2025

