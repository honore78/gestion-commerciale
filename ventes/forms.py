from django import forms
from django.contrib import admin, messages
from django.urls import path
from django.shortcuts import redirect, get_object_or_404
from dal import autocomplete  # ✅ ← ajout essentiel ici
from produits.models import Lot
from .utils import vendre_fefo
import logging
from django import forms
from django.contrib import admin
from .models import Vente, LigneVente
from ventes.models import Produit
# ventes/forms.py
from django import forms
from django.forms import inlineformset_factory
from .models import Vente, LigneVente
from .utils import vendre_fefo  # ✅ BON IMPORT

class ScannerProduitWidget(forms.TextInput):

    def render(self, name, value, attrs=None, renderer=None):
        from django.utils.html import format_html, format_html_join

        attrs = attrs or {}
        attrs["list"] = "produits-scanner-vente"
        attrs["autocomplete"] = "off"

        champ = super().render(name, value, attrs, renderer)

        produits = Produit.objects.all().order_by("nom")

        options = format_html_join(
            "",
            '<option value="{}"></option>',
            ((p.nom,) for p in produits)
        )

        datalist = format_html(
            '<datalist id="produits-scanner-vente">{}</datalist>',
            options
        )

        return format_html("{}{}", champ, datalist)


class RechercheCreditForm(forms.Form):
    recherche = forms.CharField(
        label="Nom ou ID du client",
        max_length=255,
        required=True
    )
from .models import Vente

class VenteForm(forms.ModelForm):
    class Meta:
        model = Vente
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 👉 Ajoute automatiquement les classes Bootstrap à tous les champs
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean(self):
        cleaned_data = super().clean()
        mode = cleaned_data.get("mode_paiement")
        creancier = cleaned_data.get("creancier")
        numero = cleaned_data.get("numero_tele")
        montant = cleaned_data.get("montant_a_payer")

        if mode == "credit":
            if not creancier:
                self.add_error("creancier", "Le nom du créancier est obligatoire pour un paiement à crédit.")
            if not numero:
                self.add_error("numero_tele", "Le numero du client est obligatoire pour un paiement à crédit.")
            if not montant:
                self.add_error("montant_a_payer", "Le montant à payer est obligatoire pour un paiement à crédit.")
        else:
            cleaned_data["creancier"] = None
            cleaned_data["numero_tele"] = None
            cleaned_data["montant_a_payer"] = None

        return cleaned_data

    def save(self, commit=True):
        # FORCE la mise à jour des champs sur l'instance avant tout enregistrement
        instance = super().save(commit=False)
        cd = getattr(self, "cleaned_data", {})
        # logger pour debug
        #logger.debug("VenteForm.save() cleaned_data: %s", cd)

        instance.creancier = cd.get("creancier")
        instance.numero_tele = cd.get("numero_tele")
        instance.montant_a_payer = cd.get("montant_a_payer")
        instance.mode_paiement = cd.get("mode_paiement", instance.mode_paiement)

        if commit:
            instance.save()
            # si form a des M2M : save_m2m
            try:
                self.save_m2m()
            except Exception:
                pass
        return instance



# from .models import LigneVente
"""class LigneVenteForm(forms.ModelForm):
    class Meta:
        model = LigneVente
        fields = "__all__"
        widgets = {
            "produit": autocomplete.ModelSelect2(
                url="ventes:produit-autocomplete",
                attrs={"data-placeholder": "Rechercher un produit..."}
            ),
            "lot": autocomplete.ModelSelect2(
                url="ventes:lot-autocomplete",
                forward=["produit"],
                attrs={"data-placeholder": "Choisir un lot..."}
            ),
        }

    def clean_quantite(self):
        qte = self.cleaned_data.get("quantite")
        if isinstance(qte, str):
            qte = qte.replace(",", ".")
        return float(qte)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # initial values
        produit_id = None
        lot_id = None

        # 1) Si on est en POST (soumission d'un inline), utiliser le préfixe pour lire les champs corrects
        prefix = getattr(self, "prefix", "")  # ex: 'lignes-0' ou 'form-0'
        if prefix:
            # nom attendu dans POST : f"{prefix}-produit" / f"{prefix}-lot"
            produit_key = f"{prefix}-produit"
            lot_key = f"{prefix}-lot"
            if produit_key in self.data:
                try:
                    produit_id = int(self.data.get(produit_key))
                except (ValueError, TypeError):
                    produit_id = None
            if lot_key in self.data:
                try:
                    lot_id = int(self.data.get(lot_key))
                except (ValueError, TypeError):
                    lot_id = None

        # 2) Fallback : cas édition (instance déjà en base)
        if not produit_id and getattr(self.instance, "produit_id", None):
            produit_id = self.instance.produit_id
        if not lot_id and getattr(self.instance, "lot_id", None):
            lot_id = self.instance.lot_id

        # 3) Construire queryset : lots du produit + inclure explicitement le lot sélectionné (POST ou instance)
        if produit_id:
            qs = Lot.objects.filter(produit_id=produit_id, quantite__gt=0).order_by("date_expiration")
        else:
            qs = Lot.objects.none()

        if lot_id:
            qs = Lot.objects.filter(pk=lot_id) | qs

        self.fields["lot"].queryset = qs.distinct()

    def clean_quantite(self):
        qte = self.cleaned_data.get("quantite")
        if isinstance(qte, str):
            qte = qte.replace(',', '.')
        return qte

    def clean_lot(self):
        lot = self.cleaned_data.get("lot")
        produit = self.cleaned_data.get("produit")

        if lot:
            if produit and lot.produit_id != produit.id:
                raise forms.ValidationError("Ce lot ne correspond pas au produit sélectionné.")
            if lot.quantite <= 0:
                raise forms.ValidationError("Ce lot n’a plus de stock disponible.")
        return lot
"""

