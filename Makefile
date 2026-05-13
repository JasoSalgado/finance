# ─────────────────────────────────────────────────────────────────────────────
# Finance App — Makefile
# Todos los comandos para desarrollo y producción en un solo lugar.
#
# Uso: make <target>
# ─────────────────────────────────────────────────────────────────────────────

.DEFAULT_GOAL := help
.PHONY: help dev prod build up down restart logs shell db-shell migrate \
        test test-coverage lint format collectstatic backup restore \
        superuser demo-data process-recurring weekly-email \
        sentry-check health clean

# ── Variables ────────────────────────────────────────────────────────────────
PYTHON      := python3
MANAGE      := $(PYTHON) manage.py
COMPOSE     := docker compose
DC_PROD     := $(COMPOSE) -f docker-compose.yml
CONTAINER   := finance_app_fixed-web-1

# ─────────────────────────────────────────────────────────────────────────────
# AYUDA
# ─────────────────────────────────────────────────────────────────────────────
help:  ## Muestra esta ayuda
	@echo ""
	@echo "  Finance App — Comandos disponibles"
	@echo "  ──────────────────────────────────"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'
	@echo ""

# ─────────────────────────────────────────────────────────────────────────────
# DESARROLLO LOCAL
# ─────────────────────────────────────────────────────────────────────────────
dev:  ## Inicia el servidor de desarrollo (Django dev server)
	DJANGO_ENV=development $(MANAGE) runserver

dev-postgres:  ## Inicia dev server con PostgreSQL (requiere .env configurado)
	DJANGO_ENV=development USE_SQLITE=False $(MANAGE) runserver

install:  ## Instala dependencias en el virtualenv
	pip install -r requirements.txt

install-dev:  ## Instala dependencias + herramientas de desarrollo
	pip install -r requirements.txt
	pip install django-debug-toolbar coverage ruff

migrate:  ## Aplica migraciones pendientes
	$(MANAGE) migrate

migrations:  ## Genera migraciones nuevas
	$(MANAGE) makemigrations

shell:  ## Abre shell de Django
	$(MANAGE) shell

db-shell:  ## Abre shell de PostgreSQL
	$(MANAGE) dbshell

superuser:  ## Crea superusuario interactivamente
	$(MANAGE) createsuperuser

demo-data:  ## Carga datos de demostración (usuario: demo / demo1234)
	$(MANAGE) load_demo_data --username demo

demo-reset:  ## Limpia y recarga datos de demostración
	$(MANAGE) load_demo_data --username demo --clear

collectstatic:  ## Recolecta archivos estáticos
	$(MANAGE) collectstatic --noinput

check:  ## Verifica la configuración de Django
	$(MANAGE) check --deploy 2>/dev/null || $(MANAGE) check

# ─────────────────────────────────────────────────────────────────────────────
# TESTS
# ─────────────────────────────────────────────────────────────────────────────
test:  ## Ejecuta todos los tests
	$(MANAGE) test --verbosity=2

test-fast:  ## Ejecuta tests sin output detallado
	$(MANAGE) test

test-coverage:  ## Ejecuta tests con reporte de cobertura
	coverage run --source='.' $(MANAGE) test
	coverage report -m
	coverage html
	@echo "Reporte HTML generado en htmlcov/index.html"

test-app:  ## Ejecuta tests de una app específica (ej: make test-app APP=budgets)
	$(MANAGE) test $(APP) --verbosity=2

lint:  ## Revisa el código con ruff
	ruff check .

format:  ## Formatea el código con ruff
	ruff format .

# ─────────────────────────────────────────────────────────────────────────────
# DOCKER — PRODUCCIÓN
# ─────────────────────────────────────────────────────────────────────────────
build:  ## Construye las imágenes Docker
	$(DC_PROD) build

up:  ## Inicia todos los servicios en segundo plano
	$(DC_PROD) up -d

down:  ## Detiene todos los servicios
	$(DC_PROD) down

restart:  ## Reinicia el contenedor web
	$(DC_PROD) restart web

restart-all:  ## Reinicia todos los servicios
	$(DC_PROD) restart

logs:  ## Muestra logs en tiempo real (Ctrl+C para salir)
	$(DC_PROD) logs -f

logs-web:  ## Muestra logs solo del servicio web
	$(DC_PROD) logs -f web

