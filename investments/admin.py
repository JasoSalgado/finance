from django.contrib import admin

from .models import BitcoinTransaction, BitcoinMarketPrice


@admin.register(BitcoinTransaction)
class BitcoinTransactionAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "transaction_type", "btc_amount", "usd_amount", "date")
	list_filter = ("transaction_type", "date")
	search_fields = ("user__username", "id")
	readonly_fields = ("created_at", "updated_at")


@admin.register(BitcoinMarketPrice)
class BitcoinMarketPriceAdmin(admin.ModelAdmin):
	list_display = ("price_usd", "fetched_at")
	readonly_fields = ("fetched_at",)
