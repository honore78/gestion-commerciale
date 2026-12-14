(function () {

    console.log("VIREMENT : recherche dynamique des lots chargée");

    function initialiserChamp(champProduit) {

        if (champProduit.dataset.initialise === "1") return;

        champProduit.dataset.initialise = "1";

        const ligne = champProduit.closest("tr");
        if (!ligne) return;

        const selectLot = ligne.querySelector(
            'select[name$="-lot_depot"]'
        );

        if (!selectLot) return;

        champProduit.addEventListener("change", function () {

            const nomProduit = champProduit.value.trim();
            const url = champProduit.dataset.lotsUrl;

            selectLot.innerHTML =
                '<option value="">Automatique FEFO/FIFO</option>';

            let info = ligne.querySelector(".informations-lot");

            if (!info) {
                info = document.createElement("div");
                info.className = "informations-lot";
                selectLot.insertAdjacentElement("afterend", info);
            }

            info.textContent = "";

            if (!nomProduit) return;

            selectLot.disabled = true;

            fetch(
                url + "?nom_produit=" +
                encodeURIComponent(nomProduit),
                { credentials: "same-origin" }
            )
            .then(response => {
                if (!response.ok) {
                    throw new Error("Erreur de chargement des lots.");
                }
                return response.json();
            })
            .then(data => {

                if (!data.success) {
                    info.textContent = data.message;
                    return;
                }

                if (data.lots.length === 0) {
                    info.textContent =
                        "Aucun lot disponible non expiré. " +
                        "Le transfert automatique sera impossible.";
                    return;
                }

                data.lots.forEach(lot => {

                    const option = document.createElement("option");

                    option.value = lot.id;
                    option.textContent =
                        lot.numero +
                        " | Expiration : " + lot.expiration +
                        " | Stock : " + lot.quantite;

                    option.dataset.informations = [
                        "Lot : " + lot.numero,
                        "Expiration : " + lot.expiration,
                        "Disponible : " + lot.quantite + " " + lot.unite,
                        "P.A.U : " + lot.prix_achat,
                        "Prix détail : " + lot.prix_detail,
                        "Prix gros : " + lot.prix_gros
                    ].join(" | ");

                    selectLot.appendChild(option);
                });

            })
            .catch(error => {
                console.error(error);
                info.textContent =
                    "Impossible de charger les lots.";
            })
            .finally(() => {
                selectLot.disabled = false;
            });

        });

        selectLot.addEventListener("change", function () {

            const option = selectLot.options[
                selectLot.selectedIndex
            ];

            let info = ligne.querySelector(".informations-lot");

            if (!info) {
                info = document.createElement("div");
                info.className = "informations-lot";
                selectLot.insertAdjacentElement("afterend", info);
            }

            info.textContent =
                option && option.dataset.informations
                    ? option.dataset.informations
                    : "";

        });
    }

    function initialiserTousLesChamps() {

        document.querySelectorAll(
            "input.produit-depot-recherche"
        ).forEach(initialiserChamp);

    }

    document.addEventListener("DOMContentLoaded", function () {

        initialiserTousLesChamps();

        document.addEventListener("formset:added", function () {
            initialiserTousLesChamps();
        });

    });

})();