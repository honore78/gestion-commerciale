from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html

from produits.models import Lot, synchroniser_stock

from django.shortcuts import redirect
from django.urls import path, reverse
from django.shortcuts import get_object_or_404, render
from django.utils.html import format_html
from .services import repartir_quantite_lots
from django.db import models
from django.urls import path
from django.http import JsonResponse
from django.contrib import admin, messages
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from produits.models import (
    Produit,
    Lot,
    synchroniser_stock,
)

from .models import (
    ProduitDepot,
    LotDepot,
    StockDepot,
    Virement,
    ExpeditionVirement,
    synchroniser_stock_depot,
)

from .forms import (
    ProduitDepotForm,
    LotDepotForm,
    VirementLigneForm,
    VirementLigneFormSet,
)



@admin.register(ProduitDepot)
class ProduitDepotAdmin(admin.ModelAdmin):
    form = ProduitDepotForm

    fields = (
        "nom",
        "description",
        "prix_detail",
        "prix_gros",
        "seuil_critique",
        "code_barres",
        "unite",
        "date_ajout",
    )

    readonly_fields = ("date_ajout",)

    list_display = (
        "code_produit",
        "code_barres",
        "nom_produit",
        "unite",
        "prix_detail",
        "prix_gros",
        "seuil_critique",
        "stock_actuel",
    )

    search_fields = (
        "produit__code_produit",
        "produit__code_barres",
        "produit__nom",
    )

    ordering = ("produit__nom",)

    def code_produit(self, obj):
        return obj.produit.code_produit
    code_produit.short_description = "Code produit (SKU)"
    code_produit.admin_order_field = "produit__code_produit"

    def code_barres(self, obj):
        return obj.produit.code_barres or "-"
    code_barres.short_description = "Code-barres"
    code_barres.admin_order_field = "produit__code_barres"

    def nom_produit(self, obj):
        return obj.produit.nom
    nom_produit.short_description = "Nom du produit"
    nom_produit.admin_order_field = "produit__nom"

    def unite(self, obj):
        return obj.produit.unite or "—"

    unite.short_description = "Unité"
    unite.admin_order_field = "produit__unite"

    def prix_detail(self, obj):
        return obj.produit.prix_detail
    prix_detail.short_description = "Prix de détail"
    prix_detail.admin_order_field = "produit__prix_detail"

    def prix_gros(self, obj):
        return obj.produit.prix_gros
    prix_gros.short_description = "Prix de gros"
    prix_gros.admin_order_field = "produit__prix_gros"

    def seuil_critique(self, obj):
        return obj.produit.seuil_critique
    seuil_critique.short_description = "Seuil critique"
    seuil_critique.admin_order_field = "produit__seuil_critique"

    def stock_actuel(self, obj):
        from .models import synchroniser_stock_depot
        stock = synchroniser_stock_depot(obj)
        return stock.quantite
    stock_actuel.short_description = "Stock actuel"

    def save_model(self, request, obj, form, change):

        if change and obj.pk:
            # Récupérer le produit déjà associé à cette fiche du dépôt
            produit = obj.produit

            # Mettre à jour ses informations
            produit.nom = form.cleaned_data["nom"]
            produit.description = form.cleaned_data.get("description") or ""
            produit.prix_detail = form.cleaned_data["prix_detail"]
            produit.prix_gros = form.cleaned_data.get("prix_gros")
            produit.seuil_critique = form.cleaned_data.get("seuil_critique") or 0
            produit.code_barres = form.cleaned_data.get("code_barres") or None
            produit.unite = form.cleaned_data.get("unite") or "pcs"

            produit.save()

        else:
            # Recherche d'un produit existant
            produit = form.cleaned_data.get("produit_existant")

            if produit is None:
                code_barres = form.cleaned_data.get("code_barres") or None

                if code_barres:
                    produit = Produit.objects.filter(
                        code_barres=code_barres
                    ).first()

                # Créer uniquement si le produit n'existe pas
                if produit is None:
                    produit = Produit.objects.create(
                        nom=form.cleaned_data["nom"],
                        description=form.cleaned_data.get("description") or "",
                        prix_detail=form.cleaned_data["prix_detail"],
                        prix_gros=form.cleaned_data.get("prix_gros"),
                        seuil_critique=form.cleaned_data.get("seuil_critique") or 0,
                        code_barres=code_barres,
                        unite=form.cleaned_data.get("unite") or "pcs",
                    )

            obj.produit = produit

        super().save_model(request, obj, form, change)




