
document.addEventListener("DOMContentLoaded", function () {

    const aujourdHui = new Date();
    aujourdHui.setHours(0, 0, 0, 0);

    // Ajouter des mois en conservant correctement le jour
    function ajouterMois(date, mois) {
        const resultat = new Date(date);
        const jour = resultat.getDate();

        resultat.setDate(1);
        resultat.setMonth(resultat.getMonth() + mois);

        const dernierJour = new Date(
            resultat.getFullYear(),
            resultat.getMonth() + 1,
            0
        ).getDate();

        resultat.setDate(Math.min(jour, dernierJour));

        return resultat;
    }

    document.querySelectorAll(
        "span[data-expiration]"
    ).forEach(function (element) {

        const ligne = element.closest("tr");
        if (!ligne) return;

        const valeur = element.dataset.expiration;

        let couleur;

        if (!valeur) {
            couleur = "#d9efff"; // Bleu ciel
        } else {
            const dateExpiration = new Date(valeur + "T00:00:00");

            if (dateExpiration < aujourdHui) {
                couleur = "#f4b6b6"; // Rouge : expiré
            }
            else if (dateExpiration <= ajouterMois(aujourdHui, 1)) {
                couleur = "#fff2b3"; // Jaune : 1 mois
            }
            else if (dateExpiration <= ajouterMois(aujourdHui, 3)) {
                couleur = "#f7d6d9"; // Rouge léger : 3 mois
            }
            else if (dateExpiration <= ajouterMois(aujourdHui, 6)) {
                couleur = "#fcebed"; // Rouge très léger : 6 mois
            }
            else {
                couleur = "#d9efff"; // Bleu ciel : plus de 6 mois
            }
        }

        // Colorer toutes les cellules de la ligne
        ligne.querySelectorAll("td").forEach(function (cellule) {
            cellule.style.setProperty(
                "background-color",
                couleur,
                "important"
            );
        });

    });

});
