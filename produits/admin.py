

from django.contrib import admin
from django import forms
from dal import autocomplete
from .models import Produit, Lot, Stock, StockEntry
from .models import Produit, Lot
from produits.models import Produit, Lot, synchroniser_stock
from django.utils.html import format_html

# =============================
# PERMISSIONS DYNAMIQUES
# =============================
class PermissionsDynamiquesAdmin(admin.ModelAdmin):

    def has_view_permission(self, request, obj=None):
        opts = self.opts
        return request.user.has_perm(
            f"{opts.app_label}.view_{opts.model_name}"
        )

    def has_add_permission(self, request):
        opts = self.opts
        return request.user.has_perm(
            f"{opts.app_label}.add_{opts.model_name}"
        )

    def has_change_permission(self, request, obj=None):
        opts = self.opts
        return request.user.has_perm(
            f"{opts.app_label}.change_{opts.model_name}"
        )

    def has_delete_permission(self, request, obj=None):
        opts = self.opts
        return request.user.has_perm(
            f"{opts.app_label}.delete_{opts.model_name}"
        )



# =============================
# PRODUIT
# =============================


@admin.register(Produit)
class ProduitAdmin(PermissionsDynamiquesAdmin):
    list_display = (
        "code_produit", "code_barres", "nom", "unite", "prix_detail",
        "prix_gros", "seuil_critique", "stock_actuel"
    )

    search_fields = ("code_produit", "code_barres", "nom")
    list_filter = ("seuil_critique", "unite")
    ordering = ("nom",)

    fieldsets = (
        ("Informations générales", {
            "fields": ("code_barres", "nom", "description")
        }),
        ("Prix et seuil", {
            "fields": ("prix_detail", "prix_gros", "seuil_critique", "unite")
        }),
    )


# =============================
# LOT (approvisionnement)
# =============================


class ProduitNomWidget(forms.TextInput):

    def render(self, name, value, attrs=None, renderer=None):
        from django.utils.html import format_html, format_html_join

        attrs = attrs or {}
        attrs["list"] = "produits-magasin-lots"
        attrs["autocomplete"] = "off"

        champ = super().render(name, value, attrs, renderer)

        produits = Produit.objects.all().order_by("nom")

        options = format_html_join(
            "",
            '<option value="{}"></option>',
            ((p.nom,) for p in produits)
        )

        datalist = format_html(
            '<datalist id="produits-magasin-lots">{}</datalist>',
            options
        )

        return format_html("{}{}", champ, datalist)


class LotForm(forms.ModelForm):

    produit = forms.CharField(
        label="Produit",
        required=True,
        widget=ProduitNomWidget(attrs={
            "placeholder": "Saisir, rechercher ou scanner un produit...",
            "autofocus": "autofocus",
        })
    )

    # Conserver le code-barres réel après le scan
    code_barres_scane = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )

    class Meta:
        model = Lot
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()

        nom_ou_code = cleaned_data.get("produit", "")
        if isinstance(nom_ou_code, str):
            nom_ou_code = nom_ou_code.strip()

        code_scan = cleaned_data.get("code_barres_scane", "").strip()

        produit = None

        if code_scan:
            produit = Produit.objects.filter(code_barres=code_scan).first()
        elif nom_ou_code:
            produit = Produit.objects.filter(nom__iexact=nom_ou_code).first()

            if produit is None:
                produit = Produit.objects.filter(code_barres=nom_ou_code).first()

        if produit is None:
            self.add_error(
                "produit",
                "Aucun produit correspondant. Sélectionnez un produit existant ou scannez son code-barres."
            )
        else:
            cleaned_data["produit"] = produit

        return cleaned_data


@admin.register(Lot)
class LotAdmin(PermissionsDynamiquesAdmin):
    form = LotForm

    list_display = (
        "id", "horodateur", "produit", "numero_lot", "origine", "quantite",
        "prix_achat_unitaire", "date_arrivage",
         "date_expiration_alerte", "fournisseur", "quantite_entree"
    )
    search_fields = ("numero_lot", "produit__nom", "fournisseur")
    list_filter = ("date_expiration", "fournisseur", "produit")
    readonly_fields = ("horodateur",)
    ordering = ("-horodateur",)

    fieldsets = (
        ("Informations principales", {
            "fields": (
                "code_barres_scane",
                ("produit", "numero_lot", "quantite",
                 "fournisseur", "prix_achat_unitaire"),
            ),
            "classes": ("wide",),
        }),
        ("Dates", {
            "fields": (
                ("date_arrivage", "date_expiration", "horodateur"),
            )
        }),
    )

    def date_expiration_alerte(self, obj):
        date = obj.date_expiration.isoformat() if obj.date_expiration else ""

        return format_html(
            '<span data-expiration="{}">{}</span>',
            date,
            obj.date_expiration or "—"
        )

    date_expiration_alerte.short_description = "Date d'expiration"
    date_expiration_alerte.admin_order_field = "date_expiration"

    def save_model(self, request, obj, form, change):
        obj._enregistre_par = request.user
        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        produit = obj.produit

        super().delete_model(request, obj)

        synchroniser_stock(produit)

    def delete_queryset(self, request, queryset):
        produits = list(
            queryset.values_list("produit_id", flat=True).distinct()
        )

        super().delete_queryset(request, queryset)

        for produit_id in produits:
            produit = Produit.objects.get(pk=produit_id)
            synchroniser_stock(produit)

    class Media:
        js = ("js/lot_scanner.js",
              "js/alertes_lots.js",
              )
        css = {
            "all": ("css/admin_compact.css",)
        }




# =============================
# STOCK
# =============================
@admin.register(Stock)
class StockAdmin(PermissionsDynamiquesAdmin):
    list_display = ("produit", "quantite", "updated_at")
    readonly_fields = ("updated_at",)
    search_fields = ("produit__nom", "produit__code_produit")
    list_filter = ("updated_at",)
    ordering = ("produit__nom",)

# =============================
# HISTORIQUE (mouvements)
# =============================
@admin.register(StockEntry)
class StockEntryAdmin(PermissionsDynamiquesAdmin):
    list_display = (
        "horodateur", "produit", "lot",
        "quantite_entree", "prix_achat_unitaire",
        "valeur_entree", "stock_apres", "utilisateur"
    )
    list_filter = ("produit", "utilisateur", "horodateur")
    readonly_fields = ("horodateur",)
    search_fields = (
        "produit__nom", "lot__numero_lot",
        "utilisateur__username"
    )
    ordering = ("-horodateur",)

