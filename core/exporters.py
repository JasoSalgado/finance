# core/exporters.py
"""
Servicio de exportación a Excel (.xlsx) usando openpyxl.
Genera un workbook con múltiples hojas: Resumen, Ingresos, Gastos, Metas, Presupuestos.
"""
import io
from decimal import Decimal
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter


# ─── Paleta de colores ────────────────────────────────────────
CLR_HEADER_BG   = "4F46E5"   # Indigo (encabezados)
CLR_HEADER_FG   = "FFFFFF"
CLR_SUBHEAD_BG  = "E0E7FF"   # Indigo pálido
CLR_SUBHEAD_FG  = "1E1B4B"
CLR_SUCCESS_BG  = "D1FAE5"   # Verde suave
CLR_DANGER_BG   = "FEE2E2"   # Rojo suave
CLR_WARNING_BG  = "FEF3C7"   # Amarillo suave
CLR_ROW_ALT     = "F8F9FA"   # Gris alternado
CLR_BORDER      = "CBD5E1"


def _thin_border():
    s = Side(style="thin", color=CLR_BORDER)
    return Border(left=s, right=s, top=s, bottom=s)


def _header_font(bold=True, size=11, color=CLR_HEADER_FG):
    return Font(name="Arial", bold=bold, size=size, color=color)


def _body_font(size=10):
    return Font(name="Arial", size=size)


def _fill(hex_color):
    return PatternFill("solid", fgColor=hex_color)


