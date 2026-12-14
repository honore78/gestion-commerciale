// ventes/static/ventes/js/fill_lot_by_product.js
/*document.addEventListener("DOMContentLoaded", function () {
  console.log("[fill_lot_by_product] script chargé");

  function apiUrlFor(productId) {
    return "/ventes/api/get_lots/" + productId + "/";
  }

  function updateLotOptions(prodSelect) {
    if (!prodSelect) return;
    var name = prodSelect.name;
    var prefix = name.replace(/-produit$/, "");
    var lotSelect = document.querySelector("#id_" + prefix + "-lot");
    if (!lotSelect) return;

    // ✅ Reset complet avant ajout
    lotSelect.innerHTML = "";
    var empty = new Option("---------", "");
    lotSelect.add(empty);

    var prodId = prodSelect.value;
    if (!prodId) return;

    fetch(apiUrlFor(prodId))
      .then((resp) => resp.json())
      .then((data) => {
        // ✅ On nettoie avant (anti-doublons)
        lotSelect.innerHTML = "";
        lotSelect.add(new Option("---------", ""));

        data.forEach((lot) => {
          var info = `${lot.numero_lot} | Exp:${lot.date_expiration} | Qté:${lot.quantite} ${lot.unite || ""}`;
          var prix = [];
          if (lot.prix_detail && lot.prix_detail > 0) prix.push(`p.u.d:${lot.prix_detail}$`);
          if (lot.prix_gros && lot.prix_gros > 0) prix.push(`p.u.g:${lot.prix_gros}$`);

          var opt = new Option(info + "|" + prix.join("|"), lot.id);
          lotSelect.add(opt);
        });

        // ✅ Supprimer un éventuel Select2 existant avant de le réinitialiser
        if ($(lotSelect).data("select2")) {
          $(lotSelect).select2('destroy');
        }

        // ⚡ Réactiver Select2 proprement
        $(lotSelect).select2({
          width: '100%',
          templateResult: function (lot) {
            if (!lot.id) return lot.text;
            var parts = lot.text.split("|");
            return $('<span><b>' + parts[0] + '</b><br><small>' + (parts[1] || '') + '</small></span>');
          },
          templateSelection: function (lot) {
            if (!lot.id) return lot.text;
            var parts = lot.text.split("|");
            return parts[0];
          }
        });
      })
      .catch((err) => {
        console.error("[fill_lot_by_product] erreur fetch lots:", err);
      });
  }

  function attachListeners() {
    document.querySelectorAll("select[name$='-produit']").forEach(function (sel) {
      // ✅ Empêche d'attacher deux fois
      if (sel._lotListenerAttached) return;
      sel._lotListenerAttached = true;

      $(sel).on("change select2:select select2:clear", function () {
        console.log("[fill_lot_by_product] produit changé → mise à jour lots");
        updateLotOptions(sel);
      });

      // ✅ Charger les lots existants au démarrage
      if (sel.value) updateLotOptions(sel);
    });
  }

  function watchAddRowButtons() {
    document.querySelectorAll(".add-row a, .add-row").forEach(function (btn) {
      if (btn._lotAddWatch) return;
      btn._lotAddWatch = true;
      btn.addEventListener("click", function () {
        setTimeout(function () {
          attachListeners();

          // ✅ Réactiver Select2 sur les nouveaux champs ajoutés
          document.querySelectorAll("select[name$='-produit'], select[name$='-lot']").forEach(function (s) {
            if (!$(s).data("select2")) {
              $(s).select2({ width: '100%' });
            }
          });

        }, 400);
      });
    });
  }

  // ✅ Exécution principale
  attachListeners();
  watchAddRowButtons();

  // ✅ Observer les ajouts dynamiques (sans multiplier les appels)
  var moTarget = document.querySelector("#inline-group") || document.body;
  try {
    var mo = new MutationObserver(function (mutations) {
      let changed = false;
      mutations.forEach((m) => {
        if (m.addedNodes.length > 0) changed = true;
      });
      if (changed) attachListeners();
    });
    mo.observe(moTarget, { childList: true, subtree: true });
  } catch (e) {}
});
