from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.urls import path
from django.shortcuts import redirect, get_object_or_404
from dal import autocomplete  # ✅ ← ajout essentiel ici
from produits.models import Lot
# APRÈS (BON)
from django.utils.html import format_html
from .utils import vendre_fefo
import logging
from django import forms
from django.contrib import admin
from .models import Vente, LigneVente
from .forms import DepenseForm
from .forms import VenteForm, LigneVenteForm
# APRÈS (BON)
from django.core.exceptions import ValidationError
from django.forms.models import BaseInlineFormSet

from django.db import transaction
from django.core.exceptions import ValidationError

from produits.models import Produit, Lot, synchroniser_stock
from ventes.services import vendre_fefo
from django.contrib import messages
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db.models import F
from django.utils import timezone

class LigneVenteInlineFormSet(BaseInlineFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        aujourd_hui = timezone.localdate()

        lignes_valides = []

        for form in self.forms:
            if not hasattr(form, "cleaned_data"):
                continue

            data = form.cleaned_data

            if not data or data.get("DELETE"):
                continue

            produit = data.get("produit")
            quantite = data.get("quantite")
            lot = data.get("lot")

            if not produit or quantite is None:
                continue

            quantite = Decimal(str(quantite))

            if quantite <= 0:
                form.add_error(
                    "quantite",
                    "La quantité doit être supérieure à zéro."
                )
                continue

            lignes_valides.append({
                "form": form,
                "produit": produit,
                "quantite": quantite,
                "lot": lot,
            })

        if not lignes_valides:
            raise ValidationError(
                "Impossible d'enregistrer une vente sans au moins un produit."
            )

        # Restaurer virtuellement les quantités des anciennes lignes
        # pour permettre la modification d'une vente existante.
        anciennes_quantites = {}

        if self.instance.pk:
            anciennes_lignes = LigneVente.objects.filter(
                vente=self.instance,
                lot__isnull=False
            )

            for ancienne in anciennes_lignes:
                anciennes_quantites[ancienne.lot_id] = (
                    anciennes_quantites.get(
                        ancienne.lot_id, Decimal("0")
                    ) + ancienne.quantite
                )

        produits_ids = {
            ligne["produit"].pk for ligne in lignes_valides
        }

        lots = list(
            Lot.objects.filter(
                produit_id__in=produits_ids,
                quantite__gt=0
            ).order_by(
                F("date_expiration").asc(nulls_last=True),
                "date_arrivage",
                "horodateur",
                "pk"
            )
        )

        # Quantités virtuellement disponibles par lot
        stocks = {}

        for lot_obj in lots:
            if (
                lot_obj.date_expiration
                and lot_obj.date_expiration < aujourd_hui
            ):
                continue

            stocks[lot_obj.pk] = (
                lot_obj.quantite
                + anciennes_quantites.get(
                    lot_obj.pk, Decimal("0")
                )
            )

        # Vérifier chaque ligne sans modifier la base de données
        for ligne in lignes_valides:

            form = ligne["form"]
            produit = ligne["produit"]
            quantite = ligne["quantite"]
            lot_selectionne = ligne["lot"]

            if lot_selectionne:

                disponible = stocks.get(
                    lot_selectionne.pk, Decimal("0")
                )

                if disponible < quantite:
                    form.add_error(
                        "quantite",
                        f"Stock insuffisant dans le lot sélectionné. "
                        f"Disponible : {disponible}, demandé : {quantite}."
                    )
                else:
                    stocks[lot_selectionne.pk] -= quantite

            else:
                reste = quantite

                lots_produit = [
                    lot_obj for lot_obj in lots
                    if lot_obj.produit_id == produit.pk
                    and lot_obj.pk in stocks
                ]

                for lot_obj in lots_produit:
                    disponible = stocks[lot_obj.pk]

                    if disponible <= 0:
                        continue

                    prendre = min(disponible, reste)
                    stocks[lot_obj.pk] -= prendre
                    reste -= prendre

                    if reste <= 0:
                        break

                if reste > 0:
                    form.add_error(
                        "quantite",
                        f"Stock insuffisant pour {produit}. "
                        f"Quantité manquante : {reste}."
                    )
class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    form = LigneVenteForm
    formset = LigneVenteInlineFormSet
    extra = 1
    fields = ("scan_code_barres", "produit", "lot", "quantite")

    verbose_name = "Ligne de vente"
    verbose_name_plural = format_html(
        '<div style="display:flex; justify-content:space-between; '
        'align-items:center; width:100%;">'
        '<strong>LIGNES DE VENTE</strong>'
        '<span>Total général : '
        '<strong id="total-general-vente">0,00</strong>'
        '</span></div>'
    )

@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    form = VenteForm

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("ventes.view_vente")

    def has_add_permission(self, request):
        return request.user.has_perm("ventes.add_vente")

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("ventes.change_vente")

    def has_delete_permission(self, request, obj=None):
        return request.user.has_perm("ventes.delete_vente")

    list_display = (
        "id",
        "date_vente",
        "client",
        "utilisateur",
        "mode_prix",
        "mode_paiement",
        "total",
        "statut_colored",
        "ticket_button",
        "facture_button",# ✅ OK ici
        "rapport_button",
    )

    list_filter = (
        "date_vente",
        "utilisateur",
        "mode_prix",
        "statut",
    )

    search_fields = ("client", "id")
    ordering = ("-date_vente",)
    inlines = [LigneVenteInline]

    fieldsets = (
        ("Informations générales", {
            "fields": (("client", "utilisateur", "mode_prix", "mode_paiement"),),
        }),
        ("Paiement à crédit", {
            "fields": (("creancier", "numero_tele", "montant_a_payer"),),
        }),
    )

    actions = ["annuler_ventes"]


    def ticket_button(self, obj):
        return format_html(
            '<a class="button" target="_blank" href="{}">Ticket</a>',
            reverse("ventes:ticket_vente", args=[obj.id])
        )

    ticket_button.short_description = "Ticket"

    def facture_button(self, obj):
        return format_html(
            '<a class="button" target="_blank" href="{}">Facture</a>',
            reverse("ventes:facture_vente", args=[obj.id])
        )

    facture_button.short_description = "Facture"

    # -------- Statut coloré --------
    def statut_colored(self, obj):
        if obj.statut == "annulee":
            return format_html(
                '<span style="color:white;background:red;padding:3px 8px;border-radius:5px;">Annulée</span>')
        return format_html(
            '<span style="color:white;background:green;padding:3px 8px;border-radius:5px;">Validée</span>')

    statut_colored.short_description = "Statut"

    # -------- Action groupée --------
    def annuler_ventes(self, request, queryset):
        if not self.has_change_permission(request):
            raise PermissionDenied

        total = 0

        for vente in queryset:
            if vente.statut != "annulee":
                vente.annuler()
                total += 1

        self.message_user(
            request,
            f"{total} vente(s) annulée(s) et stock restauré.",
            level=messages.SUCCESS
        )

    annuler_ventes.short_description = (
        "Annuler la vente (soft-delete) et restaurer le stock"
    )

    # -------- Sauvegarde des lignes --------

    @transaction.atomic
    def save_formset(self, request, form, formset, change):

        if formset.model != LigneVente:
            return super().save_formset(request, form, formset, change)

        vente = form.instance

        if vente.statut == "annulee":
            raise ValidationError(
                "Impossible de modifier une vente déjà annulée."
            )

        # 1. Sauvegarder les informations du formset
        # Django initialise ainsi new_objects, changed_objects, deleted_objects.
        instances = formset.save(commit=False)

        # 2. Récupérer les anciennes lignes
        anciennes_lignes = list(
            LigneVente.objects.filter(vente=vente)
        )

        # 3. Préparer les nouvelles lignes
        nouvelles_lignes = []

        for ligne_form in formset.forms:

            if not hasattr(ligne_form, "cleaned_data"):
                continue

            data = ligne_form.cleaned_data

            if not data or data.get("DELETE"):
                continue

            produit = data.get("produit")
            quantite = data.get("quantite")
            lot = data.get("lot")

            if produit and quantite:
                nouvelles_lignes.append({
                    "produit": produit,
                    "quantite": quantite,
                    "lot": lot,
                })

        # 4. Verrouiller les produits concernés
        produits_ids = {
            ligne.produit_id for ligne in anciennes_lignes
        }

        produits_ids.update(
            ligne["produit"].pk for ligne in nouvelles_lignes
        )

        produits = list(
            Produit.objects.select_for_update()
                .filter(pk__in=produits_ids)
                .order_by("pk")
        )

        # 5. Restaurer les anciens lots
        for ancienne in anciennes_lignes:

            if ancienne.lot_id:
                lot = Lot.objects.select_for_update().get(
                    pk=ancienne.lot_id
                )

                lot.quantite += ancienne.quantite
                lot.save(update_fields=["quantite"])

        # 6. Supprimer les anciennes lignes
        LigneVente.objects.filter(vente=vente).delete()

        # 7. Synchroniser les stocks
        for produit in produits:
            synchroniser_stock(produit)

        # 8. Recréer les lignes par le service FEFO/FIFO
        for ligne in nouvelles_lignes:
            vendre_fefo(
                vente=vente,
                produit=ligne["produit"],
                quantite_demandee=ligne["quantite"],
                lot_selectionne=ligne["lot"],
            )


        # 9. Finaliser le formset pour Django Admin
        formset.save_m2m()

        # Initialiser les attributs attendus par Django Admin
        formset.new_objects = []
        formset.changed_objects = []
        formset.deleted_objects = []

    
    # -------- URLs personnalisées --------
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("<int:vente_id>/annuler/", self.admin_site.admin_view(self.annuler_vente_view),
                 name="ventes_vente_annuler"),
        ]
        return custom_urls + urls

    def annuler_vente_view(self, request, vente_id):
        vente = get_object_or_404(Vente, pk=vente_id)

        if not self.has_change_permission(request, vente):
            raise PermissionDenied

        if vente.statut == "annulee":
            self.message_user(
                request,
                "Cette vente est déjà annulée.",
                level=messages.WARNING
            )
        else:
            vente.annuler()
            self.message_user(
                request,
                f"Vente {vente.id} annulée et stock restauré.",
                level=messages.SUCCESS
            )

        return redirect("admin:ventes_vente_changelist")

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        vente = get_object_or_404(Vente, pk=object_id)
        if vente.statut != "annulee" and self.has_change_permission(request, vente):
            extra_context["extra_actions"] = format_html(
                '<a class="button" style="background:red;color:white;padding:6px 12px;'
                'border-radius:5px;margin-left:10px;" href="{}">Annuler</a>',
                f"{object_id}/annuler/"
            )
        return super().change_view(request, object_id, form_url, extra_context=extra_context)

    def save_model(self, request, obj, form, change):

        # Associer automatiquement le créateur à une nouvelle vente
        obj._enregistre_par = request.user

        if not change:
            obj.utilisateur = request.user

        # Gestion du paiement à crédit
        obj.mode_paiement = form.cleaned_data.get(
            "mode_paiement",
            obj.mode_paiement
        )

        if obj.mode_paiement == "credit":
            obj.creancier = form.cleaned_data.get("creancier")
            obj.numero_tele = form.cleaned_data.get("numero_tele")
            obj.montant_a_payer = form.cleaned_data.get("montant_a_payer")
        else:
            obj.creancier = None
            obj.numero_tele = None
            obj.montant_a_payer = None

        super().save_model(request, obj, form, change)

    def response_add(self, request, obj, post_url_continue=None):
        return redirect(
            "ventes:ticket_vente",
            vente_id=obj.pk
        )

    def render_change_form(self, request, context, add=False, change=False, form_url="", obj=None):

        if "extra_actions" in context:

            # On utilise le champ client, qui existe dans ton fieldset
            champ = context["adminform"].form.fields.get("client")

            if champ:
                champ.help_text = format_html(
                    "{} {}",
                    champ.help_text or "",
                    context["extra_actions"]
                )

        return super().render_change_form(
            request, context, add, change, form_url, obj
        )

    # Pour empêcher le Django admin de réinitialiser Select2
    autocomplete_fields = ()

    # ✅ Media bien au bon endroit

    class Media:
        css = {
            'all': (
                'autocomplete_light/select2.css',  # CSS nécessaire pour Select2
                'css/vente_mise_en_forme.css',
            )
        }
        """js = [
            'autocomplete_light/select2.js',  # le JS de Select2
            'autocomplete_light/autocomplete.init.js',  # init DAL
            'autocomplete_light/autocomplete.js',  # core DAL
            'ventes/js/admin_autocomplete.js',  # ton JS perso
            'ventes/js/mode_paiement.js',  # ton JS pour paiement
            'ventes/js/vente_scanner.js',
        ]"""
        js = [
            'autocomplete_light/select2.js',
            'autocomplete_light/autocomplete_light.js',
            'ventes/js/admin_autocomplete.js',
            'ventes/js/mode_paiement.js',
            'ventes/js/vente_scanner.js',
        ]

    def rapport_button(self, obj):
        url = reverse("ventes:rapport_ventes")
        return format_html('<a class="button" target="_blank" href="{}">Rapport</a>', url)

    rapport_button.short_description = "Rapport"


