
document.addEventListener("DOMContentLoaded", function () {

    const selecteur = [
        "#nav-sidebar .module",
        "#content-main .module"
    ].join(",");

    const modules = document.querySelectorAll(selecteur);
    const stockage = "application_ouverte";

    // Détecter la page d'accueil Django
    const chemin = window.location.pathname.replace(/\/+$/, "");
    const estAccueil = chemin === "/admin";

    function obtenirLien(module) {
        return module.querySelector("caption a.section");
    }

    function obtenirCle(module) {
        const lien = obtenirLien(module);
        if (!lien) return null;

        return new URL(lien.href, window.location.origin).pathname;
    }

    function appliquerEtat(cle, ouvert) {
        modules.forEach(function (module) {

            if (obtenirCle(module) !== cle) return;

            module.classList.toggle("application-ouverte", ouvert);

            const lien = obtenirLien(module);

            if (lien) {
                lien.setAttribute(
                    "aria-expanded",
                    ouvert ? "true" : "false"
                );
            }
        });

        localStorage.setItem(stockage, ouvert ? cle : "");
    }

    // À l'accueil, toutes les applications sont fermées
    if (estAccueil) {
        localStorage.removeItem(stockage);
    }

    const cleEnregistree = estAccueil
        ? null
        : localStorage.getItem(stockage);

    modules.forEach(function (module) {

        const lien = obtenirLien(module);
        if (!lien) return;

        const cle = obtenirCle(module);
        const ouverte = cle === cleEnregistree;

        module.classList.toggle("application-ouverte", ouverte);

        lien.setAttribute(
            "aria-expanded",
            ouverte ? "true" : "false"
        );

        lien.addEventListener("click", function (event) {

            event.preventDefault();

            const estOuverte =
                module.classList.contains("application-ouverte");

            appliquerEtat(cle, !estOuverte);
        });
    });

});
