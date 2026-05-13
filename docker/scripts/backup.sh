#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
# Finance App — Script de backup automático de PostgreSQL
#
# Crea un dump comprimido con timestamp, rota backups antiguos,
# y opcionalmente sube a S3 compatible (AWS S3, Cloudflare R2, MinIO).
#
# Uso manual:
#   ./docker/scripts/backup.sh
#
# Cron (diario a las 3am en el servidor):
#   0 3 * * * /ruta/al/proyecto/docker/scripts/backup.sh >> /ruta/logs/backup.log 2>&1
#
# Variables de entorno necesarias (carga desde .env automáticamente):
#   POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT
#   BACKUP_RETAIN_DAYS  (default: 14)
#   BACKUP_DIR          (default: ./backups)
#   S3_BUCKET           (opcional, para subir a S3)
#   S3_PREFIX           (opcional, prefijo en el bucket, default: finance-app/backups)
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

# ── Cargar variables de entorno ──────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

if [ -f "$PROJECT_ROOT/.env" ]; then
    set -a
    source "$PROJECT_ROOT/.env"
    set +a
fi

# ── Configuración ────────────────────────────────────────────────────────────
POSTGRES_DB="${POSTGRES_DB:-financeapp}"
POSTGRES_USER="${POSTGRES_USER:-financeapp}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-}"
POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
BACKUP_RETAIN_DAYS="${BACKUP_RETAIN_DAYS:-14}"
BACKUP_DIR="${BACKUP_DIR:-$PROJECT_ROOT/backups}"
S3_BUCKET="${S3_BUCKET:-}"
S3_PREFIX="${S3_PREFIX:-finance-app/backups}"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_${TIMESTAMP}.sql.gz"

# ── Colores ──────────────────────────────────────────────────────────────────
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()   { echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $*"; }
warn()  { echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARN:${NC} $*"; }
error() { echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $*"; }

# ── Crear directorio de backups ──────────────────────────────────────────────
mkdir -p "$BACKUP_DIR"

log "=== Finance App Backup ==="
log "Base de datos: $POSTGRES_DB @ $POSTGRES_HOST:$POSTGRES_PORT"
log "Destino: $BACKUP_FILE"

# ── Crear backup ─────────────────────────────────────────────────────────────
START_TIME=$(date +%s)

PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
    --host="$POSTGRES_HOST" \
    --port="$POSTGRES_PORT" \
    --username="$POSTGRES_USER" \
    --dbname="$POSTGRES_DB" \
    --no-password \
    --format=plain \
    --verbose \
    2>/dev/null \
    | gzip --best > "$BACKUP_FILE"

if [ $? -ne 0 ] || [ ! -s "$BACKUP_FILE" ]; then
    error "El backup falló o el archivo está vacío."
    rm -f "$BACKUP_FILE"
    exit 1
fi

END_TIME=$(date +%s)
ELAPSED=$((END_TIME - START_TIME))
SIZE=$(du -sh "$BACKUP_FILE" | cut -f1)

log "✓ Backup completado en ${ELAPSED}s — Tamaño: ${SIZE}"

# ── Subir a S3 (si está configurado) ─────────────────────────────────────────
if [ -n "$S3_BUCKET" ]; then
    if command -v aws &>/dev/null; then
        S3_KEY="$S3_PREFIX/$(basename "$BACKUP_FILE")"
        log "Subiendo a s3://$S3_BUCKET/$S3_KEY ..."
        if aws s3 cp "$BACKUP_FILE" "s3://$S3_BUCKET/$S3_KEY" --quiet; then
            log "✓ Backup subido a S3"
        else
            warn "No se pudo subir a S3. El backup local sigue disponible."
        fi
    else
        warn "S3_BUCKET definido pero 'aws' CLI no está instalado. Saltando upload."
    fi
fi

# ── Rotar backups locales antiguos ───────────────────────────────────────────
log "Rotando backups con más de $BACKUP_RETAIN_DAYS días..."
DELETED=$(find "$BACKUP_DIR" -name "backup_*.sql.gz" -mtime "+$BACKUP_RETAIN_DAYS" -delete -print | wc -l)
if [ "$DELETED" -gt 0 ]; then
    log "✓ $DELETED backup(s) eliminado(s)"
fi

# ── Listado final ─────────────────────────────────────────────────────────────
log "Backups disponibles:"
ls -lh "$BACKUP_DIR"/backup_*.sql.gz 2>/dev/null | awk '{print "  " $5 "  " $9}' || true

log "=== Backup finalizado correctamente ==="
