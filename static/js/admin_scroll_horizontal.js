
document.addEventListener("DOMContentLoaded", function () {

    // Création de la barre horizontale fixe
    const barre = document.createElement("div");
    barre.id = "admin-scroll-horizontal";

    const contenu = document.createElement("div");
    contenu.id = "admin-scroll-horizontal-contenu";

    barre.appendChild(contenu);
    document.body.appendChild(barre);

    let zoneActive = null;
    let synchronisation = false;

    const selecteur = [
        "#changelist .results",
        ".inline-group .tabular"
    ].join(",");

    // Vérifier si une zone possède un défilement horizontal
    function estDefilable(zone) {
        return zone &&
            zone.scrollWidth > zone.clientWidth + 2;
    }

    // Synchroniser la barre avec la zone sélectionnée
    function choisirZone(zone) {

        if (!estDefilable(zone)) return;
        if (zone === barre || barre.contains(zone)) return;

        if (zoneActive === zone) return;

        zoneActive = zone;

        contenu.style.width =
            (window.innerWidth + zone.scrollWidth - zone.clientWidth) + "px";

        barre.style.display = "block";

        synchronisation = true;
        barre.scrollLeft = zone.scrollLeft;
        synchronisation = false;
    }

    // Détecter le tableau sur lequel travaille l'utilisateur
    document.addEventListener("pointerover", function (event) {

        const zone = event.target.closest(selecteur);

        if (zone) {
            choisirZone(zone);
        }
    });

    // Détecter également la navigation au clavier
    document.addEventListener("focusin", function (event) {

        const zone = event.target.closest(selecteur);

        if (zone) {
            choisirZone(zone);
        }
    });

    // Synchroniser le déplacement horizontal du tableau
    document.addEventListener("scroll", function (event) {

        if (synchronisation || !zoneActive) return;

        if (event.target === zoneActive) {

            synchronisation = true;
            barre.scrollLeft = zoneActive.scrollLeft;
            synchronisation = false;
        }

    }, true);

    // Synchroniser le déplacement de la barre fixe vers le tableau
    barre.addEventListener("scroll", function () {

        if (!zoneActive || synchronisation) return;

        synchronisation = true;
        zoneActive.scrollLeft = barre.scrollLeft;
        synchronisation = false;
    });

    // Actualiser les dimensions lors du redimensionnement
    window.addEventListener("resize", function () {

        if (zoneActive && estDefilable(zoneActive)) {

            synchronisation = true;

            contenu.style.width =
                (window.innerWidth + zoneActive.scrollWidth - zoneActive.clientWidth) + "px";

            barre.scrollLeft = zoneActive.scrollLeft;

            synchronisation = false;
        }
    });

    // Sélectionner automatiquement la première zone défilable
    document.querySelectorAll(selecteur).forEach(function (zone) {

        if (!zoneActive && estDefilable(zone)) {
            choisirZone(zone);
        }
    });

    // Navigation horizontale avec les flèches du clavier
    document.addEventListener("keydown", function (event) {

        if (!zoneActive) return;

        // Ne pas perturber la saisie dans les champs
        const element = event.target;

        if (
            element.matches("input, textarea, select") ||
            element.isContentEditable
        ) {
            return;
        }

        if (event.key === "ArrowRight" || event.key === "ArrowLeft") {

            event.preventDefault();

            const pas = 60;

            synchronisation = true;

            if (event.key === "ArrowRight") {
                barre.scrollLeft += pas;
            } else {
                barre.scrollLeft -= pas;
            }

            zoneActive.scrollLeft = barre.scrollLeft;

            synchronisation = false;
        }
    });


});
