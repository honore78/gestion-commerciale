"""from django.urls import path
from .views import ProduitAutocomplete, LotAutocomplete

app_name = 'ventes'

urlpatterns = [
    path('produit-autocomplete/', ProduitAutocomplete.as_view(), name='produit-autocomplete'),
    path('lot-autocomplete/', LotAutocomplete.as_view(), name='lot-autocomplete'),
]"""

# ventes/urls.py
from django.urls import path

from django.urls import path
from .autocomplete import CreditAutocomplete
from django.urls import path
from .views import credit_total
from .autocomplete import ClientAutocomplete, CreditAutocomplete
from .views import credit_total_client
from . import views
from . import views_ui
from .views_ui import nouvelle_vente_ui
#from .views_ui import ui_home
from ventes.views_ui import login_view, vente_create
from .views import (
    ProduitAutocomplete,
    LotAutocomplete,
    get_lots,
    get_produit_infos,
    api_test,ticket_vente,
)

app_name = 'ventes'

urlpatterns = [
    # 🔹 DAL Autocomplete
    path('produit-autocomplete/', ProduitAutocomplete.as_view(), name='produit-autocomplete'),
    path('lot-autocomplete/', LotAutocomplete.as_view(), name='lot-autocomplete'),

    # 🔹 API pour fetch via JS
    path('api/test/', api_test, name='api_test'),
    path('api/get_produit/<int:produit_id>/', get_produit_infos, name='api_get_produit'),
    path('api/get_lots/<int:produit_id>/', get_lots, name='api_get_lots'),
    #path("rechercher-credit/", rechercher_credit, name="rechercher_credit"),
    #path('credit-autocomplete/', CreditAutocomplete.as_view(), name='credit-autocomplete'),
    path("client-autocomplete/", ClientAutocomplete.as_view(), name="client-autocomplete"),
    path("credit-autocomplete/", CreditAutocomplete.as_view(), name="credit-autocomplete"),
    path(
        "credit-total-client/",
        views.credit_total_client,
        name="credit-total-client"
    ),
    path("ticket-paiement/<int:paiement_id>/", views.ticket_paiement, name="ticket_paiement"),
    path("ticket/<int:vente_id>/", views.ticket_vente, name="ticket_vente"),
    path(
    "facture/vente/<int:vente_id>/",
    views.facture_vente,
    name="facture_vente"
    ),
    path('rapport/ventes/', views.rapport_ventes, name='rapport_ventes'),
    #path("ui/", ui_home, name="ui_home"),
    path("ui/login/", views_ui.login_view, name="ui_login"),
    path("ui/vente/nouvelle/", views_ui.vente_create, name="ui_vente_create"),
    path('nouvelle/', views_ui.nouvelle_vente_ui, name='nouvelle_vente_ui'),

    path("ui/", views_ui.dashboard, name="ui_dashboard"),
    path(
    "produit-par-code-barres/",
    views.produit_par_code_barres,
    name="produit-par-code-barres"
),

]
