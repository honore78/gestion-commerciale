# ventes/views.py
from dal import autocomplete
from produits.models import Produit, Lot
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from django.db.models import Q
from django.utils import timezone
from django.db.models import Q
# 🔹 DAL Autocomplete pour Produit
class ProduitAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Produit.objects.all()

        if self.q:
            qs = qs.filter(
                Q(nom__icontains=self.q) |
                Q(code_produit__icontains=self.q) |
                Q(code_barres__icontains=self.q)
            )

        return qs

# 🔹 DAL Autocomplete pour Lot (filtré par produit)

from django.utils import timezone

class LotAutocomplete(autocomplete.Select2QuerySetView):

    def get_queryset(self):
        aujourd_hui = timezone.localdate()

        qs = Lot.objects.filter(
            quantite__gt=0
        ).filter(
            Q(date_expiration__isnull=True) |
            Q(date_expiration__gte=aujourd_hui)
        )

        produit_id = self.forwarded.get("produit")

        if produit_id:
            qs = qs.filter(produit_id=produit_id)

        if self.q:
            qs = qs.filter(numero_lot__icontains=self.q)

        return qs.order_by(
            "date_expiration",
            "date_arrivage",
            "horodateur"
        )


# 🔹 Test API simple
def api_test(request):
    return JsonResponse({"message": "API OK"})

# 🔹 Infos d’un produit
def get_produit_infos(request, produit_id):
    try:
        produit = Produit.objects.get(id=produit_id)
        data = {
            "prix_detail": float(produit.prix_detail) if produit.prix_detail else None,
            "prix_gros": float(produit.prix_gros) if getattr(produit, "prix_gros", None) else None,
        }
    except Produit.DoesNotExist:
        data = {"error": "Produit introuvable"}
    return JsonResponse(data)