logs-nginx:  ## Muestra logs de Nginx
	$(DC_PROD) logs -f nginx

ps:  ## Estado de los contenedores
	$(DC_PROD) ps

# ─────────────────────────────────────────────────────────────────────────────
# TAREAS PROGRAMADAS
# ─────────────────────────────────────────────────────────────────────────────
process-recurring:  ## Genera transacciones recurrentes de hoy
	$(MANAGE) process_recurring

weekly-email:  ## Envía resumen semanal a todos los usuarios
	$(MANAGE) send_weekly_summary

weekly-email-test:  ## Envía resumen semanal de prueba (ej: make weekly-email-test USER=admin)
	$(MANAGE) send_weekly_summary --username $(USER)

# ─────────────────────────────────────────────────────────────────────────────
# BACKUP Y RESTAURACIÓN
# ─────────────────────────────────────────────────────────────────────────────
backup:  ## Crea backup de PostgreSQL con timestamp
	@echo "Creando backup de la base de datos..."
	@mkdir -p backups
	@$(DC_PROD) exec -T db pg_dump \
		-U $${POSTGRES_USER:-financeapp} \
		$${POSTGRES_DB:-financeapp} \
		| gzip > backups/backup_$$(date +%Y%m%d_%H%M%S).sql.gz
	@echo "✓ Backup guardado en backups/"
	@ls -lh backups/ | tail -3

restore:  ## Restaura un backup (ej: make restore FILE=backups/backup_20250101.sql.gz)
	@if [ -z "$(FILE)" ]; then \
		echo "Error: especifica el archivo con FILE=backups/nombre.sql.gz"; exit 1; \
	fi
	@echo "⚠️  Esto sobreescribirá la base de datos actual. ¿Continuar? [y/N]" && read ans && [ $${ans:-N} = y ]
	@gunzip -c $(FILE) | $(DC_PROD) exec -T db psql \
		-U $${POSTGRES_USER:-financeapp} \
		$${POSTGRES_DB:-financeapp}
	@echo "✓ Restauración completada"

# ─────────────────────────────────────────────────────────────────────────────
# MONITOREO
# ─────────────────────────────────────────────────────────────────────────────
health:  ## Verifica el estado del servidor
	@curl -sf http://localhost/health/ && echo " ✓ App OK" || echo " ✗ App DOWN"
	@curl -sf http://localhost/health/detailed/ | python3 -m json.tool 2>/dev/null || true

sentry-check:  ## Envía un error de prueba a Sentry
	$(MANAGE) shell -c "import sentry_sdk; sentry_sdk.capture_message('Test desde Makefile', 'info'); print('Mensaje enviado a Sentry')"

errors:  ## Muestra los últimos errores en los logs
	@tail -50 logs/errors.log 2>/dev/null || echo "No hay logs de errores locales. Revisa $(DC_PROD) logs web"

# ─────────────────────────────────────────────────────────────────────────────
# DEPLOY
# ─────────────────────────────────────────────────────────────────────────────
deploy:  ## Despliega nueva versión (pull + build + migrate + restart)
	@echo "=== Desplegando Finance App ==="
	git pull origin main
	$(DC_PROD) build web
	$(DC_PROD) run --rm web python manage.py migrate --noinput
	$(DC_PROD) run --rm web python manage.py collectstatic --noinput
	$(DC_PROD) up -d --no-deps web
	@echo "=== ✓ Deploy completado ==="
	@make health

ssl-init:  ## Obtiene certificado SSL de Let's Encrypt (primera vez)
	@echo "Edita docker/nginx/conf.d/app.conf y reemplaza \$${DOMAIN} con tu dominio real primero."
	@echo "Luego ejecuta:"
	@echo "  docker compose run --rm certbot certonly --webroot -w /var/www/certbot -d TU_DOMINIO"

ssl-renew:  ## Renueva certificado SSL manualmente
	$(DC_PROD) run --rm certbot renew

# ─────────────────────────────────────────────────────────────────────────────
# LIMPIEZA
# ─────────────────────────────────────────────────────────────────────────────
clean:  ## Limpia archivos temporales y cache
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .coverage htmlcov/ .pytest_cache/
	@echo "✓ Limpieza completada"

clean-docker:  ## Limpia imágenes y volúmenes Docker no usados
	docker system prune -f
	docker volume prune -f