from .forms import LotDepotForm


@admin.register(LotDepot)
class LotDepotAdmin(admin.ModelAdmin):

    form = LotDepotForm

    list_display = (
        "id",
        "date_enregistrement",
        "produit_nom",
        "numero_lot",
        "quantite",
        "prix_achat_unitaire",
        "date_arrivage",
        "date_expiration_alerte",
        "fournisseur",
        "quantite_entree",
    )

    search_fields = (
        "produit__produit__nom",
        "produit__produit__code_produit",
        "produit__produit__code_barres",
        "numero_lot",
        "fournisseur",
    )

    list_filter = (
        "date_arrivage",
        "date_expiration",
        "fournisseur",
    )

    readonly_fields = ("horodateur",)

    ordering = ("-horodateur",)

    def get_fields(self, request, obj=None):
        return (
            "code_barres_scane",
            "nom_produit",
            "numero_lot",
            "quantite_entree",
            "quantite",
            "prix_achat_unitaire",
            "date_arrivage",
            "date_expiration",
            "fournisseur",
            "horodateur",
        )

    def delete_model(self, request, obj):
        produit_depot_id = obj.produit_id

        super().delete_model(request, obj)

        produit_depot = ProduitDepot.objects.filter(
            pk=produit_depot_id
        ).first()

        if produit_depot:
            synchroniser_stock_depot(produit_depot)

    def delete_queryset(self, request, queryset):
        produits_depot_ids = list(
            queryset.values_list(
                "produit_id",
                flat=True
            ).distinct()
        )

        super().delete_queryset(request, queryset)

        for produit_depot in ProduitDepot.objects.filter(
                pk__in=produits_depot_ids
        ):
            synchroniser_stock_depot(produit_depot)

    def get_readonly_fields(self, request, obj=None):
        champs = ["horodateur", "quantite"]

        if obj:
            champs.append("quantite_entree")

        return champs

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
        obj.produit = form.cleaned_data["produit_depot"]
        super().save_model(request, obj, form, change)

    def date_enregistrement(self, obj):
        return obj.horodateur
    date_enregistrement.short_description = "Date d'enregistrement"
    date_enregistrement.admin_order_field = "horodateur"

    def produit_nom(self, obj):
        return obj.produit.produit.nom
    produit_nom.short_description = "Produit"
    produit_nom.admin_order_field = "produit__produit__nom"

    class Media:
        js = ("js/lot_depot_scanner.js",
              "js/alertes_lots.js",
              )



@admin.register(StockDepot)
class StockDepotAdmin(admin.ModelAdmin):
    list_display = ("produit", "quantite", "updated_at")

    search_fields = (
        "produit__produit__nom",
        "produit__produit__code_produit",
        "produit__produit__code_barres",
    )

    readonly_fields = ("produit", "quantite", "updated_at")
    has_add_permission = lambda self, request: False
    has_delete_permission = lambda self, request, obj=None: False





class VirementInline(admin.TabularInline):

    model = Virement
    form = VirementLigneForm
    formset = VirementLigneFormSet

    fk_name = "expedition"

    extra = 0
    min_num = 1
    validate_min = True
    can_delete = False

    fields = (
        "nom_produit",
        "lot_depot",
        "quantite",

    )

    verbose_name = "Lot à transférer"
    verbose_name_plural = "Lots à transférer"

    class Media:
        js = (
            "depot/js/virement_lots.js",
            "js/virement_scanner.js",
        )
        css = {
            "all": (
                "depot/css/virement_lots.css",
            )
        }

    def has_add_permission(self, request, obj=None):
        return obj is None or obj.pk is None

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.pk:
            return (
                "nom_produit",
                "lot_depot",
                "quantite",
                "commentaire",
            )
        return ()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ExpeditionVirement)