# 🔹 Lots disponibles pour un produit (pour fill_lot_by_product.js)
def get_lots(request, produit_id):
    aujourd_hui = timezone.localdate()

    lots = Lot.objects.filter(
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

    data = []
    for lot in lots:
        produit = lot.produit
        unite = getattr(produit, "unite", "pcs")
        if hasattr(produit, "get_unite_display"):
            unite = produit.get_unite_display()

        expiration = lot.date_expiration.strftime("%d/%m/%Y") if lot.date_expiration else "—"

        lot_data = {
            "id": lot.id,
            "numero_lot": lot.numero_lot or f"Lot {lot.id}",
            "date_expiration": expiration,
            "quantite": lot.quantite,
            "unite": unite,
        }

        # Ajouter les prix si disponibles
        if getattr(lot, "prix_achat_unitaire", None):
            lot_data["prix_achat"] = float(lot.prix_achat_unitaire)

        if getattr(produit, "prix_detail", None):
            lot_data["prix_detail"] = float(produit.prix_detail)

        if getattr(produit, "prix_gros", None):
            lot_data["prix_gros"] = float(produit.prix_gros)

        data.append(lot_data)

    return JsonResponse(data, safe=False)

def credit_total(request, client_name):
    credits = Credit.objects.filter(
        nom_client=client_name,
        montant_a_payer__gt=0
    )
    total = sum(c.montant_a_payer for c in credits)
    return JsonResponse({"total": float(total)})


# ventes/views.py
from django.http import JsonResponse

def credit_total_client(request):
    client_name = request.GET.get('client', '').strip()

    if not client_name:
        return JsonResponse({"total_du": 0})

    total = Credit.objects.filter(
        nom_client__iexact=client_name,
        vente__statut__iexact="valide"   # ✅ EXCLUT les ventes annulées
    ).exclude(
        statut__iexact='payé'
    ).aggregate(
        total=Sum('montant_a_payer')
    )['total'] or 0

    return JsonResponse({"total_du": float(total)})

@login_required
def ticket_paiement(request, paiement_id):
    paiement = get_object_or_404(Paiement, pk=paiement_id)

    # Autorisation de consulter tous les paiements
    peut_consulter = request.user.has_perm("ventes.view_paiement")

    # Autorisation de consulter uniquement son propre paiement
    peut_consulter_son_paiement = (
        request.user.has_perm("ventes.add_paiement")
        and paiement.utilisateur_id == request.user.id
    )

    if not (peut_consulter or peut_consulter_son_paiement):
        raise PermissionDenied

    return render(request, "ventes/ticket_paiement.html", {
        "paiement": paiement
    })

@login_required
def ticket_vente(request, vente_id):
    vente = get_object_or_404(Vente, pk=vente_id)

    # Autorisation de consulter toutes les ventes
    peut_consulter = request.user.has_perm("ventes.view_vente")

    # Autorisation de consulter uniquement sa propre vente
    peut_consulter_sa_vente = (
        request.user.has_perm("ventes.add_vente")
        and vente.utilisateur_id == request.user.id
    )

    if not (peut_consulter or peut_consulter_sa_vente):
        raise PermissionDenied

    lignes = vente.lignes.all()

    context = {
        "vente": vente,
        "lignes": lignes,
        "date_impression": timezone.now(),
    }

    return render(request, "ventes/ticket_vente.html", context)


@login_required
def facture_vente(request, vente_id):
    vente = get_object_or_404(Vente, pk=vente_id)

    est_admin = (
            request.user.is_superuser
            or request.user.groups.filter(name="Administrateur").exists()
    )

    est_vendeur = request.user.groups.filter(name="Vendeur").exists()

    if not (
            est_admin
            or (est_vendeur and vente.utilisateur_id == request.user.id)
    ):
        raise PermissionDenied

    lignes = vente.lignes.select_related("produit")

    total = sum(l.total for l in lignes)

    statut_paiement = (
        "Payé" if vente.mode_paiement == "cash"
        else "Crédit"
    )

    context = {
        "vente": vente,
        "lignes": lignes,
        "total": total,
        "statut_paiement": statut_paiement,
    }

    return render(request, "ventes/facture_vente.html", context)


from django.db.models import Sum
from datetime import datetime
from django.shortcuts import render
from ventes.models import Vente, Depense, Credit, Paiement

# ventes/views.py
from django.shortcuts import render
from django.db.models import Sum, Q
from .models import Vente, Paiement, Depense, Credit




from django.shortcuts import render
from django.db.models import Sum
from datetime import datetime, time
from .models import Vente, Paiement, Credit, Depense, LigneVente
#from django.http import HttpResponse
#from django.template.loader import get_template
#from xhtml2pdf import pisa

def rapport_ventes(request):
    ventes = Vente.objects.all()
    q = request.GET.get('q', '').strip()
    total_ca = total_cash = total_paiements = total_credits = total_depenses = 0
    total_entrees = 0
    total_entrees = total_interets = 0

    date_debut = request.GET.get('date_debut')
    date_fin = request.GET.get('date_fin')
    statut = request.GET.get('statut', '').strip().lower()

    # ⛔ Ne rien afficher tant que les dates ne sont pas choisies
    if not date_debut or not date_fin:
        ventes = Vente.objects.none()

    # Filtrage des ventes
    if date_debut and date_fin:
        date_debut_dt = datetime.strptime(date_debut, "%Y-%m-%d")
        date_fin_dt = datetime.combine(
            datetime.strptime(date_fin, "%Y-%m-%d"),
            time.max
        )
        ventes = ventes.filter(date_vente__range=[date_debut_dt, date_fin_dt])
        # Filtrage par statut
        statut = request.GET.get('statut', '').strip().lower()
    if statut in ['valide', 'annulee']:
        ventes = ventes.filter(statut=statut)

        # 🔹 Filtre de recherche texte sur client ou produit
    # Commence avec un Q vide
    filters = Q()

    if q:
        filters = Q(client__icontains=q)  # client partiel
        if q.isdigit():
            filters |= Q(id=int(q))  # recherche par ID

        # Filtrage par produit dans les lignes
        ventes = ventes.filter(
            filters | Q(lignes__produit__nom__icontains=q)
        ).distinct()
         # distinct pour éviter les doublons si plusieurs lignes correspondent
    # Exclure ventes annulées pour CA et Cash
    ventes_valides = ventes.exclude(statut='annulee')

    # Calcul CA (exclure ventes annulées)
    total_ca = ventes.exclude(statut='annulee').aggregate(
        total=Sum('total')
    )['total'] or 0

    # Total Cash (exclure ventes annulées)
    # Total Cash = CA - Crédits
    #total_cash = total_ca - total_credits

    # Paiements reçus (annule=False) + filtrage date
    paiements = Paiement.objects.filter(annule=False)
    if date_debut and date_fin:
        paiements = paiements.filter(date_paiement__range=[date_debut_dt, date_fin_dt])
    total_paiements = paiements.aggregate(total=Sum('montant'))['total'] or 0

    # Crédits (exclure ventes annulées) + filtrage date
    credits = Credit.objects.exclude(vente__statut='annulee')
    if date_debut and date_fin:
        credits = credits.filter(date_creation__range=[date_debut_dt, date_fin_dt])
    total_credits = credits.aggregate(total=Sum('montant_a_payer'))['total'] or 0

    total_cash = total_ca - total_credits
    # Dépenses + filtrage date
    depenses = Depense.objects.all()
    if date_debut and date_fin:
        depenses = depenses.filter(date__range=[date_debut_dt, date_fin_dt])
    total_depenses = depenses.aggregate(total=Sum('montant'))['total'] or 0

    # Calcul intérêts par ligne

    # 🔴 Initialiser l'intérêt pour TOUTES les lignes affichées


    total_interets = 0

    for vente in ventes_valides:
        for ligne in vente.lignes.all():

            prix_achat = 0
            if ligne.lot and ligne.lot.prix_achat_unitaire:
                prix_achat = ligne.lot.prix_achat_unitaire

            interet_ligne = ligne.montant - (prix_achat * ligne.quantite)

            total_interets += interet_ligne

    total_entrees = (total_ca + total_paiements) - (total_credits + total_depenses)


    context = {
        'ventes': ventes,

        'total_ca': total_ca,
        'total_cash': total_cash,
        'total_paiements': total_paiements,
        'total_credits': total_credits,
        'total_depenses': total_depenses,
        'total_entrees': total_entrees,
        'total_interets': total_interets,
        'date_debut': date_debut,
        'date_fin': date_fin,
        'statut': statut,
    }
    return render(request, 'ventes/rapport_ventes.html', context)



from django.http import JsonResponse
from produits.models import Produit

"""def produit_par_code_barres(request):
    code = request.GET.get("code_barres", "").strip()

    produit = Produit.objects.filter(code_barres=code).first()

    if not produit:
        return JsonResponse({
            "success": False,
            "message": "Produit introuvable."
        })

    return JsonResponse({
        "success": True,
        "id": produit.id,
        "nom": produit.nom,
    })"""
def produit_par_code_barres(request):
    valeur = request.GET.get("code_barres", "").strip()

    produit = Produit.objects.filter(
        code_barres=valeur
    ).first()

    # Si aucun code-barres ne correspond, rechercher par nom
    if not produit:
        produit = Produit.objects.filter(
            nom__iexact=valeur
        ).first()

    if not produit:
        return JsonResponse({
            "success": False,
            "message": "Aucun produit ne correspond à cette recherche."
        })

    """return JsonResponse({
        "success": True,
        "id": produit.id,
        "nom": produit.nom,
    })"""
    return JsonResponse({
        "success": True,
        "id": produit.id,
        "nom": produit.nom,
        "prix_detail": str(produit.prix_detail or 0),
        "prix_gros": str(produit.prix_gros or 0),
        "unite": produit.unite,
    })