def _style_header_row(ws, row, n_cols, bg=CLR_HEADER_BG, fg=CLR_HEADER_FG):
    """Aplica estilo de encabezado a una fila completa."""
    for col in range(1, n_cols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font      = _header_font(color=fg)
        cell.fill      = _fill(bg)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = _thin_border()


def _autofit(ws, min_width=10, max_width=40):
    """Ajusta el ancho de todas las columnas."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, min_width), max_width)


FMT_CURRENCY = '#,##0.00'
FMT_PCT      = '0.0%'
FMT_DATE     = 'YYYY-MM-DD'


# ═══════════════════════════════════════════════════════════════
# Hoja 1: Resumen ejecutivo
# ═══════════════════════════════════════════════════════════════

def _sheet_resumen(wb, context, currency):
    ws = wb.active
    ws.title = "Resumen"
    ws.sheet_view.showGridLines = False

    # Título
    ws.merge_cells("A1:D1")
    c = ws["A1"]
    c.value     = "Resumen Financiero — Finance App"
    c.font      = Font(name="Arial", bold=True, size=14, color=CLR_HEADER_FG)
    c.fill      = _fill(CLR_HEADER_BG)
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 32

    ws["A2"] = f"Generado el {date.today().strftime('%d/%m/%Y')}  |  Moneda: {currency}"
    ws["A2"].font = Font(name="Arial", italic=True, size=9, color="64748B")
    ws.row_dimensions[2].height = 16

    # Subtítulo sección
    ws["A4"] = "Indicador"
    ws["B4"] = "Valor"
    _style_header_row(ws, 4, 2)

    rows = [
        ("Total ingresos",  float(context.get("total_income",   0))),
        ("Total gastos",    float(context.get("total_expenses",  0))),
        ("Balance neto",    float(context.get("balance",         0))),
    ]
    btc = context.get("btc_metrics", {})
    if btc:
        rows += [
            ("BTC en posesión",  float(btc.get("btc_total", 0))),
            ("USD invertido BTC", float(btc.get("total_usd_invertido", 0))),
            ("Valor actual BTC",  float(btc.get("valor_actual") or 0)),
            ("ROI BTC (%)",       float(btc.get("roi") or 0)),
        ]

    for i, (label, value) in enumerate(rows, start=5):
        ws.cell(row=i, column=1, value=label).font = _body_font()
        val_cell = ws.cell(row=i, column=2, value=value)
        val_cell.number_format = FMT_CURRENCY
        val_cell.font = _body_font()
        if i % 2 == 0:
            ws.cell(row=i, column=1).fill = _fill(CLR_ROW_ALT)
            val_cell.fill = _fill(CLR_ROW_ALT)
        # Colorear balance
        if label == "Balance neto":
            val_cell.fill = _fill(CLR_SUCCESS_BG if value >= 0 else CLR_DANGER_BG)
        for col in (1, 2):
            ws.cell(row=i, column=col).border = _thin_border()

    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 18


# ═══════════════════════════════════════════════════════════════
# Hoja 2: Ingresos
# ═══════════════════════════════════════════════════════════════

def _sheet_ingresos(wb, user):
    from income.models import Income
    ws = wb.create_sheet("Ingresos")
    ws.sheet_view.showGridLines = False

    headers = ["Fecha", "Categoría", "Descripción", "Monto"]
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
    _style_header_row(ws, 1, len(headers))

    qs = Income.objects.filter(user=user).order_by("-date")
    total_row = 2
    for i, obj in enumerate(qs, start=2):
        fill = _fill(CLR_ROW_ALT) if i % 2 == 0 else None
        for col, val in enumerate([
            obj.date.strftime("%Y-%m-%d"),
            obj.category or "—",
            obj.description or "—",
            float(obj.amount),
        ], 1):
            c = ws.cell(row=i, column=col, value=val)
            c.font   = _body_font()
            c.border = _thin_border()
            if fill:
                c.fill = fill
        ws.cell(row=i, column=4).number_format = FMT_CURRENCY
        total_row = i + 1

    # Total
    ws.cell(row=total_row, column=3, value="TOTAL").font = _header_font(color=CLR_SUBHEAD_FG)
    ws.cell(row=total_row, column=3).fill = _fill(CLR_SUBHEAD_BG)
    total_cell = ws.cell(row=total_row, column=4,
                         value=f"=SUM(D2:D{total_row - 1})" if total_row > 2 else 0)
    total_cell.number_format = FMT_CURRENCY
    total_cell.font  = _header_font(color=CLR_SUBHEAD_FG)
    total_cell.fill  = _fill(CLR_SUBHEAD_BG)
    total_cell.border = _thin_border()

    _autofit(ws)


# ═══════════════════════════════════════════════════════════════
# Hoja 3: Gastos
# ═══════════════════════════════════════════════════════════════

def _sheet_gastos(wb, user):
    from expenses.models import Expense
    ws = wb.create_sheet("Gastos")
    ws.sheet_view.showGridLines = False

    headers = ["Fecha", "Categoría", "Descripción", "Monto"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h)
    _style_header_row(ws, 1, len(headers))

    qs = Expense.objects.filter(user=user).order_by("-date")
    total_row = 2
    for i, obj in enumerate(qs, start=2):
        fill = _fill(CLR_ROW_ALT) if i % 2 == 0 else None
        for col, val in enumerate([
            obj.date.strftime("%Y-%m-%d"),
            obj.category or "—",
            obj.description or "—",
            float(obj.amount),
        ], 1):
            c = ws.cell(row=i, column=col, value=val)
            c.font   = _body_font()
            c.border = _thin_border()
            if fill:
                c.fill = fill
        ws.cell(row=i, column=4).number_format = FMT_CURRENCY
        total_row = i + 1

    ws.cell(row=total_row, column=3, value="TOTAL").font = _header_font(color=CLR_SUBHEAD_FG)
    ws.cell(row=total_row, column=3).fill = _fill(CLR_SUBHEAD_BG)
    total_cell = ws.cell(row=total_row, column=4,
                         value=f"=SUM(D2:D{total_row - 1})" if total_row > 2 else 0)
    total_cell.number_format = FMT_CURRENCY
    total_cell.font  = _header_font(color=CLR_SUBHEAD_FG)
    total_cell.fill  = _fill(CLR_SUBHEAD_BG)
    total_cell.border = _thin_border()

    _autofit(ws)


# ═══════════════════════════════════════════════════════════════
# Hoja 4: Metas
# ═══════════════════════════════════════════════════════════════

def _sheet_metas(wb, user):
    from goals.models import Goal
    ws = wb.create_sheet("Metas")
    ws.sheet_view.showGridLines = False

    headers = ["Título", "Meta ($)", "Aportado ($)", "Progreso", "Estado"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h)
    _style_header_row(ws, 1, len(headers))

    for i, g in enumerate(Goal.objects.filter(user=user).order_by("title"), start=2):
        pct = float(g.current_amount / g.target_amount) if g.target_amount else 0
        fill = _fill(CLR_SUCCESS_BG) if g.is_completed else (_fill(CLR_ROW_ALT) if i % 2 == 0 else None)
        data = [g.title, float(g.target_amount), float(g.current_amount), pct,
                "✓ Completada" if g.is_completed else "En progreso"]
        for col, val in enumerate(data, 1):
            c = ws.cell(row=i, column=col, value=val)
            c.font   = _body_font()
            c.border = _thin_border()
            if fill:
                c.fill = fill
        ws.cell(row=i, column=2).number_format = FMT_CURRENCY
        ws.cell(row=i, column=3).number_format = FMT_CURRENCY
        ws.cell(row=i, column=4).number_format = FMT_PCT

    _autofit(ws)


# ═══════════════════════════════════════════════════════════════
# Hoja 5: Presupuestos
# ═══════════════════════════════════════════════════════════════

def _sheet_presupuestos(wb, user):
    from budgets.services import get_current_month_budgets
    ws = wb.create_sheet("Presupuestos")
    ws.sheet_view.showGridLines = False

    headers = ["Categoría", "Límite ($)", "Gastado ($)", "Restante ($)", "% Usado", "Estado"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h)
    _style_header_row(ws, 1, len(headers))

    status_colors = {"ok": CLR_SUCCESS_BG, "warning": CLR_WARNING_BG, "danger": CLR_DANGER_BG}

    for i, item in enumerate(get_current_month_budgets(user), start=2):
        bg   = status_colors.get(item["status"], CLR_ROW_ALT)
        data = [
            item["budget"].category,
            float(item["budget"].amount),
            float(item["spent"]),
            float(item["remaining"]),
            item["pct_real"] / 100,
            {"ok": "OK", "warning": "⚠ Cerca del límite", "danger": "✗ Superado"}.get(item["status"], ""),
        ]
        for col, val in enumerate(data, 1):
            c = ws.cell(row=i, column=col, value=val)
            c.font   = _body_font()
            c.fill   = _fill(bg)
            c.border = _thin_border()
        for col in (2, 3, 4):
            ws.cell(row=i, column=col).number_format = FMT_CURRENCY
        ws.cell(row=i, column=5).number_format = FMT_PCT

    _autofit(ws)


# ═══════════════════════════════════════════════════════════════
# Función principal pública
# ═══════════════════════════════════════════════════════════════

def export_to_xlsx(user, context: dict) -> io.BytesIO:
    """
    Genera el workbook completo y lo retorna como BytesIO.
    Listo para servir como HttpResponse.
    """
    currency = getattr(user, "currency", "USD")

    wb = Workbook()
    _sheet_resumen(wb, context, currency)
    _sheet_ingresos(wb, user)
    _sheet_gastos(wb, user)
    _sheet_metas(wb, user)
    _sheet_presupuestos(wb, user)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf
