from .models import Lot, LigneVente
from django.core.exceptions import ValidationError


def vendre_fefo(vente, produit, quantite):
    """
    Vendre un produit en respectant FEFO
    """
    lots = Lot.objects.filter(
        produit=produit,
        quantite__gt=0
    ).order_by("date_expiration")

    reste = quantite

    for lot in lots:
        if reste <= 0:
            break

        qte_prenable = min(lot.quantite, reste)

        LigneVente.objects.create(
            vente=vente,
            produit=produit,
            lot=lot,
            quantite=qte_prenable,
            prix_unitaire=(
                produit.prix_gros if vente.mode_prix == "gros"
                else produit.prix_detail
            ),
            montant=qte_prenable * (
                produit.prix_gros if vente.mode_prix == "gros"
                else produit.prix_detail
            ),
        )

        lot.quantite -= qte_prenable
        lot.save()

        lot.produit.stock_relation.quantite -= qte_prenable
        lot.produit.stock_relation.save()

        reste -= qte_prenable

    if reste > 0:
        raise ValidationError(
            f"Stock insuffisant pour {produit}"
        )
