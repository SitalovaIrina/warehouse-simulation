from django.contrib import admin
from .models import Resource, Pest, Poison, User, ActionLog, Weather

@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'resource_type', 'quantity', 'is_damaged')
    list_filter = ('resource_type', 'is_damaged')

@admin.register(Pest)
class PestAdmin(admin.ModelAdmin):
    list_display = ('name', 'pest_type', 'count', 'is_alive')
    list_filter = ('pest_type', 'is_alive')

@admin.register(Poison)
class PoisonAdmin(admin.ModelAdmin):
    list_display = ('name', 'poison_type', 'price', 'quantity')

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('name', 'money', 'rental_income')

@admin.register(ActionLog)
class ActionLogAdmin(admin.ModelAdmin):
    list_display = ('action_type', 'description', 'created_at')
    list_filter = ('action_type',)

@admin.register(Weather)
class WeatherAdmin(admin.ModelAdmin):
    list_display = ('temperature', 'humidity', 'is_raining', 'step')