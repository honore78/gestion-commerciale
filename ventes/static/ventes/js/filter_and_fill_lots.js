// ventes/static/admin/js/filter_and_fill_lots.js
/*document.addEventListener("DOMContentLoaded", function () {

  console.log("[filter_and_fill_lots] script chargé");

  // --- Helpers ---
  function getProduitSelectors(root=document) {
    return Array.from(root.querySelectorAll(
      "select[name$='-produit'], select[name*='produit'], .autocomplete-light-widget"
    ));
  }

  function findRow(element) {
    return element.closest("tr") || element.closest(".inline-related") || element.closest(".tabular");
  }

  function findLotField(row) {
    if (!row) return null;
    return row.querySelector(
      "select[name$='-lot'], select[name*='-lot'], input[name$='-lot'], input[name*='-lot']"
    );
  }

  function findPrixField(row) {
    if (!row) return null;
    return row.querySelector(
      "input[name$='-prix_unitaire'], input[name*='prix_unitaire']"
    );
  }

  function fetchLots(produitId, callback) {
    if (!produitId) return callback([]);
    fetch(`/ventes/api/get_lots/${produitId}/`)
      .then(resp => resp.json())
      .then(data => callback(data))
      .catch(err => console.error("[filter_and_fill_lots] erreur fetch lots:", err));
  }

  function fetchProduitInfos(produitId, callback) {
    if (!produitId) return callback({});
    fetch(`/ventes/api/get_produit_infos/${produitId}/`)
      .then(resp => resp.json())
      .then(data => callback(data))
      .catch(err => console.error("[filter_and_fill_lots] erreur fetch produit infos:", err));
  }

  // --- Mise à jour du lot ---
  function updateLotOptions(prodSelect) {
    if (!prodSelect) return;
    const row = findRow(prodSelect);
    const lotField = findLotField(row);
    const prixField = findPrixField(row);
    const produitId = prodSelect.value;

    if (!lotField) {
      console.warn("[filter_and_fill_lots] aucun champ 'lot' trouvé dans la ligne");
      return;
    }

    // Vider lot au départ
    if (lotField.tagName === "SELECT") {
      lotField.innerHTML = "";
      lotField.add(new Option("Choisir un lot...", ""));
    } else if (lotField.tagName === "INPUT") {
      lotField.value = "";
    }

    if (!produitId) return;

    fetchLots(produitId, function(lots) {
      if (!lots.length) {
        if (lotField.tagName === "SELECT") {
          lotField.add(new Option("Aucun lot disponible", ""));
        }
        return;
      }

      if (lotField.tagName === "SELECT") {
        lots.forEach(lot => {
          let text = `Lot: ${lot.numero_lot} — Stock: ${lot.quantite} ${lot.unite}`;
          if (lot.date_expiration && lot.date_expiration !== "—") {
            text += ` — Exp: ${lot.date_expiration}`;
          }
          const opt = new Option(text, lot.id);
          lotField.add(opt);
        });
        lotField.value = lots[0].id;
        lotField.dispatchEvent(new Event("change"));

        // ⚡ Optionnel: Select2
        if (typeof $ !== "undefined" && $.fn.select2) {
          $(lotField).select2({ width: "100%" });
        }
      } else if (lotField.tagName === "INPUT") {
        lotField.value = lots[0].id;
        const disp = row.querySelector(".vForeignKeyRawIdAdminField, .related-lookup, span");
        if (disp) {
          disp.textContent = `Lot: ${lots[0].numero_lot} — Stock: ${lots[0].quantite}`;
        }
      }
    });

    fetchProduitInfos(produitId, function(info) {
      if (prixField && info.prix_detail !== undefined) {
        prixField.value = info.prix_detail;
      }
    });
  }

  function attachListeners(root=document) {
    getProduitSelectors(root).forEach(function(sel) {
      if (sel._filterLotsAttached) return;
      sel.addEventListener("change", function() { updateLotOptions(sel); });
      sel._filterLotsAttached = true;

      // Autocomplete light event
      if (sel.classList.contains("autocomplete-light-widget")) {
        sel.addEventListener("autocompleteselect", function(e){
          updateLotOptions(sel);
        });
      }

      if (sel.value) updateLotOptions(sel);
    });
  }

  // --- Observer pour inlines dynamiques ---
  const mo = new MutationObserver(function(mutations) {
    mutations.forEach(m => {
      m.addedNodes.forEach(node => {
        if (node.nodeType !== 1) return;
        attachListeners(node);
      });
    });
  });
  mo.observe(document.body, { childList: true, subtree: true });

  attachListeners();
});
*/