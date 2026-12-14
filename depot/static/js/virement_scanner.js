
(function () {

    console.log("SCANNER VIREMENT : chargé");

    // 1. Placer automatiquement le curseur dans le premier produit.
    function focusPremierProduit() {
        const premierProduit = document.querySelector(
            "input.produit-depot-recherche:not([disabled])"
        );

        if (premierProduit) {
            premierProduit.focus();
            premierProduit.select();
        }
    }

    // 2. Ajouter une ligne et placer le curseur dans son champ Produit.

function ajouterLigneEtFocus(champQuantite) {

    const inline = champQuantite.closest(".inline-group");

    if (!inline) return;

    const boutonAjouter = inline.querySelector(
        ".add-row a"
    );

    if (!boutonAjouter) return;

    // Créer la nouvelle ligne.
    boutonAjouter.click();

    // Attendre que Django ajoute la ligne au formulaire.
    setTimeout(function () {

        const lignes = inline.querySelectorAll(
            "tr.form-row:not(.empty-form)"
        );

        const nouvelleLigne = lignes[lignes.length - 1];

        if (!nouvelleLigne) return;

        const champProduit = nouvelleLigne.querySelector(
            "input.produit-depot-recherche"
        );

        if (champProduit) {
            champProduit.focus();
            champProduit.select();
        }

    }, 300);
}


    document.addEventListener("DOMContentLoaded", function () {

        setTimeout(focusPremierProduit, 200);

    });

    document.addEventListener("keydown", function (event) {

        const champ = event.target;

        // 3. Dans Quantité : Entrée crée une nouvelle ligne.
        if (
    champ.matches('input[name$="-quantite"]') &&
    event.key === "Enter"
) {
    event.preventDefault();
    event.stopPropagation();

    ajouterLigneEtFocus(champ);
    return;
}

        // 4. Scanner un produit avec Entrée.
        if (
            !champ.matches("input.produit-depot-recherche") ||
            event.key !== "Enter"
        ) {
            return;
        }

        event.preventDefault();

        const codeBarres = champ.value.trim();

        if (!codeBarres) return;

        const ligne = champ.closest("tr");

        if (!ligne) return;

        const champCode = ligne.querySelector(
            'input[name$="-code_barres_scane"]'
        );

        const champQuantite = ligne.querySelector(
            'input[name$="-quantite"]'
        );

        const url = champ.dataset.scannerUrl;

        fetch(
            url + "?code_barres=" +
            encodeURIComponent(codeBarres),
            { credentials: "same-origin" }
        )
        .then(response => response.json())
        .then(data => {

            if (data.success && data.nom) {

                champ.value = data.nom;

                if (champCode) {
                    champCode.value = codeBarres;
                }

                // Charger les lots du produit.
                champ.dispatchEvent(
                    new Event("change", { bubbles: true })
                );

                // Placer le curseur dans Quantité.
                if (champQuantite) {
                    champQuantite.focus();
                    champQuantite.select();
                }

            } else {

                champ.value = "";

                if (champCode) {
                    champCode.value = "";
                }

                alert(
                    "Ce code-barres ne correspond à aucun produit existant."
                );

                champ.focus();
            }

        })
        .catch(error => {

            console.error("Erreur scanner :", error);

            alert(
                "Impossible de rechercher ce code-barres."
            );

            champ.focus();

        });

    });

})();
