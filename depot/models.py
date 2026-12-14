
from django.db import models
from django.conf import settings
from django.db.models import Sum, Q
from django.utils import timezone
from decimal import Decimal

from produits.models import Produit, Lot


class ProduitDepot(models.Model):
    produit = models.OneToOneField(
        Produit,
        on_delete=models.PROTECT,
        related_name="depot",
        verbose_name="Produit"
    )

    date_ajout = models.DateTimeField(
        "Date d'ajout au dépôt",
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Produit du dépôt"
        verbose_name_plural = "Produits du dépôt"

    def __str__(self):
        return str(self.produit)


class LotDepot(models.Model):
    produit = models.ForeignKey(
        ProduitDepot,
        on_delete=models.PROTECT,
        related_name="lots",
        verbose_name="Produit"
    )

    numero_lot = models.CharField(
        "Numéro de lot",
        max_length=100,
        blank=True,
        null=True
    )

    quantite_entree = models.DecimalField(
        "Quantité entrée",
        max_digits=10,
        decimal_places=2,
        default=0
    )

    quantite = models.DecimalField(
        "Quantité disponible",
        max_digits=10,
        decimal_places=2
    )

    date_arrivage = models.DateField(
        "Date d'arrivage",
        blank=True,
        null=True
    )

    date_expiration = models.DateField(
        "Date d'expiration",
        blank=True,
        null=True
    )

    fournisseur = models.CharField(
        "Fournisseur",
        max_length=200,
        blank=True,
        null=True
    )

    prix_achat_unitaire = models.DecimalField(
        "P.A.U",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    horodateur = models.DateTimeField(
        "Date d'enregistrement",
        auto_now_add=True
    )

    class Meta:
        verbose_name = "Lot du dépôt"
        verbose_name_plural = "Lots du dépôt"
        ordering = [
            "date_expiration",
            "date_arrivage",
            "horodateur"
        ]

    def save(self, *args, **kwargs):
        nouveau_lot = self.pk is None

        if nouveau_lot:
            if self.date_arrivage is None:
                self.date_arrivage = timezone.localdate()

            # Quantité disponible initiale
            self.quantite = self.quantite_entree

            # Reprendre le P.A.U du dernier lot du même produit
            if self.prix_achat_unitaire is None:
                dernier_lot = LotDepot.objects.filter(
                    produit=self.produit,
                    prix_achat_unitaire__isnull=False
                ).exclude(
                    prix_achat_unitaire=0
                ).order_by(
                    "-horodateur", "-pk"
                ).first()

                if dernier_lot:
                    self.prix_achat_unitaire = dernier_lot.prix_achat_unitaire

        super().save(*args, **kwargs)

        # Actualiser automatiquement le stock du dépôt
        synchroniser_stock_depot(self.produit)

    def __str__(self):
        return (
            f"{self.produit.produit.nom} - "
            f"Lot {self.numero_lot or self.pk}"
        )


class StockDepot(models.Model):
    produit = models.OneToOneField(
        ProduitDepot,
        on_delete=models.CASCADE,
        related_name="stock_relation",
        verbose_name="Produit"
    )

    quantite = models.DecimalField(
        "Quantité en stock",
        max_digits=12,
        decimal_places=2,
        default=0
    )

    updated_at = models.DateTimeField(
        "Dernière mise à jour",
        auto_now=True
    )

    class Meta:
        verbose_name = "Stock du dépôt"
        verbose_name_plural = "Stocks du dépôt"

    def __str__(self):
        return (
            f"{self.produit.produit.nom} — "
            f"{self.quantite}"
        )


def synchroniser_stock_depot(produit_depot):
    aujourd_hui = timezone.localdate()

    total = LotDepot.objects.filter(
        produit=produit_depot,
        quantite__gt=0
    ).filter(
        Q(date_expiration__isnull=True) |
        Q(date_expiration__gt=aujourd_hui)
    ).aggregate(
        total=Sum("quantite")
    )["total"] or Decimal("0.00")

    stock, created = StockDepot.objects.get_or_create(
        produit=produit_depot,
        defaults={"quantite": total}
    )

    if not created:
        stock.quantite = total
        stock.save(update_fields=["quantite", "updated_at"])

    return stock


class ExpeditionVirement(models.Model):

    STATUT_CHOICES = [
        ("valide", "Validée"),
        ("annule", "Annulée"),
    ]

    date_creation = models.DateTimeField(
        "Date de l'expédition",
        auto_now_add=True
    )

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name="Utilisateur"
    )

    statut = models.CharField(
        "Statut",
        max_length=20,
        choices=STATUT_CHOICES,
        default="valide"
    )

    commentaire = models.CharField(
        "Commentaire",
        max_length=255,
        blank=True,
        null=True
    )

    class Meta:
        verbose_name = "Expédition vers le magasin"
        verbose_name_plural = "Expéditions vers le magasin"
        ordering = ["-date_creation"]

    def __str__(self):
        return f"Expédition #{self.pk} - {self.get_statut_display()}"



class Virement(models.Model):

    expedition = models.ForeignKey(
        ExpeditionVirement,
        on_delete=models.PROTECT,
        blank=True,
        null=True,
        related_name="lignes",
        verbose_name="Expédition"
    )


    STATUT_CHOICES = [
        ("valide", "Validé"),
        ("annule", "Annulé"),
    ]

    lot_depot = models.ForeignKey(
        LotDepot,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="virements",
        verbose_name="Lot du dépôt"
    )

    quantite = models.DecimalField(
        "Quantité transférée",
        max_digits=10,
        decimal_places=2
    )

    lot_magasin = models.ForeignKey(
        Lot,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="virements_depot",
        verbose_name="Lot créé au magasin"
    )

    date_virement = models.DateTimeField(
        "Date du virement",
        auto_now_add=True
    )

    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name="Utilisateur"
    )

    statut = models.CharField(
        "Statut",
        max_length=20,
        choices=STATUT_CHOICES,
        default="valide"
    )

    commentaire = models.CharField(
        "Commentaire",
        max_length=255,
        blank=True,
        null=True
    )

    class Meta:
        verbose_name = "Virement vers le magasin"
        verbose_name_plural = "Virements vers magasin"
        ordering = ["-date_virement"]

    def __str__(self):
        return (
            f"Virement - "
            f"{self.lot_depot.produit.produit.nom} "
            f"({self.quantite})"
        )
