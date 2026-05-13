# investments/services.py
"""
Servicios para la gestión de inversiones en Bitcoin.

Este módulo centraliza TODA la lógica de negocio relacionada con:
- Cálculo de totales BTC
- Cálculo de USD invertido
- Precio promedio
- ROI y valor actual
- Integración con API externa (CoinGecko)
- Creación de transacciones con validaciones
- Cálculo FIFO de ganancias

La vista y los formularios NO deben contener lógica de negocio.
"""

from decimal import Decimal, DivisionByZero
from django.db import transaction, models
from django.core.exceptions import ValidationError
from datetime import datetime, timedelta
from .models import BitcoinTransaction, BitcoinMarketPrice
import requests


# ============================================================
# 1. Totales BTC
# ============================================================

def get_user_btc_totals(user):
    """
    Retorna:
    - btc_total: BTC actuales del usuario
    - total_buy_btc: BTC comprados
    - total_sell_btc: BTC vendidos
    """
    qs = BitcoinTransaction.objects.filter(user=user)

    total_buy_btc = qs.filter(
        transaction_type=BitcoinTransaction.BUY
    ).aggregate(total=models.Sum("btc_amount"))["total"] or Decimal("0")

    total_sell_btc = qs.filter(
        transaction_type=BitcoinTransaction.SELL
    ).aggregate(total=models.Sum("btc_amount"))["total"] or Decimal("0")

    btc_total = total_buy_btc - total_sell_btc

    return btc_total, total_buy_btc, total_sell_btc


# ============================================================
# 2. USD invertido
# ============================================================

def get_total_usd_invested(user):
    """
    Retorna el total USD invertido (incluye comisiones).
    Solo considera compras.
    """
    qs = BitcoinTransaction.objects.filter(
        user=user,
        transaction_type=BitcoinTransaction.BUY
    )

    total = qs.aggregate(
        total=models.Sum(models.F("usd_amount") + models.F("commission_usd"))
    )["total"] or Decimal("0")

    return total


# ============================================================
# 3. Precio promedio
# ============================================================

def get_average_price(user):
    """
    Calcula el precio promedio de compra del usuario.
    Lanza DivisionByZero si no hay BTC actual.
    """
    btc_total, _, _ = get_user_btc_totals(user)
    total_usd = get_total_usd_invested(user)

    if btc_total <= Decimal("0"):
        raise DivisionByZero("No hay BTC actual para calcular precio promedio.")

    return (total_usd / btc_total).quantize(Decimal("0.01"))


# ============================================================
# 4. Precio actual desde API
# ============================================================

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin&vs_currencies=usd"
)

def get_current_btc_price():
    """
    Retorna el último precio almacenado en la base de datos.
    """
    last = BitcoinMarketPrice.objects.order_by("-fetched_at").first()
    return last.price_usd if last else None


