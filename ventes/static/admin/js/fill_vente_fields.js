document.addEventListener("DOMContentLoaded", function () {
    // Pour chaque ligne de vente dans l'admin
    document.querySelectorAll("select[name$='-produit']").forEach(function (select) {
        select.addEventListener("change", function () {
            const produitId = this.value;
            if (!produitId) return;

            const row = this.closest("tr");
            const lotField = row.querySelector("select[name$='-lot']");
            const prixField = row.querySelector("input[name$='-prix_unitaire']");
            const montantField = row.querySelector("input[name$='-montant']");
            const quantiteField = row.querySelector("input[name$='-quantite']");

            // Appel API Django
            fetch(`/ventes/api/get_produit_infos/${produitId}/`)
                .then(response => response.json())
                .then(data => {
                    // Prix par défaut = prix détail
                    if (prixField) {
                        prixField.value = data.prix_detail;
                    }

                    // Lot par défaut (si dispo)
                    if (lotField && data.lot_id) {
                        lotField.value = data.lot_id;
                    }

                    // Quand on saisit la quantité → recalcul du montant
                    if (quantiteField) {
                        quantiteField.addEventListener("input", function () {
                            if (montantField && prixField) {
                                const qte = parseFloat(this.value || 0);
                                let prix = parseFloat(prixField.value || 0);

                                // Si qte >= 10 → appliquer prix_gros
                                if (qte >= 10 && data.prix_gros) {
                                    prix = data.prix_gros;
                                    prixField.value = prix;
                                } else {
                                    prix = data.prix_detail;
                                    prixField.value = prix;
                                }

                                montantField.value = (qte * prix).toFixed(2);
                            }
                        });
                    }
                });
        });
    });
});