from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=Vente)
def create_or_update_credit(sender, instance, **kwargs):
    
    #Crée ou met à jour le Credit automatiquement lors de la sauvegarde d'une vente en crédit.
    #Remplit tous les champs nécessaires.
    
    if instance.mode_paiement == 'credit':
        # Récupérer le nom du vendeur
        if instance.utilisateur:
            nom_vendeur = instance.utilisateur.get_full_name() if hasattr(instance.utilisateur, "get_full_name") else instance.utilisateur.username
        else:
            nom_vendeur = ''

        # Créer ou mettre à jour le Credit
        Credit.objects.update_or_create(
            vente=instance,
            defaults={
                'nom_client': instance.client or '',
                'creancier': instance.creancier or '',
                'numero_tele': instance.numero_tele or 0,
                'montant_a_payer': instance.montant_a_payer or 0,
                'statut': 'en_cours',
            }
        )


from django.utils.html import format_html
from django.contrib import admin
from .models import Credit

@admin.register(Credit)
class CreditAdmin(admin.ModelAdmin):

    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_add_permission(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_change_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_delete_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )
    list_display = (
        'colored_vente',  # vente colorée selon le statut de la vente
        'nom_client',
        'creancier',
        'numero_tele',
        'montant_a_payer',
        'colored_statut',  # statut du crédit
        'date_creation',
    )

    list_filter = ('statut',)
    search_fields = ('vente__id', 'nom_client', 'creancier')

    # ⚡ Statut du crédit
    def colored_statut(self, obj):
        # transformer le statut en format "standard" pour le mapping
        statut_affiche = obj.statut.replace("_", " ").capitalize()  # pour affichage
        statut_map = statut_affiche.lower()  # pour chercher dans class_map en minuscule

        class_map = {
            "en cours": "statut-en-cours",
            "payé": "statut-paye",
            "partiel": "statut-partiel",
        }

        css_class = class_map.get(statut_map, "")
        return format_html('<span class="{}">{}</span>', css_class, statut_affiche)

    colored_statut.short_description = "Statut"

    # ⚡ Vente associée colorée selon le statut de la vente
    def colored_vente(self, obj):
        if not obj.vente:
            return "-"
        class_map = {
            "valide": "statut-valide",
            "annulee": "statut-annule",
        }
        css_class = class_map.get(getattr(obj.vente, "statut", "").lower(), "")
        return format_html('<span class="{}">{}</span>', css_class, str(obj.vente))

    colored_vente.short_description = "Vente associée"
    class Media:
        css = {
            "all": ("css/credit_mise_en_form.css",)
        }