class ExpeditionVirementAdmin(admin.ModelAdmin):

    inlines = [VirementInline]

    list_display = (
        "id",
        "date_creation",
        "utilisateur",
        "statut",
        "commentaire",
        "nombre_lignes",
    )

    list_filter = (
        "statut",
        "date_creation",
    )

    search_fields = (
        "commentaire",
        "utilisateur__username",
        "lignes__lot_depot__produit__produit__nom",
        "lignes__lot_depot__numero_lot",
    )

    exclude = (
        "commentaire",
        "date_creation",
        "utilisateur",
        "statut",
    )

    readonly_fields = (
        "date_creation",
        "utilisateur",
        "statut",
    )

    def get_urls(self):

        urls = super().get_urls()

        custom_urls = [
            path(
                "lots-disponibles/",
                self.admin_site.admin_view(
                    self.lots_disponibles_view
                ),
                name="depot_expeditionvirement_lots_disponibles",
            ),

            path(
                "<int:expedition_id>/ticket/",
                self.admin_site.admin_view(
                    self.ticket_view
                ),
                name="depot_expeditionvirement_ticket",
            ),
        ]

        return custom_urls + urls

    def ticket_view(self, request, expedition_id):

        expedition = get_object_or_404(
            ExpeditionVirement.objects.select_related(
                "utilisateur"
            ),
            pk=expedition_id
        )

        lignes = expedition.lignes.select_related(
            "lot_depot__produit__produit",
            "utilisateur"
        ).order_by("id")

        context = {
            **self.admin_site.each_context(request),
            "title": f"Ticket de l'expédition n°{expedition.pk}",
            "expedition": expedition,
            "lignes": lignes,
        }

        return render(
            request,
            "admin/depot/expeditionvirement/ticket.html",
            context
        )

    def lots_disponibles_view(self, request):

        nom_produit = (
                request.GET.get("nom_produit") or ""
        ).strip()

        if not nom_produit:
            return JsonResponse({
                "success": False,
                "lots": [],
                "message": "Aucun produit sélectionné."
            })

        produit_depot = ProduitDepot.objects.filter(
            produit__nom__iexact=nom_produit
        ).select_related("produit").first()

        if not produit_depot:
            return JsonResponse({
                "success": False,
                "lots": [],
                "message": "Produit introuvable dans le dépôt."
            })

        aujourd_hui = timezone.localdate()

        lots = LotDepot.objects.filter(
            produit=produit_depot,
            quantite__gt=0
        ).filter(
            models.Q(date_expiration__isnull=True) |
            models.Q(date_expiration__gt=aujourd_hui)
        ).select_related(
            "produit__produit"
        ).order_by(
            "date_expiration",
            "date_arrivage"
        )

        resultat = []

        for lot in lots:
            produit = lot.produit.produit

            resultat.append({
                "id": lot.pk,
                "numero": lot.numero_lot or f"Lot #{lot.pk}",
                "expiration": (
                    lot.date_expiration.strftime("%d/%m/%Y")
                    if lot.date_expiration else "Non définie"
                ),
                "quantite": str(lot.quantite),
                "prix_achat": str(lot.prix_achat_unitaire or 0),
                "prix_detail": str(produit.prix_detail or 0),
                "prix_gros": str(produit.prix_gros or 0),
                "unite": produit.unite,
            })

        return JsonResponse({
            "success": True,
            "lots": resultat
        })

    def get_readonly_fields(self, request, obj=None):
        return ()

    def nombre_lignes(self, obj):
        return obj.lignes.count()

    nombre_lignes.short_description = "Nombre de lots transférés"

    def save_model(self, request, obj, form, change):
        if change:
            raise ValidationError(
                "Une expédition enregistrée ne peut pas être modifiée."
            )

        obj.utilisateur = request.user
        obj.statut = "valide"

        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):

        if formset.model != Virement:
            return super().save_formset(
                request, form, formset, change
            )

        # Préparer le formset sans enregistrer les lignes.
        formset.save(commit=False)

        # Les virements sont créés manuellement plus bas.
        # Éviter que Django Admin traite les lignes temporaires
        # comme des objets Virement réellement ajoutés.
        formset.new_objects = []
        formset.changed_objects = []
        formset.deleted_objects = []

        if formset.initial_form_count() > 0:
            return

        aujourd_hui = timezone.localdate()

        demandes_manuelles = {}
        demandes_automatiques = {}
        produits = {}
        commentaires = {}

        # 1. Lire les lignes saisies.
        for ligne_form in formset.forms:

            if not ligne_form.cleaned_data:
                continue

            if ligne_form.cleaned_data.get("DELETE"):
                continue

            produit_depot = ligne_form.cleaned_data.get("produit_depot")
            lot = ligne_form.cleaned_data.get("lot_depot")
            quantite = ligne_form.cleaned_data.get("quantite")
            commentaire = ligne_form.cleaned_data.get("commentaire", "")

            if not produit_depot and not lot and not quantite:
                continue

            if not produit_depot or not quantite or quantite <= 0:
                raise ValidationError(
                    "Chaque ligne doit contenir un produit et une quantité valide."
                )

            produits[produit_depot.pk] = produit_depot
            commentaires.setdefault(produit_depot.pk, commentaire)

            if lot:

                if lot.produit_id != produit_depot.pk:
                    raise ValidationError(
                        "Le lot sélectionné ne correspond pas au produit."
                    )

                demandes_manuelles[lot.pk] = (
                        demandes_manuelles.get(lot.pk, 0) + quantite
                )

            else:

                demandes_automatiques[produit_depot.pk] = (
                        demandes_automatiques.get(produit_depot.pk, 0)
                        + quantite
                )

        if not produits:
            raise ValidationError(
                "Ajoute au moins un produit à transférer."
            )

        # 2. Verrouiller tous les lots des produits concernés.
        lots_verrouilles = list(
            LotDepot.objects.select_for_update().filter(
                produit_id__in=produits.keys(),
                quantite__gt=0
            ).filter(
                models.Q(date_expiration__isnull=True) |
                models.Q(date_expiration__gt=aujourd_hui)
            ).select_related(
                "produit__produit"
            ).order_by("pk")
        )

        lots = {lot.pk: lot for lot in lots_verrouilles}

        # 3. Vérifier les lots choisis manuellement.
        for lot_id, quantite in demandes_manuelles.items():

            lot = lots.get(lot_id)

            if not lot:
                raise ValidationError(
                    "Un lot sélectionné n'est plus disponible."
                )

            if (
                    lot.date_expiration
                    and lot.date_expiration <= aujourd_hui
            ):
                raise ValidationError(
                    f"Le lot {lot.numero_lot or lot.pk} est expiré."
                )

            if quantite > lot.quantite:
                raise ValidationError(
                    f"Stock insuffisant pour le lot "
                    f"{lot.numero_lot or lot.pk}. "
                    f"Disponible : {lot.quantite}, demandé : {quantite}."
                )

        # 4. Calculer la répartition automatique.
        repartitions = []

        for lot_id, quantite in demandes_manuelles.items():
            repartitions.append((
                lots[lot_id],
                quantite,
                lots[lot_id].produit_id
            ))

        for produit_id, quantite_demandee in demandes_automatiques.items():

            produit_depot = produits[produit_id]

            allocation = repartir_quantite_lots(
                produit_depot,
                quantite_demandee,
                lots_verrouilles,
                quantites_reservees=demandes_manuelles
            )

            for lot, quantite in allocation:
                repartitions.append((
                    lot,
                    quantite,
                    produit_id
                ))

        # 5. Calculer le total à retirer par lot.
        quantites_finales = {}

        for lot, quantite, produit_id in repartitions:
            quantites_finales[lot.pk] = (
                    quantites_finales.get(lot.pk, 0) + quantite
            )

        # Dernière vérification avant toute modification.
        for lot_id, quantite in quantites_finales.items():

            lot = lots[lot_id]

            if quantite > lot.quantite:
                raise ValidationError(
                    f"Stock insuffisant pour le lot "
                    f"{lot.numero_lot or lot.pk}."
                )

        # 6. Déduire les quantités du dépôt.
        for lot_id, quantite in quantites_finales.items():
            lot = lots[lot_id]
            lot.quantite -= quantite
            lot.save(update_fields=["quantite"])

        # 7. Créer les lots au magasin et les lignes de virement.
        produits_magasin = {}
        produits_depot = {}

        for lot_depot, quantite, produit_id in repartitions:
            produit = lot_depot.produit.produit

            lot_magasin = Lot(
                produit=produit,
                numero_lot=lot_depot.numero_lot,
                quantite_entree=quantite,
                quantite=quantite,
                date_arrivage=lot_depot.date_arrivage,
                date_expiration=lot_depot.date_expiration,
                fournisseur=lot_depot.fournisseur,
                prix_achat_unitaire=lot_depot.prix_achat_unitaire,
                origine="virement",
            )

            lot_magasin._enregistre_par = request.user
            lot_magasin.save()

            Virement.objects.create(
                expedition=form.instance,
                lot_depot=lot_depot,
                quantite=quantite,
                lot_magasin=lot_magasin,
                utilisateur=request.user,
                statut="valide",
                commentaire=commentaires.get(produit_id, "")
            )

            produits_magasin[produit.pk] = produit
            produits_depot[lot_depot.produit_id] = lot_depot.produit

        # 8. Synchroniser les stocks du magasin.
        for produit in produits_magasin.values():
            synchroniser_stock(produit)

        # 9. Synchroniser les stocks du dépôt.
        for produit_depot in produits_depot.values():
            synchroniser_stock_depot(produit_depot)

        messages.success(
            request,
            f"Expédition enregistrée : {len(repartitions)} lot(s) "
            f"utilisé(s) pour transférer les quantités demandées."
        )

    def get_model_perms(self, request):
        # Masquer l'ancienne liste dans le menu.
        return {}

    def changelist_view(self, request, extra_context=None):
        # Rediriger l'ancienne liste vers le nouvel historique.
        from django.shortcuts import redirect
        return redirect("admin:depot_virement_changelist")

    def response_add(self, request, obj, post_url_continue=None):
        return redirect(
            "admin:depot_expeditionvirement_ticket",
            expedition_id=obj.pk
        )

    def changeform_view(
        self,
        request,
        object_id=None,
        form_url="",
        extra_context=None
    ):
        # Toute l'opération, y compris l'enregistrement du parent,
        # doit être atomique.
        with transaction.atomic():
            return super().changeform_view(
                request,
                object_id,
                form_url,
                extra_context
            )

    def has_delete_permission(self, request, obj=None):
        return False