# from .models import LigneVente

from django import forms
from .models import LigneVente, Lot

class LigneVenteForm(forms.ModelForm):

    scan_code_barres = forms.CharField(
        label="Scanner le code-barres",
        required=False,
        widget=ScannerProduitWidget(attrs={
            "placeholder": "Scanner ou rechercher un produit...",
            "autocomplete": "off",
            "class": "scan-code-barres-vente",
        })
    )
    class Meta:
        model = LigneVente
        fields = ["scan_code_barres", "produit", "lot", "quantite"]
        widgets = {
            # ✅ Produit : autocomplete avec DAL
            "produit": autocomplete.ModelSelect2(
            url="ventes:produit-autocomplete",
            attrs={
            "data-placeholder": "Rechercher un produit...",
            "style": "display: none;",
            }
            ),
            # ✅ Lot : dépend du produit
            "lot": autocomplete.ModelSelect2(
                url="ventes:lot-autocomplete",
                forward=["produit"],
                attrs={"data-placeholder": "Choisir un lot..."}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        valeur = cleaned_data.get("scan_code_barres", "").strip()
        produit_selectionne = cleaned_data.get("produit")

        if valeur:
            # 1. Rechercher par code-barres
            produit = Produit.objects.filter(
                code_barres=valeur
            ).first()

            # 2. Si aucun code-barres, rechercher par nom
            if not produit:
                produit = Produit.objects.filter(
                    nom__iexact=valeur
                ).first()

            if produit is None:
                self.add_error(
                    "scan_code_barres",
                    "Aucun produit ne correspond à cette recherche."
                )
            else:
                cleaned_data["produit"] = produit

        elif produit_selectionne:
            cleaned_data["produit"] = produit_selectionne

        return cleaned_data

    def clean_quantite(self):
        qte = self.cleaned_data.get("quantite")

        if qte is None:
            return qte

        if qte <= 0:
            raise forms.ValidationError(
                "La quantité doit être supérieure à zéro."
            )

        return qte

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        produit_id = None
        lot_id = None

        # 1) Si POST, utiliser le préfixe pour lire les champs corrects
        prefix = getattr(self, "prefix", "")  # ex: 'lignes-0'
        if prefix:
            produit_key = f"{prefix}-produit"
            lot_key = f"{prefix}-lot"
            if produit_key in self.data:
                try:
                    produit_id = int(self.data.get(produit_key))
                except (ValueError, TypeError):
                    produit_id = None
            if lot_key in self.data:
                try:
                    lot_id = int(self.data.get(lot_key))
                except (ValueError, TypeError):
                    lot_id = None

        # 2) Cas édition (instance déjà en base)
        if not produit_id and getattr(self.instance, "produit_id", None):
            produit_id = self.instance.produit_id
        if not lot_id and getattr(self.instance, "lot_id", None):
            lot_id = self.instance.lot_id

        # Lots disponibles, non expirés et appartenant au produit
        if produit_id:
            aujourd_hui = timezone.localdate()

            qs = Lot.objects.filter(
                produit_id=produit_id,
                quantite__gt=0
            ).filter(
                Q(date_expiration__isnull=True) |
                Q(date_expiration__gte=aujourd_hui)
            ).order_by(
                "date_expiration",
                "date_arrivage",
                "horodateur"
            )
        else:
            qs = Lot.objects.none()

        self.fields["lot"].queryset = qs

    class ScannerProduitWidget(forms.TextInput):

        def render(self, name, value, attrs=None, renderer=None):
            from django.utils.html import format_html, format_html_join

            attrs = attrs or {}
            attrs["list"] = "produits-scanner-vente"
            attrs["autocomplete"] = "off"

            champ = super().render(name, value, attrs, renderer)

            produits = Produit.objects.all().order_by("nom")

            options = format_html_join(
                "",
                '<option value="{}"></option>',
                ((p.nom,) for p in produits)
            )

            datalist = format_html(
                '<datalist id="produits-scanner-vente">{}</datalist>',
                options
            )

            return format_html("{}{}", champ, datalist)

    def clean_lot(self):
        lot = self.cleaned_data.get("lot")
        produit = self.cleaned_data.get("produit")

        if lot:
            if produit and lot.produit_id != produit.id:
                raise forms.ValidationError("Ce lot ne correspond pas au produit sélectionné.")
            if lot.quantite <= 0:
                raise forms.ValidationError("Ce lot n’a plus de stock disponible.")

            if lot.date_expiration and lot.date_expiration < timezone.localdate():
                raise forms.ValidationError(
                    "Ce lot est expiré et ne peut plus être vendu."
                )
        return lot






from .models import Depense

class DepenseForm(forms.ModelForm):
    class Meta:
        model = Depense
        fields = ["libelle", "montant"]


from django import forms

class RapportVentesForm(forms.Form):
    date_debut = forms.DateField(label="Date début", widget=forms.DateInput(attrs={'type': 'date'}))
    date_fin = forms.DateField(label="Date fin", widget=forms.DateInput(attrs={'type': 'date'}))
    statut = forms.ChoiceField(
        label="Statut",
        choices=[("", "Tous"), ("payé", "Payé"), ("crédit", "Crédit")],
        required=False
    )

from django.utils import timezone
from django.db.models import Q
from django.forms import inlineformset_factory

LigneVenteFormSet = inlineformset_factory(
    Vente,
    LigneVente,
    form=LigneVenteForm,
    extra=1,
    can_delete=True
)
