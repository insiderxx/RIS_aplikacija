from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('rezervacije.urls')),
    path('api/', include('mobilni_api.urls')),
]