""""@admin.register(Virement)
class VirementAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "date_enregistrement",
        "produit_nom",
        "code_produit",
        "numero_lot",
        "quantite_viree",
        "stock_restant_depot",
        "prix_achat_unitaire",
        "date_arrivage",
        "date_expiration",
        "fournisseur",
        "utilisateur",
        "statut",
        "ticket_expedition",
    )

    list_display_links = None

    search_fields = (
        "lot_depot__produit__produit__nom",
        "lot_depot__produit__produit__code_produit",
        "lot_depot__numero_lot",
        "lot_depot__fournisseur",
        "utilisateur__username",
    )

    list_filter = (
        "date_virement",
        "statut",
        "lot_depot__date_arrivage",
        "lot_depot__date_expiration",
    )

    ordering = ("-date_virement", "-id")

    list_select_related = (
        "lot_depot",
        "lot_depot__produit",
        "lot_depot__produit__produit",
        "utilisateur",
    )

    def ticket_expedition(self, obj):
        if not obj.expedition_id:
            return "—"

        url = reverse(
            "admin:depot_expeditionvirement_ticket",
            args=[obj.expedition_id]
        )

        return format_html(
            '<a href="{}" target="_blank" '
            'style="background:#417690;color:white;padding:6px 12px;'
            'border-radius:4px;text-decoration:none;">'
            'Ticket</a>',
            url
        )

    ticket_expedition.short_description = "Ticket"

    def get_queryset(self, request):
        return super().get_queryset(request).filter(
            expedition__isnull=False
        )

    def date_enregistrement(self, obj):
        return obj.date_virement

    date_enregistrement.short_description = "Date d'enregistrement"
    date_enregistrement.admin_order_field = "date_virement"

    def produit_nom(self, obj):
        return obj.lot_depot.produit.produit.nom

    produit_nom.short_description = "Produit"

    def code_produit(self, obj):
        return obj.lot_depot.produit.produit.code_produit

    code_produit.short_description = "Code produit"

    def numero_lot(self, obj):
        return obj.lot_depot.numero_lot

    numero_lot.short_description = "N° lot"

    def quantite_viree(self, obj):
        return obj.quantite

    quantite_viree.short_description = "Quantité transférée"

    def stock_restant_depot(self, obj):
        return obj.lot_depot.quantite

    stock_restant_depot.short_description = "Stock restant dépôt"

    def prix_achat_unitaire(self, obj):
        return obj.lot_depot.prix_achat_unitaire

    prix_achat_unitaire.short_description = "P.A.U"

    def date_arrivage(self, obj):
        return obj.lot_depot.date_arrivage

    date_arrivage.short_description = "Date d'arrivée"

    def date_expiration(self, obj):
        return obj.lot_depot.date_expiration

    date_expiration.short_description = "Date d'expiration"

    def fournisseur(self, obj):
        return obj.lot_depot.fournisseur

    fournisseur.short_description = "Fournisseur"

    # Utiliser les permissions de l'administration des expéditions.
    def has_view_permission(self, request, obj=None):
        return (
            request.user.has_perm("depot.view_expeditionvirement")
            or request.user.has_perm("depot.change_expeditionvirement")
            or request.user.has_perm("depot.add_expeditionvirement")
        )

    def has_add_permission(self, request):
        return request.user.has_perm(
            "depot.add_expeditionvirement"
        )

    # Le bouton Ajouter ouvre le formulaire existant.
    def add_view(self, request, form_url="", extra_context=None):
        from django.shortcuts import redirect

        return redirect(
            "admin:depot_expeditionvirement_add"
        )

    # Historique en lecture seule.
    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
"""

