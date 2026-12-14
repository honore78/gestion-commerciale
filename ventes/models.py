
from django.db import models
from django.conf import settings
from produits.models import Produit, Lot, Stock, StockEntry
from django.contrib.auth import get_user_model
from django.db import models, transaction  # 🔹 transaction ajouté ici

from decimal import Decimal
User = get_user_model()

# ---------------------------------------------------
# 🔹 Modèle principal : Vente
# ---------------------------------------------------
class Vente(models.Model):
    MODE_PRIX_CHOICES = [
        ("detail", "Prix détail"),
        ("gros", "Prix gros"),
    ]

    STATUT_CHOICES = [
        ("valide", "Validée"),
        ("annulee", "Annulée"),
    ]

    MODE_PAIEMENT_CHOICES = [
        ('cash', 'Cash'),
        ('credit', 'Crédit'),
    ]

    client = models.CharField("Client", max_length=200, blank=True, null=True)
    date_vente = models.DateTimeField("Date de vente", auto_now_add=True)
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name="Vendeur"
    )
    total = models.DecimalField("Total", max_digits=12, decimal_places=2, default=0)
    mode_prix = models.CharField(
        "Mode de prix",
        max_length=10,
        choices=MODE_PRIX_CHOICES,
        default="detail"
    )
    statut = models.CharField(
        "Statut",
        max_length=10,
        choices=STATUT_CHOICES,
        default="valide"
    )

    # ✅ Champs paiement
    mode_paiement = models.CharField(
        "Mode de paiement",
        max_length=10,
        choices=MODE_PAIEMENT_CHOICES,
        default='cash'
    )

    # ✅ Champs spécifiques au crédit
    creancier = models.CharField(
        "Nom du créancier",
        max_length=200,
        blank=True,
        null=True
    )

    # ✅ Champs spécifiques au crédit
    numero_tele = models.DecimalField(
        "Numero tele",
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True
    )
    montant_a_payer = models.DecimalField(
        "Montant à payer",
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True
    )

    class Meta:
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"
        ordering = ["-date_vente"]

    def __str__(self):
        return f"Vente {self.id} - {self.date_vente.date()} ({self.total} FC) [{self.get_statut_display()}]"

    # ---------------------------------------------------
    # 🔹 Annulation d'une vente
    # ---------------------------------------------------

    def annuler(self):
        from django.db import transaction
        from produits.models import Lot, synchroniser_stock

        if self.statut == "annulee":
            return

        with transaction.atomic():

            lignes = self.lignes.select_related(
                "produit", "lot"
            ).all()

            for ligne in lignes:

                produit = ligne.produit

                # CAS 1 : Le lot original existe encore
                if ligne.lot_id:
                    lot = Lot.objects.select_for_update().get(
                        pk=ligne.lot_id
                    )

                    lot.quantite += ligne.quantite
                    lot.save(update_fields=["quantite"])

                # CAS 2 : Le lot original a été supprimé
                else:

                    numero = ligne.numero_lot_snapshot

                    # Chercher si ce numéro de lot existe déjà
                    lot = None

                    if numero:
                        lot = Lot.objects.select_for_update().filter(
                            produit=produit,
                            numero_lot=numero
                        ).first()

                    if lot:
                        # Réutiliser le lot correspondant
                        lot.quantite += ligne.quantite
                        lot.save(update_fields=["quantite"])

                    else:
                        # Recréer le lot avec ses anciennes caractéristiques
                        if not numero:
                            numero = f"RETOUR-V{self.pk}-L{ligne.pk}"

                        lot = Lot.objects.create(
                            produit=produit,
                            numero_lot=numero,
                            quantite=ligne.quantite,
                            date_arrivage=ligne.date_arrivage_snapshot,
                            date_expiration=ligne.date_expiration_snapshot,
                            fournisseur=ligne.fournisseur_snapshot,
                            prix_achat_unitaire=ligne.prix_achat_unitaire_snapshot,
                        )

                # Synchroniser le stock depuis les lots
                stock = synchroniser_stock(produit)

                # Enregistrer le mouvement de réintégration
                StockEntry.objects.create(
                    produit=produit,
                    lot=lot,
                    quantite_entree=ligne.quantite,
                    stock_apres=stock.quantite,
                    utilisateur=self.utilisateur,
                    commentaire=f"Annulation de Vente {self.id}"
                )

            self.statut = "annulee"
            self.save(update_fields=["statut"])


# ventes/models.py (en bas du fichier)
# ventes/models.py

class Credit(models.Model):
    vente = models.OneToOneField(
        'Vente',
        on_delete=models.CASCADE,
        related_name='credit',
        verbose_name="Vente associée"
    )
    nom_client = models.CharField("Nom du client", max_length=200, blank=True, null=True)
    nom_vendeur = models.CharField("Nom du vendeur", max_length=200, blank=True, null=True)
    creancier = models.CharField("Nom du créancier", max_length=200)
    numero_tele = models.DecimalField("Numero tele", max_digits=12, decimal_places=0, default=0)
    montant_a_payer = models.DecimalField("Montant à payer", max_digits=12, decimal_places=2, default=0)
    statut = models.CharField("Statut", max_length=20, default='en_cours')
    date_echeance = models.DateTimeField("Date d'échéance", blank=True, null=True)
    date_creation = models.DateTimeField("Date de création", auto_now_add=True)

    class Meta:
        verbose_name = "Crédit"
        verbose_name_plural = "Crédits"

    def __str__(self):
        return f"Crédit Vente {self.vente.id} - {self.montant_a_payer} $ pour {self.nom_client} {self.numero_tele}"