from django.contrib import admin, messages

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Sum
from .models import Paiement, Credit, Depense

class PaiementForm(forms.ModelForm):

    class Media:
        js = ("ventes/js/paiement.js",)

    total_credits = forms.DecimalField(
        label="Total crédits du client",
        max_digits=12,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(attrs={
            'readonly': 'readonly',
            'id': 'id_total_credits'
        })
    )

    nom_client = forms.CharField(
        label="Nom du client",
        widget=autocomplete.ListSelect2(
            url='ventes:client-autocomplete',
            attrs={'id': 'id_nom_client'}
        )
    )

    class Meta:
        model = Paiement
        fields = ["nom_client", "total_credits", "montant"]

    # 🔒 VALIDATION CRITIQUE
    def clean(self):
        cleaned_data = super().clean()

        nom_client = cleaned_data.get("nom_client")
        montant = cleaned_data.get("montant")

        if not nom_client or montant is None:
            return cleaned_data

        # 🔍 Total crédits actifs (vente validée seulement)
        total_credits = Credit.objects.filter(
            nom_client__iexact=nom_client,
            vente__statut__iexact="valide"
        ).exclude(
            statut__iexact="payé"
        ).aggregate(
            total=Sum("montant_a_payer")
        )["total"] or 0

        if montant > total_credits:
            raise ValidationError(
                f"❌ Montant saisi ({montant}) supérieur au total des crédits ({total_credits})."
            )

        return cleaned_data

