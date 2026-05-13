# core/importers.py
"""
Importador de transacciones desde CSV.

Soporta dos modos según la columna 'tipo':
  - Ingresos/Gastos: tipo = income/expense/ingreso/gasto
  - BTC:             tipo = btc/bitcoin/buy/sell/compra/venta

Formato ingresos/gastos:
    tipo,monto,categoria,descripcion,fecha
    income,1500.00,Salario,Pago mensual,2025-01-15
    expense,320.50,Comida,Super del mes,2025-01-20

Formato BTC:
    tipo,btc_monto,precio_usd,usd_monto,comision,fecha
    buy,0.05,28000,,10,2025-01-10
    sell,0.02,42000,,8,2025-06-01

  - tipo:      buy/sell/compra/venta/btc_buy/btc_sell
  - btc_monto: cantidad de BTC (ej: 0.05)
  - precio_usd: precio de BTC al momento de la transacción (ej: 28000)
  - usd_monto: monto total en USD (opcional — se calcula como btc_monto * precio si está vacío)
  - comision:  comisión en USD (opcional, default 0)
  - fecha:     YYYY-MM-DD
"""

import csv
import io
import logging
from datetime import date
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

INCOME_KEYWORDS  = {"income", "ingreso", "ingresos"}
EXPENSE_KEYWORDS = {"expense", "gasto", "gastos", "egreso", "egresos"}
BTC_BUY_KEYWORDS  = {"buy", "compra", "btc_buy", "bitcoin_buy", "btc_compra"}
BTC_SELL_KEYWORDS = {"sell", "venta", "btc_sell", "bitcoin_sell", "btc_venta"}
BTC_KEYWORDS = BTC_BUY_KEYWORDS | BTC_SELL_KEYWORDS | {"btc", "bitcoin"}


def _parse_date(value: str):
    """Intenta parsear una fecha en varios formatos."""
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _parse_decimal(value: str) -> Decimal | None:
    """Parsea un decimal limpiando comas."""
    try:
        v = Decimal(value.replace(",", "").strip())
        return v if v > 0 else None
    except (InvalidOperation, AttributeError):
        return None


def import_transactions_from_csv(file_obj, user) -> dict:
    """
    Importa transacciones (income/expense/BTC) desde un archivo CSV.

    Detección automática (dos niveles):
    1. Por columnas del encabezado: si el CSV tiene 'btc_monto' o 'btc_amount'
       → todas las filas son BTC, ignorando el valor de 'tipo'.
    2. Por valor de la columna 'tipo' fila a fila:
       buy/sell → BTC | income/expense → ingreso/gasto
    """
    from core.utils import invalidate_dashboard_cache

    created = 0
    skipped = 0
    errors  = []
    had_btc = False

    try:
        raw = file_obj.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")

        reader = csv.DictReader(io.StringIO(text))

        if reader.fieldnames is None:
            return {"created": 0, "skipped": 0, "errors": ["El archivo CSV está vacío o no tiene encabezado."]}

        # ── Detección por encabezado ──────────────────────────
        fieldnames_lower = {f.strip().lower() for f in reader.fieldnames}
        BTC_HEADER_COLS  = {"btc_monto", "btc_amount", "btc_qty", "precio_usd", "price_usd"}
        is_btc_file = bool(BTC_HEADER_COLS & fieldnames_lower)  # intersección no vacía

        for row_num, row in enumerate(reader, start=2):
            row = {k.strip().lower(): (v.strip() if v else "") for k, v in row.items()}

            if is_btc_file:
                # Archivo BTC: inferir buy/sell desde 'tipo', default 'buy'
                tipo = row.get("tipo", row.get("type", "buy")).lower().strip()
                if tipo not in BTC_BUY_KEYWORDS and tipo not in BTC_SELL_KEYWORDS:
                    tipo = "buy"  # default seguro si la columna tipo no existe o tiene otro valor
                result = _process_btc_row(row, row_num, tipo, user)
                if result is True:
                    had_btc = True
            else:
                # Archivo income/expense: enrutar por valor de tipo
                tipo = row.get("tipo", row.get("type", "")).lower().strip()
                if tipo in BTC_BUY_KEYWORDS or tipo in BTC_SELL_KEYWORDS:
                    result = _process_btc_row(row, row_num, tipo, user)
                    if result is True:
                        had_btc = True
                elif tipo in INCOME_KEYWORDS or tipo in EXPENSE_KEYWORDS:
                    result = _process_income_expense_row(row, row_num, tipo, user)
                else:
                    errors.append(f"Fila {row_num}: tipo inválido '{tipo}'. Usa 'income', 'expense', 'buy' o 'sell'.")
                    skipped += 1
                    continue

            if result is True:
                created += 1
            else:
                errors.append(result)
                skipped += 1

    except Exception as e:
        logger.error("Error procesando CSV: %s", e, exc_info=True)
        errors.append(f"Error al leer el archivo: {e}")

    if created:
        invalidate_dashboard_cache(user)

    logger.info("CSV import para usuario %s: %d creadas, %d omitidas, %d errores",
                user.id, created, skipped, len(errors))
    return {"created": created, "skipped": skipped, "errors": errors, "_had_btc": had_btc}


