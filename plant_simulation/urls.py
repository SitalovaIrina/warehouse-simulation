from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('plants.urls')),  # Все маршруты из plants/urls.py подключаются к корню
]