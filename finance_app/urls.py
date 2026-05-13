from django.contrib import admin
from django.urls import path, include
from core.health import health_simple, health_detailed

urlpatterns = [
    path("admin/",      admin.site.urls),
    # Health checks (sin autenticación — usados por Docker/Nginx/monitoreo)
    path("health/",          health_simple,   name="health_simple"),
    path("health/detailed/", health_detailed, name="health_detailed"),
    # Apps
    path("users/",       include(("users.urls",       "users"),       namespace="users")),
    path("income/",      include(("income.urls",      "income"),      namespace="income")),
    path("expenses/",    include(("expenses.urls",    "expenses"),    namespace="expenses")),
    path("investments/", include(("investments.urls", "investments"), namespace="investments")),
    path("goals/",       include(("goals.urls",       "goals"),       namespace="goals")),
    path("budgets/",     include(("budgets.urls",     "budgets"),     namespace="budgets")),
    path("recurring/",   include(("recurring.urls",   "recurring"),   namespace="recurring")),
    path("tools/",       include(("core.urls",        "core"),        namespace="core")),
    path("ai/",          include(("ai_advisor.urls",  "ai_advisor"),  namespace="ai_advisor")),
    path("",             include(("dashboard.urls",   "dashboard"),   namespace="dashboard")),
]

# Handlers de error personalizados
handler403 = "core.views.handler403"
handler404 = "core.views.handler404"
handler500 = "core.views.handler500"