def _process_income_expense_row(row, row_num, tipo, user):
    """Procesa una fila de ingreso o gasto. Retorna True si OK, o mensaje de error."""
    from income.models import Income
    from expenses.models import Expense

    is_income = tipo in INCOME_KEYWORDS

    raw_amount = row.get("monto", row.get("amount", ""))
    amount = _parse_decimal(raw_amount)
    if amount is None:
        return f"Fila {row_num}: monto inválido '{raw_amount}'."

    category    = row.get("categoria", row.get("category", "Sin categoría")) or "Sin categoría"
    description = row.get("descripcion", row.get("description", ""))
    raw_date    = row.get("fecha", row.get("date", ""))
    tx_date     = _parse_date(raw_date)

    if tx_date is None:
        return f"Fila {row_num}: fecha inválida '{raw_date}' (usa YYYY-MM-DD)."
    if tx_date > date.today():
        return f"Fila {row_num}: fecha futura no permitida ({tx_date})."

    try:
        if is_income:
            Income.objects.create(user=user, amount=amount, category=category,
                                  description=description, date=tx_date)
        else:
            Expense.objects.create(user=user, amount=amount, category=category,
                                   description=description, date=tx_date)
        return True
    except Exception as e:
        return f"Fila {row_num}: error al guardar — {e}"


def _process_btc_row(row, row_num, tipo, user):
    """
    Procesa una fila de transacción BTC. Retorna True si OK, o mensaje de error.

    Columnas esperadas:
      btc_monto  (o btc_amount): cantidad de BTC
      precio_usd (o price_usd):  precio de BTC al momento
      usd_monto  (o usd_amount): monto USD total (opcional, calculado si falta)
      comision   (o commission): comisión en USD (opcional)
      fecha      (o date):       fecha YYYY-MM-DD
    """
    from investments.models import BitcoinTransaction

    tx_type = "BUY" if tipo in BTC_BUY_KEYWORDS else "SELL"

    # BTC amount
    raw_btc = row.get("btc_monto", row.get("btc_amount", row.get("btc", "")))
    btc_amount = _parse_decimal(raw_btc)
    if btc_amount is None:
        return f"Fila {row_num}: btc_monto inválido '{raw_btc}'. Debe ser un número positivo (ej: 0.05)."

    # Precio BTC en USD
    raw_price = row.get("precio_usd", row.get("price_usd", row.get("precio", row.get("price", ""))))
    btc_price = _parse_decimal(raw_price)
    if btc_price is None:
        return f"Fila {row_num}: precio_usd inválido '{raw_price}'. Necesitas el precio de BTC en esa fecha."

    # USD total (opcional — se calcula)
    raw_usd = row.get("usd_monto", row.get("usd_amount", row.get("usd", "")))
    usd_amount = _parse_decimal(raw_usd) if raw_usd else None
    if usd_amount is None:
        usd_amount = (btc_amount * btc_price).quantize(Decimal("0.01"))

    # Comisión (opcional)
    raw_commission = row.get("comision", row.get("commission", "0"))
    try:
        commission = Decimal(raw_commission.replace(",", "") or "0")
        if commission < 0:
            commission = Decimal("0")
    except InvalidOperation:
        commission = Decimal("0")

    # Fecha
    raw_date = row.get("fecha", row.get("date", ""))
    tx_date  = _parse_date(raw_date)
    if tx_date is None:
        return f"Fila {row_num}: fecha inválida '{raw_date}' (usa YYYY-MM-DD)."
    if tx_date > date.today():
        return f"Fila {row_num}: fecha futura no permitida ({tx_date})."

    try:
        BitcoinTransaction.objects.create(
            user=user,
            transaction_type=tx_type,
            btc_amount=btc_amount,
            usd_amount=usd_amount,
            btc_price_at_transaction=btc_price,
            commission_usd=commission,
            date=tx_date,
        )
        return True
    except Exception as e:
        return f"Fila {row_num}: error al guardar BTC — {e}"


def import_btc_from_csv(file_obj, user) -> dict:
    """
    Atajo para importar solo transacciones BTC desde CSV dedicado.
    Acepta archivos sin columna 'tipo' si todas son del mismo tipo (buy/sell).
    """
    created = 0
    skipped = 0
    errors  = []
    had_btc = False

    try:
        raw = file_obj.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")

        reader = csv.DictReader(io.StringIO(text))

        if reader.fieldnames is None:
            return {"created": 0, "skipped": 0, "errors": ["El archivo CSV está vacío."]}

        for row_num, row in enumerate(reader, start=2):
            row = {k.strip().lower(): (v.strip() if v else "") for k, v in row.items()}
            tipo = row.get("tipo", row.get("type", "buy")).lower()
            result = _process_btc_row(row, row_num, tipo, user)
            if result is True:
                created += 1
            else:
                errors.append(result)
                skipped += 1

    except Exception as e:
        errors.append(f"Error al leer el archivo: {e}")

    from core.utils import invalidate_dashboard_cache
    if created:
        invalidate_dashboard_cache(user)

    return {"created": created, "skipped": skipped, "errors": errors}

