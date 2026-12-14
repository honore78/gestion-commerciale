from django.db import models
from django.conf import settings
from django.db.models import Sum
from decimal import Decimal
from decimal import Decimal
from django.db.models import Sum
from django.db.models import Sum
from decimal import Decimal
from decimal import Decimal
from django.db.models import Sum, Q
from django.utils import timezone
# =============================
# PRODUIT (avec Unité)
# =============================

UNIT_CHOICES = [
    ('pcs', 'Pièce'),
    ('box', 'Boîte'),
    ('kg',  'Kilogramme'),
    ('g',   'Gramme'),
    ('l',   'Litre'),
    ('m',   'Mètre'),
    ('pack','Pack'),
    ('other','Autre'),
]

class Produit(models.Model):
    code_produit = models.CharField("Code produit (SKU)", max_length=100, unique=True, blank=True, null=True)
    nom = models.CharField("Nom du produit", max_length=200)
    description = models.TextField("Description", blank=True, null=True)
    prix_detail = models.DecimalField("Prix de détail", max_digits=10, decimal_places=2)
    prix_gros = models.DecimalField("Prix de gros", max_digits=10, decimal_places=2, blank=True, null=True)
    seuil_critique = models.PositiveIntegerField("Seuil critique", default=0)
    code_barres = models.CharField(
        "Code-barres",
        max_length=100,
        unique=True,
        blank=True,
        null=True
    )

    # --- Champ Unité ---
    """unite = models.CharField(
        "Unité",
        max_length=20,
        choices=UNIT_CHOICES,
        default='pcs',
        help_text="Unité de mesure par défaut (pièce, kg, litre, ...)."
    )"""

    # --- Champ Unité ---
    unite = models.CharField(
        "Unité",
        max_length=50,
        default='',
        help_text="Saisir librement l'unité de mesure (pièce, boîte, kg, litre, carton, etc.)."
    )

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"

    def __str__(self):
        return f"{self.nom} ({self.code_produit or 'sans code'})"


    def save(self, *args, **kwargs):
        # Conserver le code existant s'il est déjà renseigné
        if self.code_produit:
            return super().save(*args, **kwargs)

        # Enregistrer d'abord le produit pour obtenir son identifiant
        super().save(*args, **kwargs)

        # Générer un code unique au format PRD001
        numero = self.pk

        while Produit.objects.filter(
            code_produit=f"PRD{numero:03d}"
        ).exclude(pk=self.pk).exists():
            numero += 1

        self.code_produit = f"PRD{numero:03d}"

        # Enregistrer le code généré
        super().save(update_fields=["code_produit"])


    def stock_actuel(self):
        aujourd_hui = timezone.localdate()

        total = self.lots.filter(
            quantite__gt=0
        ).filter(
            Q(date_expiration__isnull=True) |
            Q(date_expiration__gt=aujourd_hui)
        ).aggregate(
            total=Sum("quantite")
        )["total"]

        return total if total is not None else Decimal("0.00")

    stock_actuel.short_description = "Stock actuel"


# =============================
# LOT (approvisionnement)
# =============================

class Lot(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="lots", verbose_name="Produit")
    numero_lot = models.CharField("Numéro de lot", max_length=100, blank=True, null=True)
    ORIGINE_CHOICES = [
        ("approv", "approv"),
        ("virement", "VirementDépôt"),
    ]

    origine = models.CharField(
        "Origine du lot",
        max_length=30,
        choices=ORIGINE_CHOICES,
        default="approv"
    )
    quantite_entree = models.DecimalField("Quantité entrée",max_digits=10,decimal_places=2,default=0)
    quantite = models.DecimalField("Quantité", max_digits=10, decimal_places=2)
    date_arrivage = models.DateField("Date d’arrivage", blank=True, null=True)
    date_expiration = models.DateField("Date d’expiration", blank=True, null=True)
    fournisseur = models.CharField("Fournisseur", max_length=200, blank=True, null=True)

    # --- Prix d’achat unitaire (P.A.U) ---
    prix_achat_unitaire = models.DecimalField("P.A.U", max_digits=12, decimal_places=2, null=True, blank=True)

    horodateur = models.DateTimeField("Date d’enregistrement", auto_now_add=True)

    class Meta:
        verbose_name = "Lot"
        verbose_name_plural = "Lots"
        """unique_together = (('produit', 'numero_lot'),)"""

    def save(self, *args, **kwargs):
        if self.pk is None:
            # Date d'arrivage automatique si elle n'est pas renseignée
            if self.date_arrivage is None:
                self.date_arrivage = timezone.localdate()
            # Quantité initialement entrée
            if self.quantite_entree == 0:
                self.quantite_entree = self.quantite

            # Récupérer le P.A.U du lot le plus récent du même produit
            if self.prix_achat_unitaire is None:
                dernier_lot = Lot.objects.filter(
                    produit=self.produit,
                    prix_achat_unitaire__isnull=False
                ).exclude(
                    pk=self.pk
                ).order_by("-horodateur", "-pk").first()

                if dernier_lot:
                    self.prix_achat_unitaire = dernier_lot.prix_achat_unitaire

        super().save(*args, **kwargs)
    def __str__(self):
        return f"{self.produit.nom} - Lot {self.numero_lot or self.id}"


