document.addEventListener("DOMContentLoaded", function () {

    // ==============================
    // AJOUT D'UNE LIGNE
    // ==============================

    const addButton = document.getElementById("add-line");
    const tbody = document.getElementById("lignes-vente");
    const emptyTemplate = document.getElementById("empty-form");
    const totalForms = document.querySelector(
        'input[name$="-TOTAL_FORMS"]'
    );

    if (addButton && tbody && emptyTemplate && totalForms) {

        addButton.addEventListener("click", function () {

            const index = parseInt(totalForms.value, 10);

            let html = emptyTemplate.innerHTML;

            html = html.replace(/__prefix__/g, index);

            const temporary = document.createElement("tbody");
            temporary.innerHTML = html.trim();

            const newRow = temporary.firstElementChild;

            tbody.appendChild(newRow);

            totalForms.value = index + 1;

            // Initialiser l'autocomplétion DAL sur la nouvelle ligne
            if (window.jQuery && jQuery.fn.djangoSelect2) {
                jQuery(newRow)
                    .find(".autocomplete-light-widget")
                    .each(function () {
                        jQuery(this).djangoSelect2();
                    });
            }

        });
    }

    // ==============================
    // SUPPRESSION D'UNE LIGNE
    // ==============================

    document.addEventListener("click", function (event) {

        const button = event.target.closest(".remove-line");

        if (!button) return;

        const row = button.closest("tr");

        if (!row) return;

        const deleteCheckbox = row.querySelector(
            'input[type="checkbox"][name$="-DELETE"]'
        );

        if (deleteCheckbox) {
            deleteCheckbox.checked = true;
            row.style.display = "none";
        } else {
            row.remove();
        }

    });

    // ==============================
    // AFFICHAGE DES CHAMPS CRÉDIT
    // ==============================

    const modePaiement = document.getElementById("id_mode_paiement");
    const creditFields = document.getElementById("credit-fields");

    function afficherChampsCredit() {

        if (!modePaiement || !creditFields) return;

        if (modePaiement.value === "credit") {
            creditFields.style.display = "flex";
        } else {
            creditFields.style.display = "none";
        }
    }

    if (modePaiement) {
        modePaiement.addEventListener("change", afficherChampsCredit);
        afficherChampsCredit();
    }

});