# ventes/autocomplete.py
from dal import autocomplete
from .models import Credit
from django.db.models import Q

class ClientAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        # On extrait la liste des noms clients distincts dans Credit
        noms = (
            Credit.objects
            .filter(montant_a_payer__gt=0)
            .values_list("nom_client", flat=True)
            .distinct()
        )

        q = self.q or ""
        return [n for n in noms if q.lower() in n.lower()]

class CreditAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Credit.objects.filter(montant_a_payer__gt=0)

        client = self.request.GET.get("client")
        if client:
            qs = qs.filter(nom_client=client)

        if self.q:
            qs = qs.filter(vente__id__icontains=self.q)

        return qs
