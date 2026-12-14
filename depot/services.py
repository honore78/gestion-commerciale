from django.utils import timezone
from django.core.exceptions import ValidationError


def repartir_quantite_lots(produit_depot, quantite_demandee,
                            lots_disponibles, quantites_reservees=None):

    quantites_reservees = quantites_reservees or {}

    aujourd_hui = timezone.localdate()

    lots = [
        lot for lot in lots_disponibles
        if lot.produit_id == produit_depot.pk
        and lot.quantite > 0
        and (
            not lot.date_expiration
            or lot.date_expiration > aujourd_hui
        )
    ]

    # Vérifier si au moins un lot possède une date d'expiration.
    possede_dates = any(
        lot.date_expiration is not None
        for lot in lots
    )

    if possede_dates:
        # FEFO : les dates les plus proches en premier.
        # Les lots sans date d'expiration passent après.
        lots.sort(key=lambda lot: (
            lot.date_expiration is None,
            lot.date_expiration or aujourd_hui,
            lot.date_arrivage or aujourd_hui,
            lot.pk
        ))
    else:
        # FIFO : les lots les plus anciens en premier.
        lots.sort(key=lambda lot: (
            lot.date_arrivage or aujourd_hui,
            lot.pk
        ))

    reste = quantite_demandee
    repartition = []

    for lot in lots:

        deja_reserve = quantites_reservees.get(lot.pk, 0)

        disponible = lot.quantite - deja_reserve

        if disponible <= 0:
            continue

        quantite = min(reste, disponible)

        if quantite > 0:
            repartition.append((lot, quantite))
            reste -= quantite

        if reste <= 0:
            break

    if reste > 0:
        disponible_total = sum(
            max(lot.quantite - quantites_reservees.get(lot.pk, 0), 0)
            for lot in lots
        )

        raise ValidationError(
            f"Stock insuffisant pour "
            f"{produit_depot.produit.nom}. "
            f"Disponible : {disponible_total}, "
            f"demandé : {quantite_demandee}."
        )

    return repartition