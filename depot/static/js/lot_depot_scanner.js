
(function () {
    function initialiserScanner() {
        console.log("LOT DEPOT SCANNER : JavaScript chargé");

        const champProduit = document.getElementById("id_nom_produit");
        const champCode = document.getElementById("id_code_barres_scane");

        if (!champProduit || !champCode) {
            console.error("Champ produit ou champ code-barres introuvable.");
            return;
        }

        // Si l'utilisateur modifie le nom, le code scanné précédent est annulé.
        champProduit.addEventListener("input", function () {
            champCode.value = "";
        });

        champProduit.addEventListener("keydown", function (e) {
            if (e.key !== "Enter") return;

            const code = champProduit.value.trim();
            if (!code) return;

            e.preventDefault();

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
                if (data.success) {
                    champCode.value = code;
                    champProduit.value = data.nom;
                    console.log("Produit scanné :", data.nom);
                } else {
                    champCode.value = "";
                    champProduit.value = "";
                    alert(data.message || "Produit introuvable.");
                    champProduit.focus();
                }
            })
            .catch(error => {
                console.error("Erreur scanner :", error);
                champCode.value = "";
                alert("Erreur lors de la recherche du produit.");
            });
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialiserScanner);
    } else {
        initialiserScanner();
    }
})();
