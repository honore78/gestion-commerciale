

# myproject/urls.py
from django.contrib import admin
from django.urls import path, include
from django.contrib import admin
from django.urls import path, include
from ventes.views_ui import login_view


from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("ventes/", include("ventes.urls")),
]


"""urlpatterns = [
    path('admin/', admin.site.urls),
    path('ventes/', include('ventes.urls', namespace='ventes')),
]"""