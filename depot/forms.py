
from django import forms
from django.utils import timezone
from .models import Virement, LotDepot

from django import forms
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from produits.models import Produit, UNIT_CHOICES
from .models import ProduitDepot
from django import forms
from django.db import models
from django.utils import timezone

class ProduitNomWidget(forms.TextInput):

    def render(self, name, value, attrs=None, renderer=None):
        attrs = attrs or {}
        attrs["list"] = "produits-magasin"
        attrs["autocomplete"] = "off"

        champ = super().render(name, value, attrs, renderer)

        produits = Produit.objects.all().order_by("nom")

        options = format_html_join(
            "",
            '<option value="{}"></option>',
            ((produit.nom,) for produit in produits)
        )

        datalist = format_html(
            '<datalist id="produits-magasin">{}</datalist>',
            options
        )

        return mark_safe(str(champ) + str(datalist))


class ProduitDepotForm(forms.ModelForm):

    nom = forms.CharField(
        label="Nom du produit",
        max_length=200,
        required=True,
        widget=ProduitNomWidget(attrs={
            "placeholder": "Saisir ou rechercher un produit..."
        })
    )

    description = forms.CharField(
        label="Description",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2})
    )

    prix_detail = forms.DecimalField(
        label="Prix de détail",
        max_digits=10,
        decimal_places=2,
        required=False
    )

    prix_gros = forms.DecimalField(
        label="Prix de gros",
        max_digits=10,
        decimal_places=2,
        required=False
    )

    seuil_critique = forms.IntegerField(
        label="Seuil critique",
        required=False,
        min_value=0,
        initial=0
    )

    code_barres = forms.CharField(
        label="Code-barres",
        max_length=100,
        required=False
    )

    """unite = forms.ChoiceField(
        label="Unité",
        choices=UNIT_CHOICES,
        required=False,
        initial="pcs"
    )"""
    unite = forms.CharField(
        label="Unité",
        max_length=50,
        initial=""
    )

    class Meta:
        model = ProduitDepot
        fields = ()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Préremplir les champs lors de la modification
        if self.instance and self.instance.pk:
            produit = self.instance.produit

            self.fields["nom"].initial = produit.nom
            self.fields["description"].initial = produit.description
            self.fields["prix_detail"].initial = produit.prix_detail
            self.fields["prix_gros"].initial = produit.prix_gros
            self.fields["seuil_critique"].initial = produit.seuil_critique
            self.fields["code_barres"].initial = produit.code_barres
            self.fields["unite"].initial = produit.unite

    def clean_nom(self):
        nom = self.cleaned_data["nom"].strip()

        if not nom:
            raise forms.ValidationError(
                "Le nom du produit est obligatoire."
            )

        return nom

    def clean(self):
        cleaned_data = super().clean()

        nom = cleaned_data.get("nom")
        code_barres = cleaned_data.get("code_barres")

        produit_existant = None

        if nom:
            produit_existant = Produit.objects.filter(
                nom__iexact=nom
            ).first()

        if code_barres:
            code_barres = code_barres.strip()

            produit_barcode = Produit.objects.filter(
                code_barres=code_barres
            ).first()

            if produit_barcode:
                if produit_existant and produit_existant.pk != produit_barcode.pk:
                    raise forms.ValidationError(
                        "Ce code-barres appartient à un autre produit."
                    )

                produit_existant = produit_barcode

        if not produit_existant:
            if cleaned_data.get("prix_detail") is None:
                self.add_error(
                    "prix_detail",
                    "Le prix de détail est obligatoire pour un nouveau produit."
                )

        cleaned_data["produit_existant"] = produit_existant

        return cleaned_data

from .models import LotDepot, ProduitDepot


class ProduitDepotNomWidget(forms.TextInput):

    def render(self, name, value, attrs=None, renderer=None):
        attrs = attrs or {}
        attrs["list"] = "produits-depot"
        attrs["autocomplete"] = "off"

        champ = super().render(name, value, attrs, renderer)

        produits = ProduitDepot.objects.select_related(
            "produit"
        ).order_by("produit__nom")

        options = format_html_join(
            "",
            '<option value="{}"></option>',
            ((p.produit.nom,) for p in produits)
        )

        datalist = format_html(
            '<datalist id="produits-depot">{}</datalist>',
            options
        )

        return mark_safe(str(champ) + str(datalist))



