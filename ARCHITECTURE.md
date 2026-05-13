# Arquitectura Técnica y Guía de Desarrollo

## Tabla de Contenidos
1. [Visión General de Arquitectura](#visión-general-de-arquitectura)
2. [Stack Tecnológico](#stack-tecnológico)
3. [Flujo de Datos](#flujo-de-datos)
4. [Patrones de Diseño](#patrones-de-diseño)
5. [Guía para Nuevos Desarrolladores](#guía-para-nuevos-desarrolladores)
6. [Estructura de una Nueva Feature](#estructura-de-una-nueva-feature)
7. [Testing y Calidad](#testing-y-calidad)
8. [Performance y Optimización](#performance-y-optimización)

---

## Visión General de Arquitectura

### Diagrama Conceptual

```
┌─────────────────────────────────────────────────────────────┐
│                      FRONTEND (HTML/CSS/JS)                 │
│                  (templates en cada app)                     │
└────────────────────────┬────────────────────────────────────┘
                         │ HTTP Requests
┌────────────────────────▼────────────────────────────────────┐
│                   Django URL Router                          │
│          (finance_app/urls.py + app/urls.py)                │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   Django Views Layer                         │
│  (Maneja lógica HTTP, redirecciones, renderizado)           │
│        - users/views.py  (Autenticación)                    │
│        - dashboard/views.py (Panel)                         │
│        - income/views.py, expenses/views.py, etc.           │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   Django Services Layer                      │
│  (Lógica de negocio, cálculos, integraciones)               │
│        - investments/services.py (Cálculos BTC)             │
│        - goals/services.py (Progreso metas)                 │
│        - dashboard/services.py (Contexto)                   │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   Django ORM Models                          │
│  (Abstracción de base de datos)                             │
│        - User, Income, Expense, BitcoinTransaction, etc.    │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                   PostgreSQL Database                        │
│  (Almacenamiento persistente de datos)                      │
└─────────────────────────────────────────────────────────────┘

También integra:
  - CoinGecko API (para precios de Bitcoin)
  - Django Cache Framework (para performance)
```

### Componentes Principales

```
Finance App
│
├── Capa de Presentación (Frontend)
│   ├── Templates base (base.html)
│   ├── Templates de apps
│   └── Static files (CSS, JS)
│
├── Capa de Enrutamiento
│   ├── finance_app/urls.py (router principal)
│   └── {app}/urls.py (routers por app)
│
├── Capa de Aplicación (Views)
│   ├── Funciones vistas (function-based views)
│   ├── Decoradores de seguridad
│   └── Manejo de excepciones
│
├── Capa de Negocio (Services)
│   ├── Lógica de cálculos
│   ├── Integraciones externas
│   └── Transacciones atómicas
│
├── Capa de Datos (Models)
│   ├── Modelos Django (ORM)
│   ├── Relaciones (FK, M2M)
│   └── Validaciones de modelo
│
├── Capa de Persistencia
│   ├── PostgreSQL
│   ├── Migraciones
│   └── Índices
│
└── Servicios Transversales
    ├── Autenticación (Django Auth)
    ├── Cache (Django Cache)
    ├── Logging (Django Logging)
    ├── Validación (Forms)
    └── Admin (Django Admin)
```

---

## Stack Tecnológico

### Backend
- **Framework**: Django 6.0.2
- **Lenguaje**: Python 3.12
- **Base de Datos**: PostgreSQL 16
- **Cache**: Redis 7 (falls back to local memory cache)
- **WSGI Server**: Gunicorn + WhiteNoise (producción)
- **Dev Server**: Django runserver

### Frontend
- **Templating**: Django Templates
- **CSS/Components**: Bootstrap 5.3
- **Charts**: Chart.js
- **Icons**: Bootstrap Icons
- **JavaScript**: Vanilla JS

### Containerización y Deployment
- **Containers**: Docker + Docker Compose
- **Reverse Proxy**: Nginx 1.25
- **SSL**: Let's Encrypt / Certbot
- **Recommended Platform**: Railway (free tier)

### Integración Externa
- **API Precios BTC**: CoinGecko HTTP API
- **Exchange Rates**: frankfurter.app (multi-currency, 6h cache)
- **AI Advisor**: Anthropic claude-sonnet-4-5
- **Monitoring**: Sentry SDK
- **Reportes PDF**: xhtml2pdf + ReportLab
- **Excel Export**: openpyxl

### Herramientas y Librerías
- **Validación Decimal**: `decimal.Decimal` (exactitud financiera)
- **Fechas**: `datetime`, `django.utils.timezone`
- **Hashing**: Django password hasher (bcrypt)
- **2FA**: TOTP RFC 6238 — pure stdlib, no external deps
- **QR codes**: qrcode[pil]
- **HTTP Requests**: `requests`
- **Configuración**: `python-dotenv`
- **Rate Limiting**: Custom implementation in `core/ratelimit.py` (no external deps)
- **Logging**: python-json-logger (structured JSON logs in production)

---

## Flujo de Datos

### Ejemplo 1: Crear un Ingreso

```
Usuario (UI)
    │
    ├─► Completa formulario en /income/new/
    │
    ▼
Frontend (GET /income/new/)
    │
    ├─► Django carga template income_form.html
    │   (Solo si está autenticado)
    │
    ▼
Usuario env Browser
    │
    ├─► Rellena form y envía POST
    │
    ▼
Backend (POST /income/new/)
    │
    ├─► Views: income_create() recibe solicitud
    │
    ├─► Validación: Form.is_valid()
    │   - amount > 0?
    │   - date válida?
    │   - Sin campos requeridos vacíos?
    │
    ├─► Si hay error → Redibuja form con errores
    │
    ├─► Si valida OK:
    │   ├─► Services: create_income()
    │   │   ├─► Asocia user actual
    │   │   ├─► Guarda en DB: Income.objects.create()
    │   │   └─► Returns: Income instance
    │   │
    │   └─► Logging: log_user_action()
    │       └─► Registra: "Usuario X creó ingreso de $2500"
    │
    ▼
PostgreSQL
    │
    └─► INSERT INTO income (...) VALUES (...)
           income_id = AUTO_INCREMENT
           user_id = <usuario_actual>
           amount = 2500.00
           ...
    │
    ▼
Backend Response
    │
    ├─► Redirect 302 → /income/
    │
    ▼
Frontend
    │
    ├─► GET /income/
    │   ├─► Views: income_list()
    │   ├─► Services: get_user_income()
    │   ├─► Queries DB
    │   └─► Renderiza template
    │
    ▼
Browser
    │
    └─► Muestra lista actualizada con nuevo ingreso
```

### Ejemplo 2: Crear Transacción Bitcoin

```
Usuario (UI)
    │
    ├─► POST /investments/new/
    │
    ▼
Backend Views (investments_create)
    │
    ├─► Form validation
    │   ├─► usd_amount > 0?
    │   ├─► btc_amount > 0?
    │   ├─► commission_usd >= 0?
    │   └─► transaction_type in ['BUY', 'SELL']?
    │
    ├─► ¿Es SELL?
    │   │
    │   │ Sí → Llama services.validate_sell()
    │   │     ├─► btc_total, _, _ = get_user_btc_totals(user)
    │   │     ├─► ¿btc_amount <= btc_total?
    │   │     │   └─► NO? → Raise ValidationError
    │   │     └─► OK → Continúa
    │   │
    │   └─► No → Continúa
    │
    ├─► @transaction.atomic
    │   └─► Inicia transacción BD
    │
    ├─► BitcoinTransaction.objects.create(
    │     user=user,
    │     transaction_type=type,
    │     usd_amount=usd,
    │     btc_amount=btc,
    │     commission_usd=commission,
    │     btc_price_at_transaction=price,
    │     date=date
    │   )
    │
    ├─► if created OK:
    │   ├─► Committed to DB
    │   ├─► Logging action
    │   └─► Redirect 302
    │
    ├─► if error:
    │   ├─► Rollback transacción BD
    │   └─► Devuelve form con error
    │
    ▼
Frontend
    │
    ├─► GET /investments/
    │   ├─► Views: get portfolio metrics
    │   ├─► Services: get_portfolio_metrics()
    │   │   ├─► get_user_btc_totals()
    │   │   │   └─► SUM(btc BUY) - SUM(btc SELL)
    │   │   │
    │   │   ├─► get_total_usd_invested()
    │   │   │   └─► SUM(usd_amount + commission WHERE BUY)
    │   │   │
    │   │   ├─► get_current_btc_price()
    │   │   │   └─► SELECT * FROM BitcoinMarketPrice
    │   │   │       ORDER BY fetched_at DESC LIMIT 1
    │   │   │
    │   │   └─► Calcula ROI
    │   │       = ((valor_actual - usd_invertido) / usd_invertido) * 100
    │   │
    │   └─► Renderiza template con datos
    │
    ▼
Browser
    │
    └─► Muestra cartera actualizada con nueva transacción
```

---

## Patrones de Diseño

### 1. Model-Template-View (MTV) - Django Pattern

```python
# models.py - Define estructura de datos
class Income(models.Model):
    user = ForeignKey(User, ...)
    amount = DecimalField(...)
    # ...

# views.py - Lógica HTTP
@login_required
def income_list(request):
    context = get_dashboard_context(request.user)
    return render(request, 'income/list.html', context)

# templates/income/list.html - Renderización
{% for income in incomes %}
    <tr>
        <td>{{ income.date }}</td>
        <td>{{ income.amount }}</td>
    </tr>
{% endfor %}
```

### 2. Service Layer Pattern

```python
# Separa lógica de negocio en services.py
# Views permanecen limpios y se enfocan en HTTP

# views.py
def create_income(request):
    # Solo manejo HTTP
    from .services import create_income_for_user
    
    income = create_income_for_user(
        user=request.user,
        amount=form.amount,
        category=form.category
    )
    return redirect('income:list')

# services.py
def create_income_for_user(user, amount, category):
    # Lógica de negocio
    if amount <= 0:
        raise ValidationError("Amount must be positive")
    
    return Income.objects.create(
        user=user,
        amount=amount,
        category=category
    )
```

### 3. Transactions/ACID Pattern

```python
from django.db import transaction

@transaction.atomic  # Garantiza ACID
def create_btc_transaction(user, type, usd, btc, commission, price, date):
    """
    Si algo falla, TODO se revierte (rollback).
    No hay estado inconsistente.
    """
    # Validaciones primero
    if btc > get_user_btc_totals(user)[0]:
        raise ValidationError("Insufficient BTC")
    
    # CREATE en BD
    tx = BitcoinTransaction.objects.create(...)
    
    # Si aquí falla, todo rollback automático
    return tx
```

### 4. Caching Pattern

```python
from django.core.cache import cache

@login_required
def overview(request):
    cache_key = f'dashboard_context_{request.user.id}'
    
    # Intentar obtener del cache
    context = cache.get(cache_key)
    
    if context is None:
        # Si no existe, calcular
        context = get_dashboard_context(request.user)
        # Guardar en cache por 5 min
        cache.set(cache_key, context, 300)
    
    return render(request, 'dashboard/overview.html', context)
```

### 5. Defensive Programming Pattern

```python
def calculate_progress_percentage(current, target, max_percentage=100.0):
    """
    Valida inputs antes de hacer cálculos
    """
    try:
        # Validaciones
        if not isinstance(current, (int, Decimal, float)):
            raise TypeError(f"current debe ser número, got {type(current)}")
        
        if target <= 0:
            return 0.0
        
        if current < 0:
            current = 0
        
        # Cálculo seguro
        progress = (current / target) * max_percentage
        
        # Rango válido
        return max(0.0, min(100.0, progress))
        
    except Exception as e:
        logger.warning(f"Error en progress calc: {e}")
        return 0.0
```

---

## Guía para Nuevos Desarrolladores

### Configuración Inicial

#### 1. Clonar y Setup
```bash
# Clonar repo
git clone <repo>
cd finance_app

# Crear virtual env
python -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Configurar .env
cp .env.example .env
# Editar .env con tus valores

# Setup DB
createdb finance_db
python manage.py migrate

# Crear superuser
python manage.py createsuperuser

# Correr servidor
python manage.py runserver
```

#### 2. Entender la Estructura

```
finance_app/
├── README.md                 ← Lee primero!
├── API_DOCUMENTATION.md      ← Endpoints
│
├── finance_app/settings.py   ← Config central
└── finance_app/urls.py       ← Router principal

[Luego estudia cada app]
users/  → Autenticación
income/ → Ingresos
expenses/ → Gastos
investments/ → Bitcoin
goals/ → Metas
dashboard/ → Panel
```

#### 3. Flujo Típico de Trabajo

```
1. Lee requirements / issue
2. Crea rama: git checkout -b feature/nombre
3. Identifica app afectada
4. Modifica:
   - models.py (si necesita DB)
   - forms.py (validación)
   - views.py (lógica HTTP)
   - services.py (lógica negocio)
   - templates/ (HTML)
5. Crea migración si tocaste models:
   python manage.py makemigrations
   python manage.py migrate
6. Testing local:
   python manage.py test
7. Commit y push

```

### Comandos Útiles

```bash
# Database
python manage.py makemigrations                # Crear migraciones
python manage.py migrate                      # Aplicar migraciones
python manage.py migrate <app_name> zero     # Revertir todas de app
python manage.py sqlmigrate <app> <num>      # Ver SQL de migración

# Django Shell (interactivo)
python manage.py shell
>>> from users.models import User
>>> User.objects.count()
>>> user = User.objects.first()
>>> user.income_set.all()

# Testing
python manage.py test                         # Todos
python manage.py test goals                   # App específica
python manage.py test goals.tests.GoalTest    # Test específico
python manage.py test --verbosity=2          # Con detalles

# Admin
python manage.py createsuperuser              # Nuevo admin
python manage.py changepassword <user>        # Cambiar pass

# Archivos estáticos
python manage.py collectstatic                # Recopilar para prod

# Limpiar
python manage.py flush                        # Vaciar DB (con precaución!)
```

### Debugging

```python
# 1. Logging en código
import logging
logger = logging.getLogger(__name__)

logger.debug("Debug información")
logger.info("Información normal")
logger.warning("Advertencia")
logger.error("Error")
logger.critical("Crítico")

# 2. Print debugging
print(f"Debug: {variable}")

# 3. Django Shell
python manage.py shell
>>> from income.models import Income
>>> incomes = Income.objects.filter(amount__gt=1000)
>>> for income in incomes:
...     print(income.user, income.amount)

# 4. Django Debug Toolbar (en settings.py)
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
INTERNAL_IPS = ['127.0.0.1']

# 5. PDB (Python Debugger)
def my_view(request):
    import pdb; pdb.set_trace()  # Pausa aquí
    # ... código ...
```

---

## Estructura de una Nueva Feature

### Ejemplo: Agregar Categoría de Ingresos Preestablecidas

#### 1. Planificación
```
1. Objetivo: Permitir seleccionar de categorías predefinidas
2. Cambios necesarios:
   - Crear modelo IncomceCategory
   - Crear fixture con categorías
   - Actualizar formulario
   - Actualizar views
   - Tests
```

#### 2. Models (income/models.py)
```python
class IncomeCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name_plural = "Income Categories"

# Actualizar Income
class Income(models.Model):
    user = ForeignKey(User, ...)
    category = ForeignKey(IncomeCategory, null=True, on_delete=models.PROTECT)
    # ...
```

#### 3. Migración
```bash
python manage.py makemigrations
python manage.py migrate
```

#### 4. Fixture (income/fixtures/categories.json)
```json
[
    {
        "model": "income.incomecategory",
        "pk": 1,
        "fields": {
            "name": "Salario",
            "description": "Ingreso de trabajo"
        }
    },
    ...
]
```

#### 5. Admin (income/admin.py)
```python
@admin.register(IncomeCategory)
class IncomeCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'category', 'date')
    list_filter = ('category', 'date')
```

#### 6. Forms (income/forms.py)
```python
class IncomeForm(ModelForm):
    category = ModelChoiceField(
        queryset=IncomeCategory.objects.all(),
        empty_label="Selecciona una categoría"
    )
    
    class Meta:
        model = Income
        fields = ['amount', 'category', 'description', 'date']
```

#### 7. Views (income/views.py)
```python
@login_required
def income_create(request):
    if request.method == 'POST':
        form = IncomeForm(request.POST)
        if form.is_valid():
            income = form.save(commit=False)
            income.user = request.user
            income.save()
            return redirect('income:list')
    else:
        form = IncomeForm()
    
    return render(request, 'income/form.html', {'form': form})
```

#### 8. Template (income/templates/income/form.html)
```html
<form method="post">
    {% csrf_token %}
    {{ form.as_p }}
    <button type="submit">Guardar</button>
</form>
```

#### 9. Tests (income/tests.py)
```python
class IncomeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='test', password='test123'
        )
        self.category = IncomeCategory.objects.create(
            name="Salario"
        )
    
    def test_create_income_with_category(self):
        self.client.login(username='test', password='test123')
        
        response = self.client.post('/income/new/', {
            'amount': '5000',
            'category': self.category.id,
            'date': '2026-01-15'
        })
        
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Income.objects.count(), 1)
        
        income = Income.objects.first()
        self.assertEqual(income.category, self.category)
```

#### 10. Cargar fixtures
```bash
python manage.py loaddata income/fixtures/categories.json
```

#### 11. Testing final
```bash
python manage.py test income
python manage.py runserver
# Verificar manualmente en navegador
```

---

## Testing y Calidad

### Estrategia de Testing

```
Nivel                Cobertura       Herramienta
─────────────────────────────────────────────────
Unit Tests           Funciones       unittest/pytest
Integration Tests    Views + Models  Django TestCase
End-to-End Tests     Full flow       Selenium
────────────────────────────────────────────────
```

### Escribir un Test

```python
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from decimal import Decimal
from investments.models import BitcoinTransaction
from investments.services import get_portfolio_metrics

User = get_user_model()

class BitcoinPortfolioTests(TestCase):
    """Suite de tests para portfolio BTC"""
    
    def setUp(self):
        """Se ejecuta antes de cada test"""
        self.user = User.objects.create_user(
            username='trader',
            password='secure123'
        )
        self.client = Client()
        self.client.login(username='trader', password='secure123')
    
    def test_buy_bitcoin(self):
        """Test: Comprar Bitcoin"""
        tx = BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type='BUY',
            usd_amount=Decimal('50000.00'),
            btc_amount=Decimal('1.25'),
            commission_usd=Decimal('50.00'),
            btc_price_at_transaction=Decimal('40000.00'),
            date='2026-01-15'
        )
        
        # Assertions
        self.assertTrue(tx.id)  # Guardó OK
        self.assertEqual(tx.user, self.user)
        self.assertEqual(tx.transaction_type, 'BUY')
    
    def test_sell_validation(self):
        """Test: No vender más BTC del disponible"""
        # Compra 1 BTC
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type='BUY',
            usd_amount=Decimal('40000.00'),
            btc_amount=Decimal('1.00'),
            commission_usd=Decimal('0.00'),
            btc_price_at_transaction=Decimal('40000.00'),
            date='2026-01-15'
        )
        
        # Intenta vender 2 BTC (tiene solo 1)
        from django.core.exceptions import ValidationError
        
        with self.assertRaises(ValidationError):
            BitcoinTransaction.objects.create(
                user=self.user,
                transaction_type='SELL',
                usd_amount=Decimal('80000.00'),
                btc_amount=Decimal('2.00'),  # ERROR: solo tiene 1
                commission_usd=Decimal('0.00'),
                btc_price_at_transaction=Decimal('40000.00'),
                date='2026-02-15'
            )
    
    def test_roi_calculation(self):
        """Test: Cálculo correcto de ROI"""
        # Compra 1 BTC por $40,000
        BitcoinTransaction.objects.create(
            user=self.user,
            transaction_type='BUY',
            usd_amount=Decimal('40000.00'),
            btc_amount=Decimal('1.00'),
            commission_usd=Decimal('0.00'),
            btc_price_at_transaction=Decimal('40000.00'),
            date='2026-01-15'
        )
        
        # Simula precio actual de $50,000
        from investments.models import BitcoinMarketPrice
        BitcoinMarketPrice.objects.create(
            price_usd=Decimal('50000.00')
        )
        
        # Calcula métricas
        metrics = get_portfolio_metrics(self.user)
        
        # Verifica ROI: (50,000 - 40,000) / 40,000 * 100 = 25%
        self.assertEqual(metrics['roi'], Decimal('25.00'))
```

### Ejecutar Tests con Coverage

```bash
# Instalar coverage
pip install coverage

# Correr tests con coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Genera reporte HTML

# Ver archivo htmlcov/index.html en navegador
```

---

## Performance y Optimización

### Query Optimization

#### Problema: N+1 Queries
```python
# ❌ MAL - Genera 1 + N queries
goals = Goal.objects.filter(user=request.user)
for goal in goals:
    print(goal.contributions.count())  # Query extra por goal!

# ✅ BIEN - Prefetch related
goals = Goal.objects.prefetch_related('contributions').filter(
    user=request.user
)
for goal in goals:
    print(goal.contributions.count())  # De cache, sin query
```

#### Problema: Grandes Resultsets
```python
# ❌ MAL - Carga TODO en memoria
all_expenses = Expense.objects.filter(user=request.user)
# Si hay 1 millón de registros, OOM!

# ✅ BIEN - Paginate
from django.core.paginator import Paginator
expenses = Expense.objects.filter(user=request.user)
paginator = Paginator(expenses, 25)  # 25 por página
page = paginator.get_page(request.GET.get('page'))
```

#### Problema: Cálculos Complejos
```python
# ❌ MAL - Agrega todo en Python
btc_total = Decimal('0')
for tx in BitcoinTransaction.objects.filter(user=user):
    if tx.type == 'BUY':
        btc_total += tx.btc_amount
    else:
        btc_total -= tx.btc_amount

# ✅ BIEN - Agrega en BD (más rápido)
from django.db.models import Sum, F, Case, When, Q

result = BitcoinTransaction.objects.filter(
    user=user
).aggregate(
    btc_total=Sum(
        Case(
            When(transaction_type='BUY', then=F('btc_amount')),
            When(transaction_type='SELL', then=-F('btc_amount')),
            default=0
        )
    )
)
btc_total = result['btc_total'] or Decimal('0')
```

### Caching Strategies

```python
# Cache por usuario por tiempo
from django.core.cache import cache
from django.views.decorators.cache import cache_page

# Opción 1: Cache manual
@login_required
def expensive_view(request):
    cache_key = f'expensive_{request.user.id}'
    data = cache.get(cache_key)
    
    if data is None:
        data = do_expensive_calculations()
        cache.set(cache_key, data, 3600)  # 1 hora
    
    return render(request, 'template.html', data)

# Opción 2: Cache decorator (más simple)
@cache_page(60 * 5)  # 5 minutos
def public_data(request):
    return render(request, 'public.html', {...})

# Invalidar cache
cache.delete(f'dashboard_context_{user_id}')
# O invalidar todo
cache.clear()
```

### Database Indexes

```python
# En models.py
class Income(models.Model):
    user = ForeignKey(User, on_delete=...)
    date = DateField(db_index=True)  # ← Crear índice
    amount = DecimalField(...)
    
    class Meta:
        indexes = [
            models.Index(fields=['user', '-date']),  # Índice compuesto
        ]
```

### Monitoring

```bash
# Analizar queries
python manage.py shell

>>> from django.test.utils import override_settings
>>> from django.db import connection, reset_queries
>>> from django.conf import settings

>>> with override_settings(DEBUG=True):
...     reset_queries()
...     # Ejecuta tu código
...     print(f"Queries: {len(connection.queries)}")
...     for q in connection.queries:
...         print(f"Time: {q['time']}s\n{q['sql']}\n")
```

### Static Files

```bash
# Minify CSS/JS en producción
# En settings.py:
if not DEBUG:
    # Usar CDN o minify
    COMPRESSION_ENABLED = True

# Recolectar statics
python manage.py collectstatic --noinput
```

---

## Checklist de Code Review

Antes de hacer merge:

- [ ] Tests escritos y pasando
- [ ] sin conflictos con main
- [ ] Código sigue PEP 8
- [ ] Docstrings en funciones /classes
- [ ] Sin comentarios innecesarios
- [ ] Sin código muerto o imports sin usar
- [ ] Logging en lugares apropiados
- [ ] Validaciones y error handling
- [ ] Security checks (SQL injection, XSS, etc)
- [ ] Performance acceptable
- [ ] Database migrations versioned
- [ ] Documentación actualizada

---

**Última actualización**: 16 de febrero de 2026