# =============================
# STOCK
# =============================

class Stock(models.Model):
    produit = models.OneToOneField(Produit, on_delete=models.CASCADE, related_name="stock_relation", verbose_name="Produit")
    quantite = models.DecimalField(
        "Quantité en stock",
        max_digits=12,
        decimal_places=2,
        default=0
    )
    updated_at = models.DateTimeField("Dernière mise à jour", auto_now=True)

    class Meta:
        verbose_name = "Stock"
        verbose_name_plural = "Stocks"

    def __str__(self):
        return f"{self.produit.nom} — {self.quantite} unités"



def synchroniser_stock(produit):
    aujourd_hui = timezone.localdate()

    # Calculer uniquement les quantités des lots non expirés
    quantite_totale = Lot.objects.filter(
        produit=produit,
        quantite__gt=0
    ).filter(
        Q(date_expiration__isnull=True) |
        Q(date_expiration__gt=aujourd_hui)
    ).aggregate(
        total=Sum("quantite")
    )["total"] or Decimal("0.00")

    # Créer ou mettre à jour le stock
    stock, created = Stock.objects.get_or_create(
        produit=produit,
        defaults={"quantite": quantite_totale}
    )

    if not created:
        stock.quantite = quantite_totale
        stock.save(update_fields=["quantite"])

    return stock


# =============================
# HISTORIQUE (mouvements)
# =============================

class StockEntry(models.Model):
    horodateur = models.DateTimeField("Date de l’opération", auto_now_add=True)
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, related_name="entries", verbose_name="Produit")
    lot = models.ForeignKey(Lot, on_delete=models.SET_NULL, blank=True, null=True, related_name="entries", verbose_name="Lot")
    quantite_entree = models.DecimalField(
        "Quantité entrée",
        max_digits=12,
        decimal_places=2
    )

    stock_apres = models.DecimalField(
        "Stock après opération",
        max_digits=12,
        decimal_places=2
    )
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, verbose_name="Utilisateur")
    commentaire = models.CharField("Commentaire", max_length=255, blank=True, null=True)

    # --- Prix d’achat et Valeur totale ---
    prix_achat_unitaire = models.DecimalField("P.A.U", max_digits=12, decimal_places=2, null=True, blank=True)
    valeur_entree = models.DecimalField("Valeur (P.A.U × Qté)", max_digits=14, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['-horodateur']
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"

    def __str__(self):
        return f"{self.horodateur} - {self.produit.nom} +{self.quantite_entree} => {self.stock_apres}"


# =============================
# SIGNAlS
# =============================
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=Lot)
def on_lot_created_update_stock(sender, instance, created, raw=False, **kwargs):
    """
    Lorsqu’un Lot est créé :
    - mise à jour ou création du Stock pour le produit
    - ajout d’une ligne d’historique (Mouvement de stock).
    """
    if raw or not created:
        return

    produit = instance.produit
    stock_obj, _ = Stock.objects.get_or_create(produit=produit)
    stock_obj.quantite = stock_obj.quantite + instance.quantite
    stock_obj.save()

    utilisateur = getattr(instance, '_enregistre_par', None)

    # Calcul de la valeur totale (P.A.U × quantité)
    valeur = None
    if instance.prix_achat_unitaire:
        valeur = instance.prix_achat_unitaire * instance.quantite

    StockEntry.objects.create(
        produit=produit,
        lot=instance,
        quantite_entree=instance.quantite,
        stock_apres=stock_obj.quantite,
        utilisateur=utilisateur,
        prix_achat_unitaire=instance.prix_achat_unitaire,
        valeur_entree=valeur,
        commentaire="Approvisionnement"
    )