class LotDepotForm(forms.ModelForm):

    nom_produit = forms.CharField(
        label="Produit",
        required=True,
        widget=ProduitDepotNomWidget(attrs={
            "placeholder": "Saisir, rechercher ou scanner un produit...",
            "autofocus": "autofocus",
            "autocomplete": "off",
        })
    )

    code_barres_scane = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )

    class Meta:
        model = LotDepot
        fields = (
            "numero_lot",
            "quantite_entree",
            "prix_achat_unitaire",
            "date_arrivage",
            "date_expiration",
            "fournisseur",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            self.fields["nom_produit"].initial = (
                self.instance.produit.produit.nom
            )

    def clean_quantite_entree(self):
        quantite = self.cleaned_data.get("quantite_entree")

        if quantite is None:
            raise forms.ValidationError(
                "Veuillez saisir la quantité du lot."
            )

        if quantite <= 0:
            raise forms.ValidationError(
                "La quantité doit être supérieure à zéro."
            )

        return quantite

    def clean(self):
        cleaned_data = super().clean()

        nom = (cleaned_data.get("nom_produit") or "").strip()
        code_scan = (cleaned_data.get("code_barres_scane") or "").strip()

        produit_depot = None

        if code_scan:
            produit_depot = ProduitDepot.objects.filter(
                produit__code_barres=code_scan
            ).first()

        elif nom:
            produit_depot = ProduitDepot.objects.filter(
                produit__nom__iexact=nom
            ).first()

            if not produit_depot:
                produit_depot = ProduitDepot.objects.filter(
                    produit__code_barres=nom
                ).first()

        if not produit_depot:
            self.add_error(
                "nom_produit",
                "Ce produit n'existe pas dans Produits du dépôt. "
                "Ajoute-le d'abord dans le catalogue."
            )
        else:
            cleaned_data["produit_depot"] = produit_depot

        return cleaned_data





class VirementForm(forms.ModelForm):

    class Meta:
        model = Virement
        fields = (
            "lot_depot",
            "quantite",
            "commentaire",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        aujourd_hui = timezone.localdate()

        self.fields["lot_depot"].queryset = LotDepot.objects.filter(
            quantite__gt=0
        ).filter(
            models.Q(date_expiration__isnull=True) |
            models.Q(date_expiration__gt=aujourd_hui)
        ).select_related(
            "produit__produit"
        )

        self.fields["lot_depot"].label = "Lot disponible au dépôt"
        self.fields["lot_depot"].help_text = (
            "Seuls les lots non expirés ayant une quantité disponible apparaissent."
        )

    def clean(self):
        cleaned_data = super().clean()

        lot = cleaned_data.get("lot_depot")
        quantite = cleaned_data.get("quantite")

        if quantite is not None and quantite <= 0:
            self.add_error(
                "quantite",
                "La quantité doit être supérieure à zéro."
            )

        if lot and quantite is not None:
            if quantite > lot.quantite:
                self.add_error(
                    "quantite",
                    f"Quantité insuffisante. Disponible au dépôt : {lot.quantite}."
                )

        return cleaned_data




class VirementLigneForm(forms.ModelForm):

    nom_produit = forms.CharField(
        label="Produit",
        required=False,
        widget=ProduitDepotNomWidget(),
    )

    code_barres_scane = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )

    class Meta:
        model = Virement
        fields = (
            "lot_depot",
            "quantite",
            "commentaire",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        aujourd_hui = timezone.localdate()

        self.fields["lot_depot"].required = False
        self.fields["lot_depot"].queryset = (
            LotDepot.objects.filter(
                quantite__gt=0
            ).filter(
                models.Q(date_expiration__isnull=True) |
                models.Q(date_expiration__gt=aujourd_hui)
            ).select_related("produit__produit")
        )

        self.fields["lot_depot"].label = "Lot disponible au dépôt"
        self.fields["lot_depot"].empty_label = "Automatique FEFO/FIFO"
        self.fields["quantite"].min_value = 0.01

        # Conserver le nom du produit lors de l'affichage d'une instance.
        if self.instance and self.instance.pk:
            self.fields["nom_produit"].initial = (
                self.instance.lot_depot.produit.produit.nom
                if self.instance.lot_depot_id else ""
            )

        from django.urls import reverse

        self.fields["nom_produit"].widget.attrs.update({
            "class": "produit-depot-recherche",
            "placeholder": "Saisir ou scanner un produit...",
            "autocomplete": "off",
            "data-lots-url": reverse(
                "admin:depot_expeditionvirement_lots_disponibles"
            ),
            "data-scanner-url": "/ventes/produit-par-code-barres/",
        })

        self.fields["lot_depot"].widget.attrs.update({
            "class": "lot-depot-selection"
        })

    def clean(self):
        cleaned_data = super().clean()

        nom = (cleaned_data.get("nom_produit") or "").strip()
        code_barres = (
            cleaned_data.get("code_barres_scane") or ""
        ).strip()
        lot = cleaned_data.get("lot_depot")
        quantite = cleaned_data.get("quantite")

        # Une ligne entièrement vide est autorisée.
        if not nom and not code_barres and not lot and not quantite:
            cleaned_data["produit_depot"] = None
            return cleaned_data

        # Priorité au code-barres scanné.
        produit_depot = None

        if code_barres:
            produit_depot = ProduitDepot.objects.filter(
                produit__code_barres=code_barres
            ).select_related("produit").first()

        # Sinon, rechercher le nom exact du produit.
        if not produit_depot and nom:
            produit_depot = ProduitDepot.objects.filter(
                produit__nom__iexact=nom
            ).select_related("produit").first()

        # Permet également de saisir directement un code-barres.
        if not produit_depot and nom:
            produit_depot = ProduitDepot.objects.filter(
                produit__code_barres=nom
            ).select_related("produit").first()

        if not produit_depot:
            self.add_error(
                "nom_produit",
                "Ce produit n'existe pas dans le catalogue du dépôt."
            )
            return cleaned_data

        cleaned_data["produit_depot"] = produit_depot

        if not quantite or quantite <= 0:
            self.add_error(
                "quantite",
                "La quantité doit être supérieure à zéro."
            )

        if lot and lot.produit_id != produit_depot.pk:
            self.add_error(
                "lot_depot",
                "Ce lot ne correspond pas au produit sélectionné."
            )

        return cleaned_data

from django.forms.models import BaseInlineFormSet, inlineformset_factory


class VirementLigneFormSet(BaseInlineFormSet):

    def clean(self):

        super().clean()

        if any(self.errors):
            return

        from .services import repartir_quantite_lots

        aujourd_hui = timezone.localdate()

        quantites_par_lot = {}
        quantites_automatiques = {}

        produits = {}

        # 1. Récupérer les demandes manuelles et automatiques.
        for form in self.forms:

            if not form.cleaned_data:
                continue

            if form.cleaned_data.get("DELETE"):
                continue

            produit_depot = form.cleaned_data.get("produit_depot")
            lot = form.cleaned_data.get("lot_depot")
            quantite = form.cleaned_data.get("quantite")

            if not produit_depot and not lot and not quantite:
                continue

            if not produit_depot or not quantite:
                raise forms.ValidationError(
                    "Chaque ligne doit contenir un produit et une quantité."
                )

            if quantite <= 0:
                raise forms.ValidationError(
                    "Chaque quantité doit être supérieure à zéro."
                )

            produits[produit_depot.pk] = produit_depot

            if lot:

                if lot.produit_id != produit_depot.pk:
                    raise forms.ValidationError(
                        "Le lot ne correspond pas au produit sélectionné."
                    )

                if (
                        lot.date_expiration
                        and lot.date_expiration <= aujourd_hui
                ):
                    raise forms.ValidationError(
                        f"Le lot {lot.numero_lot} est expiré."
                    )

                quantites_par_lot[lot.pk] = (
                        quantites_par_lot.get(lot.pk, 0) + quantite
                )

            else:

                quantites_automatiques[produit_depot.pk] = (
                        quantites_automatiques.get(produit_depot.pk, 0)
                        + quantite
                )

        if not produits:
            raise forms.ValidationError(
                "Ajoute au moins un produit à transférer."
            )

        # 2. Vérifier les quantités des lots choisis manuellement.
        lots_manuels = LotDepot.objects.filter(
            pk__in=quantites_par_lot.keys()
        )

        lots_manuels = {lot.pk: lot for lot in lots_manuels}

        for lot_id, quantite in quantites_par_lot.items():

            lot = lots_manuels[lot_id]

            if quantite > lot.quantite:
                raise forms.ValidationError(
                    f"Stock insuffisant pour le lot "
                    f"{lot.numero_lot or lot.pk}. "
                    f"Disponible : {lot.quantite}, demandé : {quantite}."
                )

        # 3. Réserver les quantités manuelles avant les répartitions automatiques.
        for produit_id, quantite_demandee in quantites_automatiques.items():
            produit_depot = produits[produit_id]

            lots = LotDepot.objects.filter(
                produit=produit_depot,
                quantite__gt=0
            ).filter(
                models.Q(date_expiration__isnull=True) |
                models.Q(date_expiration__gt=aujourd_hui)
            )

            repartir_quantite_lots(
                produit_depot,
                quantite_demandee,
                list(lots),
                quantites_reservees=quantites_par_lot
            )




# Cette déclaration sera placée dans admin.py,
# où le modèle ExpeditionVirement sera disponible.