def fetch_and_store_btc_price(timeout=5):
    """
    Llama a la API de CoinGecko y almacena el precio.
    Retorna el objeto creado o None si falla.
    """
    try:
        resp = requests.get(COINGECKO_URL, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()

        price = Decimal(str(data["bitcoin"]["usd"]))

    except Exception:
        # No romper la app si falla la API; hacer logging para diagnóstico
        import logging
        logger = logging.getLogger(__name__)
        logger.exception("Error consultando CoinGecko para precio BTC")
        return None

    obj = BitcoinMarketPrice.objects.create(price_usd=price)
    cleanup_old_btc_prices()
    return obj


def cleanup_old_btc_prices(keep_last=500):
    """
    Elimina registros antiguos de BitcoinMarketPrice conservando los más recientes.
    Se recomienda llamar periódicamente (ej. en un cron job o señal post_save).
    """
    total = BitcoinMarketPrice.objects.count()
    if total > keep_last:
        ids_to_keep = list(
            BitcoinMarketPrice.objects.order_by("-fetched_at")
            .values_list("id", flat=True)[:keep_last]
        )
        BitcoinMarketPrice.objects.exclude(id__in=ids_to_keep).delete()


# ============================================================
# 5. Métricas completas del portafolio
# ============================================================

def get_portfolio_metrics(user):
    """
    Retorna un diccionario consistente y seguro con:

    {
        "btc_total": Decimal,
        "total_usd_invertido": Decimal,
        "precio_promedio": Decimal | None,
        "valor_actual": Decimal | None,
        "roi": Decimal | None,
        "precio_actual": Decimal | None,
    }

    Siempre retorna todas las claves, incluso si hay errores.
    """

    try:
        btc_total, _, _ = get_user_btc_totals(user)
        total_usd_invertido = get_total_usd_invested(user)
        precio_actual = get_current_btc_price()

        # Precio promedio
        try:
            precio_promedio = (
                get_average_price(user) if btc_total > 0 else None
            )
        except Exception:
            precio_promedio = None

        # Valor actual
        valor_actual = (
            (btc_total * precio_actual).quantize(Decimal("0.01"))
            if precio_actual and btc_total > 0
            else None
        )

        # ROI
        roi = (
            ((valor_actual - total_usd_invertido) / total_usd_invertido * Decimal("100"))
            .quantize(Decimal("0.01"))
            if valor_actual and total_usd_invertido > 0
            else None
        )

        return {
            "btc_total": btc_total,
            "total_usd_invertido": total_usd_invertido,
            "precio_promedio": precio_promedio,
            "valor_actual": valor_actual,
            "roi": roi,
            "precio_actual": precio_actual,
        }

    except Exception:
        # Fallback seguro
        return {
            "btc_total": Decimal("0"),
            "total_usd_invertido": Decimal("0"),
            "precio_promedio": None,
            "valor_actual": None,
            "roi": None,
            "precio_actual": None,
        }


# ============================================================
# 6. Crear transacción BTC
# ============================================================

@transaction.atomic
def create_btc_transaction(
    user,
    transaction_type,
    usd_amount,
    btc_amount,
    commission_usd,
    btc_price,
    date
):
    """
    Crea una transacción BTC con validaciones internas.
    La vista NO debe validar nada.
    """

    usd_amount = Decimal(usd_amount)
    btc_amount = Decimal(btc_amount)
    commission_usd = Decimal(commission_usd)

    # Validaciones básicas
    if usd_amount <= 0:
        raise ValidationError("El monto USD debe ser positivo.")

    if btc_amount <= 0:
        raise ValidationError("El monto BTC debe ser positivo.")

    if commission_usd < 0:
        raise ValidationError("La comisión no puede ser negativa.")

    # Validación de venta
    if transaction_type == BitcoinTransaction.SELL:
        btc_total, _, _ = get_user_btc_totals(user)
        if btc_amount > btc_total:
            raise ValidationError("No puedes vender más BTC de los que posees.")

    # Crear transacción
    tx = BitcoinTransaction.objects.create(
        user=user,
        transaction_type=transaction_type,
        usd_amount=usd_amount,
        btc_amount=btc_amount,
        commission_usd=commission_usd,
        btc_price_at_transaction=btc_price,
        date=date,
    )

    return tx


# ============================================================
# 7. FIFO (ganancias)
# ============================================================

def calculate_fifo_profit(user_or_transactions):
    """
    Calcula ganancias usando FIFO.
    Acepta user o QuerySet/lista de transacciones.
    Retorna un Decimal.
    """
    
    # Determinar si recibimos user o transacciones (lista o QuerySet)
    if isinstance(user_or_transactions, list) or hasattr(user_or_transactions, 'filter'):
        # Es una lista o QuerySet
        transactions = user_or_transactions
        if isinstance(transactions, list):
            buys = sorted([t for t in transactions if t.transaction_type == BitcoinTransaction.BUY], key=lambda t: (t.date, t.id))
            sells = sorted([t for t in transactions if t.transaction_type == BitcoinTransaction.SELL], key=lambda t: (t.date, t.id))
        else:
            buys = list(transactions.filter(transaction_type=BitcoinTransaction.BUY).order_by("date", "id"))
            sells = list(transactions.filter(transaction_type=BitcoinTransaction.SELL).order_by("date", "id"))
    else:
        # Es un user, consultar las transacciones
        user = user_or_transactions
        buys = list(
            BitcoinTransaction.objects.filter(
                user=user,
                transaction_type=BitcoinTransaction.BUY
            ).order_by("date", "id")
        )
        sells = list(BitcoinTransaction.objects.filter(
            user=user,
            transaction_type=BitcoinTransaction.SELL
        ).order_by("date", "id"))

    buy_lots = [
        {
            "remaining_btc": b.btc_amount,
            "unit_cost_usd": (b.usd_amount + b.commission_usd) / b.btc_amount,
        }
        for b in buys
    ]

    total_profit = Decimal("0")

    for s in sells:
        btc_to_match = s.btc_amount
        cost_fifo = Decimal("0")

        while btc_to_match > 0 and buy_lots:
            lot = buy_lots[0]
            take = min(btc_to_match, lot["remaining_btc"])

            cost_fifo += take * lot["unit_cost_usd"]
            lot["remaining_btc"] -= take
            btc_to_match -= take

            if lot["remaining_btc"] <= 0:
                buy_lots.pop(0)

        usd_received = s.usd_amount - s.commission_usd
        total_profit += usd_received - cost_fifo

    return total_profit

# ============================================================
# NUEVAS FUNCIONES PARA EXPORTACIÓN Y ANÁLISIS
# ============================================================

def get_filtered_transactions(user, transaction_type=None, date_from=None, date_to=None):
    """
    Retorna transacciones filtradas por usuario, tipo y rango de fechas.
    """
    qs = BitcoinTransaction.objects.filter(user=user).order_by('-date', '-created_at')
    
    if transaction_type and transaction_type != 'ALL':
        qs = qs.filter(transaction_type=transaction_type)
    
    if date_from:
        qs = qs.filter(date__gte=date_from)
    
    if date_to:
        qs = qs.filter(date__lte=date_to)
    
    return qs


def analyze_btc_transactions(user, transactions=None):
    """
    Realiza análisis completo de transacciones:
    - Total invertido
    - Total BTC comprado/vendido
    - Ganancias/pérdidas
    - Precio promedio
    - ROI realizado
    
    Acepta QuerySet o lista de transacciones.
    """
    if transactions is None:
        transactions = BitcoinTransaction.objects.filter(user=user)
    
    # Manejar tanto QuerySets como listas
    is_list = isinstance(transactions, list)
    
    if is_list:
        buys = [t for t in transactions if t.transaction_type == BitcoinTransaction.BUY]
        sells = [t for t in transactions if t.transaction_type == BitcoinTransaction.SELL]
        
        # Totales para listas
        total_usd_invested = sum(Decimal(str(t.usd_amount)) for t in buys) or Decimal('0')
        total_btc_bought = sum(Decimal(str(t.btc_amount)) for t in buys) or Decimal('0')
        total_btc_sold = sum(Decimal(str(t.btc_amount)) for t in sells) or Decimal('0')
        total_commissions = sum(Decimal(str(t.commission_usd)) for t in transactions) or Decimal('0')
    else:
        buys = transactions.filter(transaction_type=BitcoinTransaction.BUY)
        sells = transactions.filter(transaction_type=BitcoinTransaction.SELL)
        
        # Totales para QuerySets
        total_usd_invested = buys.aggregate(t=models.Sum('usd_amount'))['t'] or Decimal('0')
        total_btc_bought = buys.aggregate(t=models.Sum('btc_amount'))['t'] or Decimal('0')
        total_btc_sold = sells.aggregate(t=models.Sum('btc_amount'))['t'] or Decimal('0')
        total_commissions = transactions.aggregate(t=models.Sum('commission_usd'))['t'] or Decimal('0')
    
    btc_remaining = total_btc_bought - total_btc_sold
    
    # Precio promedio
    if total_btc_bought > 0:
        avg_buy_price = total_usd_invested / total_btc_bought
    else:
        avg_buy_price = Decimal('0')
    
    # Ganancias/pérdidas realizadas (FIFO)
    realized_profit = calculate_fifo_profit(transactions)
    
    # USD total invertido (incluyendo comisiones)
    total_invested_with_commissions = total_usd_invested + total_commissions
    
    return {
        'total_usd_invested': total_usd_invested,
        'total_btc_bought': total_btc_bought,
        'total_btc_sold': total_btc_sold,
        'btc_remaining': btc_remaining,
        'avg_buy_price': avg_buy_price,
        'realized_profit': realized_profit,
        'total_commissions': total_commissions,
        'total_invested_with_commissions': total_invested_with_commissions,
        'transaction_count': len(transactions),
    }


def generate_portfolio_analysis(user, analysis_data, current_price):
    """
    Genera análisis descriptivo para usuarios inexpertos.
    Retorna texto explicativo sobre ganancias/pérdidas y situación del portafolio.
    """
    btc_remaining = analysis_data['btc_remaining']
    realized_profit = analysis_data['realized_profit']
    total_invested = analysis_data['total_invested_with_commissions']
    
    # Valor actual del portafolio
    unrealized_value = btc_remaining * current_price if btc_remaining > 0 else Decimal('0')
    unrealized_profit = unrealized_value - (analysis_data['total_usd_invested'] - analysis_data['realized_profit'])
    
    total_profit = realized_profit + unrealized_profit
    
    # Determinar situación
    if total_profit > 0:
        status = "GANANCIA"
        emoji = "📈"
        roi = (total_profit / total_invested * 100) if total_invested > 0 else Decimal('0')
    elif total_profit < 0:
        status = "PÉRDIDA"
        emoji = "📉"
        roi = (total_profit / total_invested * 100) if total_invested > 0 else Decimal('0')
    else:
        status = "BREAK EVEN"
        emoji = "➡️"
        roi = Decimal('0')
    
    description = f"""
{emoji} SITUACIÓN GENERAL: {status}

Tienes {analysis_data['btc_remaining']} BTC en tu portafolio.

Has invertido un total de ${total_invested:.2f} USD (incluyendo comisiones).

• Ganancias realizadas (vendidas): ${realized_profit:.2f}
• Ganancias no realizadas (BTC actual): ${unrealized_profit:.2f}
• GANANCIA/PÉRDIDA TOTAL: ${total_profit:.2f}
• ROI: {roi:.2f}%

Precio de compra promedio: ${analysis_data['avg_buy_price']:.2f} por BTC
Precio actual: ${current_price:.2f} por BTC
Diferencia: ${(current_price - analysis_data['avg_buy_price']):.2f} por BTC
    """.strip()
    
    return description, status, total_profit, roi