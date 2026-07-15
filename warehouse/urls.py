from django.urls import path
from . import views

app_name = 'warehouse'

urlpatterns = [
    path('', views.index, name='index'),
    path('api/state/', views.api_state, name='api_state'),
    path('api/step/', views.api_step, name='api_step'),
    path('api/use_poison/', views.api_use_poison, name='api_use_poison'),
    path('api/reset/', views.api_reset, name='api_reset'),
]