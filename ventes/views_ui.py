from django.contrib.auth.decorators import login_required

@login_required
def vente_create(request):
    return render(request, "ventes/ui/vente_create.html")


from django.contrib.auth import authenticate, login

def login_view(request):
    context = {}

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            if user.is_staff:
                return redirect("/admin/")
            else:
                return redirect("/ventes/ui/")
        else:
            context["error"] = "Nom d’utilisateur ou mot de passe incorrect"

    return render(request, "ventes/ui/login.html", context)

from dal import autocomplete
from .models import Produit, Lot

class ProduitAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Produit.objects.all().order_by("nom")
        if self.q:
            qs = qs.filter(nom__icontains=self.q)
        return qs

class LotAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Lot.objects.all().order_by("date_expiration", "numero_lot")

        produit_id = self.forwarded.get("produit", None)
        if produit_id:
            qs = qs.filter(produit_id=produit_id)

        if self.q:
            qs = qs.filter(numero_lot__icontains=self.q)

        return qs

from django.contrib.auth import logout
from django.shortcuts import redirect

def logout_view(request):
    logout(request)
    return redirect("/")

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

@login_required
def dashboard(request):
    return render(request, "ventes/ui/dashboard.html")

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.shortcuts import render, redirect

from .forms import VenteForm, LigneVenteFormSet
from .utils import vendre_fefo

@login_required
def nouvelle_vente_ui(request):

    form = VenteForm(request.POST or None)
    formset = LigneVenteFormSet(request.POST or None)

    if request.method == "POST":

        if form.is_valid() and formset.is_valid():

            try:
                with transaction.atomic():

                    # 1. Enregistrer la vente
                    vente = form.save(commit=False)
                    vente.utilisateur = request.user
                    vente.save()

                    # 2. Préparer les lignes
                    formset.instance = vente
                    lignes = formset.save(commit=False)

                    # 3. Enregistrer chaque ligne et gérer le stock
                    for ligne in lignes:

                        produit = ligne.produit
                        quantite = ligne.quantite

                        if not produit or not quantite:
                            continue

                        # Prix selon le mode de vente
                        if vente.mode_prix == "gros" and produit.prix_gros:
                            prix = produit.prix_gros
                        else:
                            prix = produit.prix_detail

                        if ligne.lot:

                            lot = ligne.lot
                            stock = produit.stock_relation

                            if lot.produit_id != produit.id:
                                raise ValidationError(
                                    "Le lot sélectionné ne correspond pas au produit."
                                )

                            if lot.quantite < quantite:
                                raise ValidationError(
                                    f"Stock insuffisant dans le lot {lot}."
                                )

                            if stock.quantite < quantite:
                                raise ValidationError(
                                    f"Stock insuffisant pour {produit}."
                                )

                            ligne.prix_unitaire = prix
                            ligne.montant = quantite * prix
                            ligne.save()

                            # Diminuer le stock général
                            stock.quantite -= quantite
                            stock.save()

                            # Diminuer le stock du lot
                            lot.quantite -= quantite
                            lot.save()

                        else:
                            # Vente sans lot choisi : appliquer FEFO
                            vendre_fefo(
                                vente,
                                produit,
                                quantite
                            )

                    formset.save_m2m()

                    # 4. Calculer le total de la vente
                    total = vente.lignes.aggregate(
                        total=Sum("montant")
                    )["total"] or 0

                    vente.total = total
                    vente.save(update_fields=["total"])

                return redirect(
                    "ventes:ticket_vente",
                    vente.id
                )

            except ValidationError as erreur:
                form.add_error(None, erreur)

    return render(
        request,
        "ventes/ui/nouvelle_vente_ui.html",
        {
            "form": form,
            "formset": formset,
        }
    )