class Paiement(models.Model):
    """credit = models.ForeignKey(
        'Credit', on_delete=models.CASCADE, related_name='paiements',
        verbose_name="Crédit"
    )"""
    credit = models.ForeignKey(
        'Credit',
        on_delete=models.CASCADE,
        related_name='paiements',
        verbose_name="Crédit",
        null=True,  # <-- important !
        blank=True
    )

    nom_client = models.CharField("Nom du client", max_length=200, blank=True, null=True)
    montant = models.DecimalField("Montant payé", max_digits=12, decimal_places=2, default=0)

    montant_avant = models.DecimalField("Montant avant paiement", max_digits=12, decimal_places=2, default=0)
    montant_restant_apres = models.DecimalField("Reste après paiement", max_digits=12, decimal_places=2, default=0)
    factures = models.CharField(
        "Factures concernées",
        max_length=255,
        blank=True
    )
    date_paiement = models.DateTimeField("Date de paiement", auto_now_add=True)
    utilisateur = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    annule = models.BooleanField("Annulé", default=False)  # ⚡ Nouveau champ

    def __str__(self):
        return f"Paiement {self.montant} $ pour {self.nom_client}"



# ---------------------------------------------------
# 🔹 Ligne de vente
# ---------------------------------------------------
class LigneVente(models.Model):
    vente = models.ForeignKey(Vente, on_delete=models.CASCADE, related_name="lignes")
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    lot = models.ForeignKey(Lot, on_delete=models.SET_NULL, blank=True, null=True)
    # Copie historique des informations du lot
    numero_lot_snapshot = models.CharField(
        "Numéro du lot (historique)",
        max_length=100,
        blank=True,
        null=True
    )

    date_arrivage_snapshot = models.DateField(
        "Date d'arrivage (historique)",
        blank=True,
        null=True
    )

    date_expiration_snapshot = models.DateField(
        "Date d'expiration (historique)",
        blank=True,
        null=True
    )

    fournisseur_snapshot = models.CharField(
        "Fournisseur (historique)",
        max_length=200,
        blank=True,
        null=True
    )

    prix_achat_unitaire_snapshot = models.DecimalField(
        "P.A.U (historique)",
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True
    )
    quantite = models.DecimalField("Quantité", max_digits=10, decimal_places=2)
    prix_unitaire = models.DecimalField("Prix unitaire", max_digits=10, decimal_places=2)
    montant = models.DecimalField("Montant", max_digits=12, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Ligne de vente"
        verbose_name_plural = "Lignes de vente"

    def __str__(self):
        return f"{self.produit.nom} x{self.quantite} ({self.montant} FC)"

    @property
    def total(self):
        return self.quantite * self.prix_unitaire

    @property
    def interet(self):
        # ❌ Aucun intérêt si la vente est annulée
        if self.vente.statut == 'annulee':
            return Decimal("0")

        prix_achat = Decimal("0")
        if self.lot and self.lot.prix_achat_unitaire is not None:
            prix_achat = self.lot.prix_achat_unitaire
        elif self.prix_achat_unitaire_snapshot is not None:
            prix_achat = self.prix_achat_unitaire_snapshot

        return self.montant - (prix_achat * self.quantite)
# ---------------------------------------------------
# 🔹 Signal : mise à jour des stocks et totaux après une vente
# ---------------------------------------------------
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=LigneVente)
def update_stock_on_sale(sender, instance, created, raw=False, **kwargs):

    if raw or not created:
        return

    produit = instance.produit

    # Décrémente le stock global
    stock = produit.stock_relation
    stock.quantite -= instance.quantite
    stock.save(update_fields=["quantite"])

    # Calcul du montant si non défini
    if not instance.montant or instance.montant == 0:
        instance.montant = instance.quantite * instance.prix_unitaire
        instance.save(update_fields=["montant"])

    # Met à jour le total de la vente
    vente = instance.vente
    vente.total += instance.montant
    vente.save(update_fields=["total"])

    # Historique (sortie de stock)
    StockEntry.objects.create(
        produit=produit,
        lot=instance.lot,
        quantite_entree=-instance.quantite,  # négatif = sortie
        stock_apres=stock.quantite,
        utilisateur=vente.utilisateur,
        commentaire=f"Vente {vente.id}",
    )


class Depense(models.Model):
    vendeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Vendeur"
    )
    libelle = models.CharField("Libellé", max_length=255)
    montant = models.DecimalField("Montant", max_digits=12, decimal_places=2)
    date = models.DateTimeField("Date", auto_now_add=True)

    class Meta:
        verbose_name = "Dépense"
        verbose_name_plural = "Dépenses"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.libelle} - {self.montant}"
