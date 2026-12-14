from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # tes urls ici
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
