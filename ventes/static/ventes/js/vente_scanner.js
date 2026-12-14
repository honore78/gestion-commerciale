
document.addEventListener("DOMContentLoaded", function () {
        // Placer automatiquement le curseur dans le premier scanner
    // Placer le curseur dans le scanner après le chargement complet
   // Masquer l'en-tête de la colonne Produit
   // Masquer uniquement la cellule du champ Produit
document.querySelectorAll('select[name$="-produit"]').forEach(function (champ) {
    const cellule = champ.closest("td");

    if (cellule) {
        cellule.style.display = "none";
    }
});
document.querySelectorAll('select[name$="-produit"]').forEach(function (champ) {

    const tableau = champ.closest("table");
    if (!tableau) return;

    const index = Array.from(champ.closest("tr").children).indexOf(
        champ.closest("td")
    );

    const entete = tableau.querySelector("thead tr");

    if (entete && index >= 0 && entete.children[index]) {
        entete.children[index].style.display = "none";
    }
});
window.addEventListener("load", function () {

    setTimeout(function () {

        const scanner = document.querySelector(
            ".scan-code-barres-vente"
        );

        if (scanner) {
            scanner.focus();
        }

    }, 500);

});

    // Scanner d'un produit dans les lignes de vente
    document.addEventListener("keydown", function (e) {

        const scanner = e.target.closest(".scan-code-barres-vente");

        if (!scanner || e.key !== "Enter") return;

        e.preventDefault();

        const code = scanner.value.trim();

        if (!code) return;

        const ligne = scanner.closest("tr");

        const produitSelect = ligne.querySelector(
            'select[name$="-produit"]'
        );

        fetch(
            "/ventes/produit-par-code-barres/?code_barres=" +
            encodeURIComponent(code)
        )
        .then(response => {
            if (!response.ok) {
                throw new Error("Erreur HTTP " + response.status);
            }
            return response.json();
        })
        .then(data => {

            if (!data.success) {
                scanner.value = "";
                delete scanner.dataset.codeOriginal;
                alert(data.message || "Produit introuvable.");
                scanner.focus();
                return;
            }

            // Mémoriser le véritable code scanné
            scanner.dataset.codeOriginal = code;

            // Sélectionner le produit
            let option = Array.from(produitSelect.options).find(
                opt => opt.value === String(data.id)
            );

            if (!option) {
                option = new Option(data.nom, data.id, true, true);
                produitSelect.add(option);
            }

            produitSelect.value = data.id;

            produitSelect.dispatchEvent(
                new Event("change", { bubbles: true })
            );

            // Afficher le nom dans le scanner
            scanner.value = data.nom;

            // Aller à la quantité
            const quantite = ligne.querySelector(
                'input[name$="-quantite"]'
            );

            if (quantite) {
                quantite.focus();
            }

        })
        .catch(error => {
            console.error("Erreur scanner vente :", error);
            alert("Erreur lors de la recherche du produit.");
        });
    });

    // Recherche automatique lorsque l'utilisateur choisit un nom
document.addEventListener("change", function (e) {

    const scanner = e.target.closest(".scan-code-barres-vente");

    if (!scanner) return;

    const valeur = scanner.value.trim();

    if (!valeur) return;

    const ligne = scanner.closest("tr");

    const produitSelect = ligne.querySelector(
        'select[name$="-produit"]'
    );

    fetch(
        "/ventes/produit-par-code-barres/?code_barres=" +
        encodeURIComponent(valeur)
    )
    .then(response => response.json())
    .then(data => {

        if (!data.success) return;

        let option = Array.from(produitSelect.options).find(
            opt => opt.value === String(data.id)
        );

        if (!option) {
            option = new Option(data.nom, data.id, true, true);
            produitSelect.add(option);
        }

        produitSelect.value = String(data.id);

        if (window.django && django.jQuery) {
            django.jQuery(produitSelect).trigger("change");
        } else {
            produitSelect.dispatchEvent(
                new Event("change", { bubbles: true })
            );
        }

        scanner.value = data.nom;

// Charger également le prix pour le calcul du total
chargerPrixProduit(produitSelect);

// Placer automatiquement le curseur dans Quantité
const quantite = ligne.querySelector(
    'input[name$="-quantite"]'
);
if (quantite) {
    quantite.focus();
}

    })
    .catch(error => {
        console.error("Erreur recherche manuelle :", error);
    });

});

    // Restaurer le code-barres original avant l'enregistrement
    const formulaire = document.querySelector("#content form");

    if (formulaire) {
        formulaire.addEventListener("submit", function () {

            formulaire.querySelectorAll(
                ".scan-code-barres-vente"
            ).forEach(scanner => {

                if (scanner.dataset.codeOriginal) {
                    scanner.value = scanner.dataset.codeOriginal;
                }

            });

        });
    }

    // Préparer le scanner pour un nouveau scan
    document.addEventListener("focusin", function (e) {

        const scanner = e.target.closest(".scan-code-barres-vente");

        if (scanner && scanner.dataset.codeOriginal) {
            scanner.value = "";
            delete scanner.dataset.codeOriginal;
        }

    });
    // Détecter l'ajout d'une nouvelle ligne de vente
document.addEventListener("click", function (e) {

    const bouton = e.target.closest(".add-row");

    if (!bouton) return;

    // Attendre que Django Admin crée la nouvelle ligne
    setTimeout(function () {

        const lignes = document.querySelectorAll(
            "tr.form-row:not(.empty-form)"
        );

        if (lignes.length === 0) return;

        const derniereLigne = lignes[lignes.length - 1];

        const scanner = derniereLigne.querySelector(
            ".scan-code-barres-vente"
        );

        if (scanner) {
            scanner.focus();
        }

    }, 300);

});

document.addEventListener("keydown", function (e) {

    if (e.key !== "Enter") return;

    const cible = e.target;

    // Le scanner conserve son fonctionnement actuel
    if (cible.classList.contains("scan-code-barres-vente")) {
        return;
    }

    // Entrée dans le champ quantité
    if (cible.matches('input[name$="-quantite"]')) {

        e.preventDefault();
        e.stopPropagation();

        // Identifier le tableau de vente de cette ligne
        const ligneActuelle = cible.closest("tr");
        const tableau = ligneActuelle.closest("table");

        if (!tableau) return;

        // Trouver le bouton Ajouter de CE tableau uniquement
        const boutonAjouter = tableau.querySelector(
            "tr.add-row a"
        );

        if (!boutonAjouter) {
            console.error("Bouton Ajouter une ligne introuvable.");
            return;
        }

        // Ajouter une nouvelle ligne
        boutonAjouter.click();

        // Attendre que Django Admin crée la nouvelle ligne
        setTimeout(function () {

            const lignes = Array.from(
                tableau.querySelectorAll(
                    "tbody tr.form-row:not(.empty-form)"
                )
            );

            const nouvelleLigne = lignes[lignes.length - 1];

            if (!nouvelleLigne) return;

            const nouveauScanner = nouvelleLigne.querySelector(
                ".scan-code-barres-vente"
            );

            if (nouveauScanner) {
                nouveauScanner.focus();
            }

        }, 300);

        return;
    }

    // Empêcher Entrée de soumettre le formulaire
    if (
        cible.closest("#content form") &&
        !cible.matches("textarea, button, input[type=submit]")
    ) {
        e.preventDefault();
        e.stopPropagation();
    }

}, true);

// ======================================
// TOTAL GENERAL DANS LE TITRE DE L'INLINE
// ======================================

const prixProduits = {};

function actualiserTotalVente() {

    const affichage = document.getElementById("total-general-vente");

    if (!affichage) return;

    const lignes = document.querySelectorAll(
        "tr.form-row:not(.empty-form)"
    );

    const modePrix = document.querySelector('[name="mode_prix"]');
    const mode = modePrix ? modePrix.value : "detail";

    let total = 0;

    lignes.forEach(function (ligne) {

        const produit = ligne.querySelector('select[name$="-produit"]');
        const quantiteChamp = ligne.querySelector('input[name$="-quantite"]');

        if (!produit || !quantiteChamp) return;

        const id = produit.value;
        const quantite = parseFloat(
            quantiteChamp.value.replace(",", ".")
        ) || 0;

        const prix = prixProduits[id];

        if (!prix || quantite <= 0) return;

        const prixGros = parseFloat(prix.prix_gros) || 0;
const prixDetail = parseFloat(prix.prix_detail) || 0;

const prixUnitaire = (
    mode === "gros" && prixGros > 0
) ? prixGros : prixDetail;

        total += quantite * prixUnitaire;
    });

    const totalFC = total * 2400;

affichage.textContent =
    "$ " + total.toLocaleString("fr-FR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) +
    " | " +
    totalFC.toLocaleString("fr-FR", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    }) +
    " FC";
}


// Récupérer les prix de chaque produit

// Récupérer les prix de chaque produit
function chargerPrixProduit(produitSelect) {

    const ligne = produitSelect.closest("tr");
    const scanner = ligne.querySelector(".scan-code-barres-vente");

    // Utiliser le scanner ou, à défaut, le nom du produit sélectionné
    const valeur = scanner && scanner.value.trim()
        ? scanner.value.trim()
        : produitSelect.options[produitSelect.selectedIndex]?.text.trim();

    if (!valeur || !produitSelect.value) return;

    fetch(
        "/ventes/produit-par-code-barres/?code_barres=" +
        encodeURIComponent(valeur)
    )
    .then(response => response.json())
    .then(data => {

        if (!data.success) return;

        prixProduits[String(data.id)] = {
    prix_detail: data.prix_detail,
    prix_gros: data.prix_gros
};

// Afficher les informations du produit dans le champ Lot
const lotSelect = ligne.querySelector('select[name$="-lot"]');

if (lotSelect) {
    const prixDetail = parseFloat(data.prix_detail) || 0;
    const prixGros = parseFloat(data.prix_gros) || 0;

    const informations =
        data.unite + " | " +
        prixDetail.toLocaleString("fr-FR", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        }) + " $ (Détail) | " +
        (prixGros > 0
            ? prixGros.toLocaleString("fr-FR", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            }) + " $ (Gros)"
            : "Non défini (Gros)");

    lotSelect.setAttribute("data-placeholder", informations);

    const conteneur = lotSelect.parentElement.querySelector(
        ".select2-selection__placeholder"
    );

    if (conteneur) {
        conteneur.textContent = informations;
    }
}

actualiserTotalVente();
    })
    .catch(error => console.error("Erreur prix produit :", error));
}



// Quantité modifiée
document.addEventListener("input", function (e) {
    if (e.target.matches('input[name$="-quantite"]')) {
        actualiserTotalVente();
    }
});


// Produit modifié
document.addEventListener("change", function (e) {
    if (e.target.matches('select[name$="-produit"]')) {
        chargerPrixProduit(e.target);
    }

    if (e.target.matches('[name="mode_prix"]')) {
        actualiserTotalVente();
    }
});


// Première initialisation
// Première initialisation et récupération des prix
document.querySelectorAll('select[name$="-produit"]').forEach(function (produitSelect) {

    if (produitSelect.value) {
        chargerPrixProduit(produitSelect);
    }

});

actualiserTotalVente();


});
