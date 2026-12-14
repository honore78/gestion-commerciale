(function () {
    document.addEventListener("DOMContentLoaded", function () {

        console.log("LOT SCANNER : JavaScript chargé");

        const champProduit = document.getElementById("id_produit");
        const champCodeBarres = document.getElementById("id_code_barres_scane");

        if (!champProduit || !champCodeBarres) {
            console.error("Champ produit ou code-barres caché introuvable !");
            return;
        }

        console.log("Champ unique produit/scanner trouvé !");

        champProduit.addEventListener("input", function () {
            champCodeBarres.value = "";
        });

        champProduit.addEventListener("keydown", function (e) {

            if (e.key !== "Enter") return;

            const code = champProduit.value.trim();
            if (!code) return;

            e.preventDefault();

            fetch(
                "/ventes/produit-par-code-barres/?code_barres="
                + encodeURIComponent(code)
            )
                .then(response => {
                    if (!response.ok) {
                        throw new Error("Erreur HTTP " + response.status);
                    }
                    return response.json();
                })
                .then(data => {

                    if (data.success) {
                        champCodeBarres.value = code;
                        champProduit.value = data.nom;

                        console.log("Produit reconnu :", data.nom);
                    } else {
                        champCodeBarres.value = "";
                        champProduit.value = "";
                        alert(data.message);
                    }
                })
                .catch(error => {
                    console.error("Erreur AJAX :", error);
                    alert("Erreur lors de la recherche du produit.");
                });
        });
    });
})();