document.addEventListener("DOMContentLoaded", function () {
    var $ = django.jQuery; // ⚡ jQuery admin

    console.log("[admin_autocomplete] script chargé");

    // ⚡ Initialise DAL + Select2 pour tous les widgets
    function initDALWidgets() {
        $('.autocomplete-light-widget').each(function () {
            //autocomplete_light.init(); // DAL
        });
    }

    initDALWidgets();

    // ⚡ fill_lot_by_product dynamique
    function updateLotOptions(prodSelect) {
        if (!prodSelect) return;
        var name = prodSelect.name;
        var prefix = name.replace(/-produit$/, "");
        var lotSelect = document.querySelector("#id_" + prefix + "-lot");
        if (!lotSelect) return;

        lotSelect.innerHTML = "";
        lotSelect.add(new Option("---------", ""));

        var prodId = prodSelect.value;
        if (!prodId) return;

        fetch("/ventes/api/get_lots/" + prodId + "/")
            .then(r => r.json())
            .then(data => {
                lotSelect.innerHTML = "";
                lotSelect.add(new Option("---------", ""));
                data.forEach(lot => {
                    var info = `${lot.numero_lot} | Exp:${lot.date_expiration} | Qté:${lot.quantite} ${lot.unite || ""}`;
                    var prix = [];
                    if (lot.prix_detail) prix.push(`p.u.d:${lot.prix_detail}$`);
                    if (lot.prix_gros) prix.push(`p.u.g:${lot.prix_gros}$`);
                    lotSelect.add(new Option(info + "|" + prix.join("|"), lot.id));
                });

                if ($(lotSelect).data('select2')) $(lotSelect).select2('destroy');
                $(lotSelect).select2({ width: '100%' });
            });
    }

    function attachListeners() {
        $("select[name$='-produit']").each(function () {
            if (this._lotListenerAttached) return;
            this._lotListenerAttached = true;

            $(this).on("change select2:select select2:clear", function () {
                updateLotOptions(this);
            });

            if (this.value) updateLotOptions(this);
        });
    }

    attachListeners();

    // ⚡ Observer les ajouts dynamiques d'inlines
    document.body.addEventListener('formset:added', function () {
        initDALWidgets();
        attachListeners();
    });
});