@admin.register(Virement)
class VirementAdmin(admin.ModelAdmin):

    actions = [
        "annuler_virements",
        "supprimer_virements",
    ]

    list_display = (
        "id",
        "date_enregistrement",
        "produit_nom",
        "code_produit",
        "numero_lot",
        "quantite_viree",
        "stock_restant_depot",
        "prix_achat_unitaire",
        "date_arrivage",
        "date_expiration",
        "fournisseur",
        "utilisateur",
        "statut",
        "ticket_expedition",
    )

    list_display_links = ("id",)

    fields = (
        "expedition",
        "lot_depot",
        "lot_magasin",
        "quantite",
        "date_virement",
        "utilisateur",
        "statut",
        "commentaire",
    )

    readonly_fields = (
        "expedition",
        "lot_depot",
        "lot_magasin",
        "date_virement",
        "utilisateur",
        "statut",
        "commentaire",
    )

    search_fields = (
        "lot_depot__produit__produit__nom",
        "lot_depot__produit__produit__code_produit",
        "lot_depot__numero_lot",
        "lot_depot__fournisseur",
        "utilisateur__username",
    )

    list_filter = (
        "date_virement",
        "statut",
        "lot_depot__date_arrivage",
        "lot_depot__date_expiration",
    )

    ordering = ("-date_virement", "-id")

    list_select_related = (
        "lot_depot",
        "lot_depot__produit",
        "lot_depot__produit__produit",
        "lot_magasin",
        "utilisateur",
        "expedition",
    )

    # --------------------------------------------------
    # HISTORIQUE
    # --------------------------------------------------

    def get_queryset(self, request):
        return super().get_queryset(request).filter(
            expedition__isnull=False
        )

    def has_view_permission(self, request, obj=None):
        return (
            request.user.has_perm("depot.view_virement")
            or request.user.has_perm("depot.view_expeditionvirement")
            or request.user.has_perm("depot.change_expeditionvirement")
            or request.user.has_perm("depot.add_expeditionvirement")
        )

    def has_add_permission(self, request):
        return request.user.has_perm(
            "depot.add_expeditionvirement"
        )

    def has_change_permission(self, request, obj=None):
        return (
            request.user.has_perm("depot.change_virement")
            or request.user.has_perm("depot.change_expeditionvirement")
        )

    def has_delete_permission(self, request, obj=None):
        return (
            request.user.has_perm("depot.delete_virement")
            or request.user.has_perm("depot.delete_expeditionvirement")
        )

    # --------------------------------------------------
    # INFORMATIONS
    # --------------------------------------------------

    def date_enregistrement(self, obj):
        return obj.date_virement

    date_enregistrement.short_description = "Date d'enregistrement"
    date_enregistrement.admin_order_field = "date_virement"

    def produit_nom(self, obj):
        return obj.lot_depot.produit.produit.nom

    produit_nom.short_description = "Produit"

    def code_produit(self, obj):
        return obj.lot_depot.produit.produit.code_produit

    code_produit.short_description = "Code produit"

    def numero_lot(self, obj):
        return obj.lot_depot.numero_lot

    numero_lot.short_description = "N° lot"

    def quantite_viree(self, obj):
        return obj.quantite

    quantite_viree.short_description = "Quantité transférée"

    def stock_restant_depot(self, obj):
        return obj.lot_depot.quantite

    stock_restant_depot.short_description = "Stock restant dépôt"

    def prix_achat_unitaire(self, obj):
        return obj.lot_depot.prix_achat_unitaire

    prix_achat_unitaire.short_description = "P.A.U"

    def date_arrivage(self, obj):
        return obj.lot_depot.date_arrivage

    date_arrivage.short_description = "Date d'arrivée"

    def date_expiration(self, obj):
        return obj.lot_depot.date_expiration

    date_expiration.short_description = "Date d'expiration"

    def fournisseur(self, obj):
        return obj.lot_depot.fournisseur

    fournisseur.short_description = "Fournisseur"

    # --------------------------------------------------
    # TICKET
    # --------------------------------------------------

    def ticket_expedition(self, obj):
        if not obj.expedition_id:
            return "—"

        url = reverse(
            "admin:depot_expeditionvirement_ticket",
            args=[obj.expedition_id]
        )

        return format_html(
            '<a href="{}" target="_blank" '
            'style="background:#417690;color:white;'
            'padding:6px 12px;border-radius:4px;'
            'text-decoration:none;">Ticket</a>',
            url
        )

    ticket_expedition.short_description = "Ticket"

    # --------------------------------------------------
    # MODIFICATION D'UNE LIGNE
    # --------------------------------------------------

    def save_model(self, request, obj, form, change):

        if not change:
            raise ValidationError(
                "La création doit passer par une expédition."
            )

        with transaction.atomic():

            ancien = Virement.objects.select_for_update().get(
                pk=obj.pk
            )

            if ancien.statut != "valide":
                raise ValidationError(
                    "Impossible de modifier un virement annulé."
                )

            lot_depot = LotDepot.objects.select_for_update().filter(
                pk=ancien.lot_depot_id
            ).first()

            lot_magasin = Lot.objects.select_for_update().filter(
                pk=ancien.lot_magasin_id
            ).first()

            if not lot_depot or not lot_magasin:
                raise ValidationError(
                    "Modification refusée : un des deux lots a été supprimé."
                )

            if lot_magasin.origine != "virement":
                raise ValidationError(
                    "Le lot du magasin ne correspond pas à un virement."
                )

            if (
                lot_magasin.produit_id
                != lot_depot.produit.produit_id
            ):
                raise ValidationError(
                    "Les produits des deux lots ne correspondent pas."
                )

            if lot_magasin.quantite != ancien.quantite:
                raise ValidationError(
                    "Modification refusée : le lot du magasin "
                    "a été consommé ou sa quantité a changé."
                )

            nouvelle_quantite = obj.quantite

            if nouvelle_quantite <= 0:
                raise ValidationError(
                    "La quantité doit être supérieure à zéro."
                )

            difference = nouvelle_quantite - ancien.quantite

            if difference > lot_depot.quantite:
                raise ValidationError(
                    "Stock insuffisant dans le dépôt pour cette modification."
                )

            # Ajustement du lot du dépôt.
            lot_depot.quantite -= difference
            lot_depot.save(update_fields=["quantite"])

            # Ajustement du lot du magasin.
            lot_magasin.quantite = nouvelle_quantite
            lot_magasin.quantite_entree = nouvelle_quantite
            lot_magasin.save(
                update_fields=["quantite", "quantite_entree"]
            )

            # Protéger les informations d'origine.
            obj.expedition_id = ancien.expedition_id
            obj.lot_depot_id = ancien.lot_depot_id
            obj.lot_magasin_id = ancien.lot_magasin_id
            obj.statut = ancien.statut
            obj.utilisateur_id = ancien.utilisateur_id
            obj.date_virement = ancien.date_virement

            super().save_model(request, obj, form, change)

            synchroniser_stock_depot(lot_depot.produit)
            synchroniser_stock(lot_magasin.produit)

        messages.success(
            request,
            "Virement modifié. Les stocks ont été synchronisés."
        )

    # --------------------------------------------------
    # ACTION : ANNULER LES VIREMENTS SELECTIONNES
    # --------------------------------------------------

    @admin.action(
        description="Annuler les virements sélectionnés et restaurer le stock"
    )
    def annuler_virements(self, request, queryset):

        try:
            with transaction.atomic():

                virements = list(
                    Virement.objects.select_for_update().filter(
                        pk__in=queryset.values("pk")
                    ).order_by("pk")
                )

                if not virements:
                    self.message_user(
                        request,
                        "Aucun virement sélectionné.",
                        level=messages.WARNING
                    )
                    return

                # Verrouiller les lots du dépôt.
                ids_depot = {
                    v.lot_depot_id for v in virements
                }

                lots_depot = {
                    lot.pk: lot
                    for lot in LotDepot.objects.select_for_update().filter(
                        pk__in=ids_depot
                    ).order_by("pk")
                }

                # Verrouiller les lots du magasin.
                ids_magasin = {
                    v.lot_magasin_id
                    for v in virements
                    if v.lot_magasin_id
                }

                lots_magasin = {
                    lot.pk: lot
                    for lot in Lot.objects.select_for_update().filter(
                        pk__in=ids_magasin
                    ).order_by("pk")
                }

                # Première étape : TOUT vérifier avant de modifier.
                for virement in virements:

                    if virement.statut != "valide":
                        raise ValidationError(
                            f"Le virement n°{virement.pk} est déjà annulé."
                        )

                    lot_depot = lots_depot.get(
                        virement.lot_depot_id
                    )

                    lot_magasin = lots_magasin.get(
                        virement.lot_magasin_id
                    )

                    if not lot_depot or not lot_magasin:
                        raise ValidationError(
                            f"Virement n°{virement.pk} refusé : "
                            "un des lots a été supprimé."
                        )

                    if lot_magasin.origine != "virement":
                        raise ValidationError(
                            f"Virement n°{virement.pk} : "
                            "le lot magasin n'est pas un lot de virement."
                        )

                    if (
                        lot_magasin.produit_id
                        != lot_depot.produit.produit_id
                    ):
                        raise ValidationError(
                            f"Virement n°{virement.pk} : "
                            "les produits des lots ne correspondent pas."
                        )

                    if lot_magasin.quantite != virement.quantite:
                        raise ValidationError(
                            f"Annulation refusée pour le virement "
                            f"n°{virement.pk} : le lot magasin a été "
                            "consommé ou sa quantité a changé."
                        )

                # Deuxième étape : restaurer les quantités au dépôt.
                quantites_a_restaurer = {}

                for virement in virements:
                    quantites_a_restaurer[virement.lot_depot_id] = (
                        quantites_a_restaurer.get(
                            virement.lot_depot_id, 0
                        ) + virement.quantite
                    )

                for lot_id, quantite in quantites_a_restaurer.items():

                    lot = lots_depot[lot_id]
                    lot.quantite += quantite
                    lot.save(update_fields=["quantite"])

                # Troisième étape : neutraliser les lots magasin.
                produits_magasin = {}
                produits_depot = {}

                for virement in virements:

                    lot_magasin = lots_magasin[
                        virement.lot_magasin_id
                    ]

                    lot_magasin.quantite = 0
                    lot_magasin.save(
                        update_fields=["quantite"]
                    )

                    virement.statut = "annule"
                    virement.save(update_fields=["statut"])

                    produits_magasin[
                        lot_magasin.produit_id
                    ] = lot_magasin.produit

                    lot_depot = lots_depot[
                        virement.lot_depot_id
                    ]

                    produits_depot[
                        lot_depot.produit_id
                    ] = lot_depot.produit

                # Synchroniser les stocks.
                for produit in produits_magasin.values():
                    synchroniser_stock(produit)

                for produit_depot in produits_depot.values():
                    synchroniser_stock_depot(produit_depot)

            self.message_user(
                request,
                f"{len(virements)} virement(s) annulé(s). "
                "Les stocks ont été restaurés.",
                level=messages.SUCCESS
            )

        except ValidationError as exc:
            self.message_user(
                request,
                exc.messages[0],
                level=messages.ERROR
            )

    # --------------------------------------------------
    # ACTION : SUPPRIMER LES LIGNES SELECTIONNEES
    # --------------------------------------------------

    @admin.action(
        description="Supprimer les virements sélectionnés"
    )
    def supprimer_virements(self, request, queryset):

        if not self.has_delete_permission(request):
            self.message_user(
                request,
                "Vous n'avez pas la permission de supprimer.",
                level=messages.ERROR
            )
            return

        with transaction.atomic():

            nombre = queryset.count()

            # Supprime uniquement les lignes Virement.
            # Aucun lot ni stock n'est modifié.
            queryset.delete()

        self.message_user(
            request,
            f"{nombre} ligne(s) de virement supprimée(s). "
            "Les stocks et les lots n'ont pas été modifiés.",
            level=messages.SUCCESS
        )

    # --------------------------------------------------
    # REDIRECTION DU BOUTON AJOUTER
    # --------------------------------------------------

    def add_view(self, request, form_url="", extra_context=None):
        return redirect(
            "admin:depot_expeditionvirement_add"
        )