from django.urls import reverse
from django.utils.html import format_html
@admin.register(Paiement)
class PaiementAdmin(admin.ModelAdmin):
    form = PaiementForm

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("ventes.view_paiement")

    def has_add_permission(self, request):
        return request.user.has_perm("ventes.add_paiement")

    def has_change_permission(self, request, obj=None):
        return request.user.has_perm("ventes.change_paiement")

    def has_delete_permission(self, request, obj=None):
        return request.user.has_perm("ventes.delete_paiement")

    """def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_add_permission(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(
                name__in=["Administrateur", "Vendeur"]
            ).exists()
        )

    def has_change_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_delete_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )"""


    class Media:
        js = (
            'admin/js/jquery.init.js',
            'ventes/js/paiement.js',
        )
        """css = {
            'all': ('css/select2.min.css',)
        }"""
        css = {
            'all': ('vendor/select2/dist/css/select2.min.css',)
        }

        # ➕ Ajouter recherche
    search_fields = ("nom_client", "credit__vente__id")

        # ➕ Ajouter filtres à droite
    list_filter = ("date_paiement", "utilisateur", "annule")

    list_display = ("nom_client", "credit", "montant_avant", "montant",
                    "montant_restant_apres", "annule", "date_paiement",  "ticket_button")

    def ticket_button(self, obj):
        url = reverse("ventes:ticket_paiement", args=[obj.id])
        return format_html(
            '<a class="button" target="_blank" href="{}">🧾 Ticket</a>',
            url
        )

    ticket_button.short_description = "Ticket"

    def save_model(self, request, obj, form, change):

        nom = obj.nom_client
        factures_touchees = []  # 👈 AJOUT ICI

        # 🔍 Récupérer tous les crédits du client (en cours + partiel)
        credits = Credit.objects.filter(
            nom_client__iexact=nom,
            statut__in=["En cours", "Partiel", "en cours", "en_cours"],
            vente__statut__iexact = "valide"  # exclut les ventes annulées
        ).order_by("date_creation")  # du plus ancien au plus récent

        if not credits.exists():
            raise ValueError(f"Aucun crédit trouvé pour le client {nom}")

        montant_paye = obj.montant
        total_initial = sum(c.montant_a_payer for c in credits)

        obj.montant_avant = total_initial  # total avant paiement

        # 🔥 RÉPARTITION PROPORTIONNELLE
        for credit in credits:
            if montant_paye <= 0:
                break

            if credit.vente:
                factures_touchees.append(str(credit.vente.id))

            if credit.montant_a_payer <= montant_paye:
                montant_paye -= credit.montant_a_payer
                credit.montant_a_payer = 0
                credit.statut = "Payé"
            else:
                credit.montant_a_payer -= montant_paye
                credit.statut = "En cours"
                montant_paye = 0

            credit.save()

        # 🔢 Calcul du reste total
        reste_total = sum(c.montant_a_payer for c in credits)
        obj.montant_restant_apres = reste_total

        # 🧩 Associer le paiement au crédit le plus récent
        # (juste pour ne pas laisser vide)
        obj.credit = credits.last()

        obj.utilisateur = request.user
        obj.factures = ", ".join(sorted(set(factures_touchees)))

        super().save_model(request, obj, form, change)

    def response_add(self, request, obj, post_url_continue=None):
        return redirect(
            "ventes:ticket_paiement",
            paiement_id=obj.pk
        )

    def delete_model(self, request, obj):

        if not self.has_delete_permission(request, obj):
            raise PermissionDenied
        """
        🧨 Annulation d’un paiement : on remet les crédits comme s’il n'avait jamais été payé
        """
        nom = obj.nom_client

        # Récupérer les crédits du client du plus ancien au plus récent
        credits = Credit.objects.filter(
            nom_client__iexact=nom
        ).order_by("date_creation")

        montant_a_rendre = obj.montant  # montant du paiement annulé

        for credit in credits:
            if montant_a_rendre <= 0:
                break

            # Le crédit était totalement payé ?
            if credit.montant_a_payer == 0:
                credit.montant_a_payer = min(credit.montant_total, montant_a_rendre)
                montant_a_rendre -= credit.montant_a_payer
                credit.statut = "En cours"

            else:
                # Crédit partiellement payé
                credit.montant_a_payer += montant_a_rendre
                montant_a_rendre = 0
                credit.statut = "En cours"

            credit.save()

        super().delete_model(request, obj)
    actions = ["annuler_paiement"]

    @admin.action(description="Annuler le paiement sélectionné")
    def annuler_paiement(self, request, queryset):

        if not self.has_change_permission(request):
            raise PermissionDenied
        for paiement in queryset:
            if paiement.annule:
                continue  # déjà annulé
            nom = paiement.nom_client
            montant_a_rendre = paiement.montant

            credits = Credit.objects.filter(
                nom_client__iexact=nom
            ).order_by("date_creation")

            for credit in credits:
                if montant_a_rendre <= 0:
                    break
                credit.montant_a_payer += montant_a_rendre
                credit.statut = "En cours"
                credit.save()
                montant_a_rendre = 0

            paiement.annule = True
            paiement.save()  # ⚡ ligne conservée, mais marquée annulée

        self.message_user(request, "Paiement(s) annulé(s) et crédits restaurés avec succès.")

    @admin.display(description="Montant payé")
    def montant_affiche(self, obj):
        if obj.annule:
            return "❌ Annulé"
        return f"{obj.montant} $"

from django.utils.html import format_html

@admin.register(Depense)
class DepenseAdmin(admin.ModelAdmin):
    form = DepenseForm


    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_add_permission(self, request):
        return (
            request.user.is_superuser
            or request.user.groups.filter(
                name__in=["Administrateur", "Vendeur"]
            ).exists()
        )

    def has_change_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_delete_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    list_display = ("date", "libelle", "montant_dollar", "vendeur")
    list_filter = ("date", "vendeur")
    search_fields = ("libelle",)

    def montant_dollar(self, obj):
        return format_html("<strong>{} $</strong>", obj.montant)

    montant_dollar.short_description = "Montant"

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.vendeur = request.user
        super().save_model(request, obj, form, change)

@admin.register(LigneVente)
class LigneVenteReadonlyAdmin(admin.ModelAdmin):
    list_display = ("vente", "produit", "lot", "quantite", "prix_unitaire", "montant")
    list_filter = ("produit", "vente__date_vente")
    search_fields = ("produit__nom", "vente__id")
    ordering = ("-vente__date_vente",)


    def has_view_permission(self, request, obj=None):
        return (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.has_perm("ventes.delete_vente")
