
from decimal import Decimal

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from produits.models import Produit, Lot, synchroniser_stock
from ventes.models import LigneVente


@transaction.atomic
def vendre_fefo(vente, produit, quantite_demandee, lot_selectionne=None):
    """
    Vente avec gestion mixte FEFO/FIFO et choix manuel du lot.

    - Aucun lot choisi : prélèvement automatique FEFO/FIFO.
    - Lot choisi : prélèvement exclusivement dans ce lot.
    - Lot insuffisant : refus de la vente.
    - Lots expirés : interdits.
    - Stock général : synchronisé après la vente.
    - Verrouillage : protection contre les ventes simultanées.
    """

    quantite_demandee = Decimal(str(quantite_demandee))

    if quantite_demandee <= 0:
        raise ValueError("La quantité demandée doit être positive.")

    # Verrouiller le produit
    produit = Produit.objects.select_for_update().get(pk=produit.pk)

    aujourd_hui = timezone.localdate()

    # Déterminer le prix de vente
    prix = (
        produit.prix_gros
        if vente.mode_prix == "gros" and produit.prix_gros
        else produit.prix_detail
    )

    if prix is None:
        raise ValueError(f"Aucun prix défini pour {produit.nom}.")

    lignes_creees = []

    # CAS 1 : choix manuel du lot
    if lot_selectionne:

        lot = Lot.objects.select_for_update().filter(
            pk=lot_selectionne.pk,
            produit=produit
        ).first()

        if not lot:
            raise ValueError(
                "Le lot sélectionné ne correspond pas au produit."
            )

        if lot.date_expiration and lot.date_expiration < aujourd_hui:
            raise ValueError("Ce lot est expiré et ne peut pas être vendu.")

        if lot.quantite <= 0:
            raise ValueError("Ce lot ne possède plus de stock disponible.")

        if lot.quantite < quantite_demandee:
            raise ValueError(
                f"Stock insuffisant dans le lot sélectionné. "
                f"Disponible : {lot.quantite}, "
                f"demandé : {quantite_demandee}."
            )

        lots = [lot]

    # CAS 2 : sélection automatique FEFO/FIFO
    else:

        lots = list(
            Lot.objects.select_for_update()
            .filter(
                produit=produit,
                quantite__gt=0
            )
            .filter(
                Q(date_expiration__isnull=True)
                | Q(date_expiration__gte=aujourd_hui)
            )
            .order_by(
                F("date_expiration").asc(nulls_last=True),
                "date_arrivage",
                "horodateur"
            )
        )

        quantite_disponible = sum(
            (lot.quantite for lot in lots),
            Decimal("0.00")
        )

        if quantite_disponible < quantite_demandee:
            raise ValueError(
                f"Stock insuffisant pour {produit.nom}. "
                f"Disponible : {quantite_disponible}, "
                f"demandé : {quantite_demandee}."
            )

    # Créer les lignes et diminuer les lots
    reste = quantite_demandee

    for lot in lots:

        if reste <= 0:
            break

        prendre = min(lot.quantite, reste)

        ligne = LigneVente.objects.create(
            vente=vente,
            produit=produit,
            lot=lot,
            quantite=prendre,
            prix_unitaire=prix,
            montant=prendre * prix,

            # Sauvegarde historique du lot
            numero_lot_snapshot=lot.numero_lot,
            date_arrivage_snapshot=lot.date_arrivage,
            date_expiration_snapshot=lot.date_expiration,
            fournisseur_snapshot=lot.fournisseur,
            prix_achat_unitaire_snapshot=lot.prix_achat_unitaire,
        )

        lignes_creees.append(ligne)

        lot.quantite -= prendre
        lot.save(update_fields=["quantite"])

        reste -= prendre

    # Synchroniser le stock général
    synchroniser_stock(produit)

    return lignes_creees
