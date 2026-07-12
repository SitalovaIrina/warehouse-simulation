from django.urls import path
from . import views

app_name = 'plants'

urlpatterns = [
    # Главная страница
    path('', views.index, name='index'),
    
    # API для модели
    path('api/state/', views.api_state, name='api_state'),
    path('api/step/', views.api_step, name='api_step'),
    path('api/init/', views.api_init, name='api_init'),
    path('api/reset/', views.api_reset, name='api_reset'),
    path('api/add_plant/', views.api_add_plant, name='api_add_plant'),
    path('api/species/', views.api_species, name='api_species'),
]