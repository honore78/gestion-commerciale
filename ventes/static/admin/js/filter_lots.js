// ventes/static/admin/js/filter_lots.js
document.addEventListener("DOMContentLoaded", function () {
  console.log("[filter_lots] script chargé");

  // Trouve les selects "produit" sur la page (différentes variations de name/id possible)
  function getProduitSelectors(root=document) {
    return Array.from(root.querySelectorAll(
      "select[name$='-produit'], select[name*='produit'], select[id$='-produit'], select[id*='produit']"
    ));
  }

  function findRow(element) {
    return element.closest("tr") || element.closest(".inline-related") || element.closest(".tabular");
  }

  function findLotField(row) {
    if (!row) return null;
    return row.querySelector(
      "select[name$='-lot'], select[name*='-lot'], select[id$='-lot'], input[name$='-lot'], input[id$='-lot']"
    );
  }

  function findPrixField(row) {
    if (!row) return null;
    return row.querySelector("input[name$='-prix_unitaire'], input[name*='prix_unitaire'], input[id*='prix_unitaire']");
  }

  function attachHandlerTo(select) {
    if (!select || select._filterLotsAttached) return;
    select._filterLotsAttached = true;

    // HONOREAL select.addEventListener("change", function () {
      // ✅ Compatibilité Select2 ET natif
      $(select).on("change select2:select select2:clear", function () {
      const produitId = this.value;
      console.log("[filter_lots] produit sélectionné:", this.name, produitId);

      const row = findRow(this);
      const lotField = findLotField(row);
      const prixField = findPrixField(row);

      // Si pas de lotField trouvé (widget raw_id ou autre) on loggue
      if (!lotField) {
        console.warn("[filter_lots] aucun champ 'lot' trouvé dans la ligne");
      }

      if (!produitId) {
        // vider option si produit vide
        if (lotField && lotField.tagName === "SELECT") {
          lotField.innerHTML = '<option value="">---------</option>';
        }
        return;
      }

      // --- récupérer les lots pour ce produit ---
      fetch(`/ventes/api/get_lots/${produitId}/`)
        .then(resp => {
          if (!resp.ok) throw new Error("HTTP " + resp.status);
          return resp.json();
        })
        .then(data => {
          console.log("[filter_lots] lots reçus:", data);
          if (!lotField) return;

          // Select case
          if (lotField.tagName === "SELECT") {
            // vider et ajouter option par défaut
            lotField.innerHTML = "";
            lotField.add(new Option("Choisir un lot...", ""));
            if (!Array.isArray(data) || data.length === 0) {
              lotField.add(new Option("Aucun lot disponible", ""));
              return;
            }
            data.forEach(lot => {
              let text = `Lot: ${lot.numero_lot} — Stock: ${lot.quantite} ${lot.unite} — Prix: ${lot.prix_unitaire}`;
              if (lot.date_expiration && lot.date_expiration !== "—") {
                text += ` — Exp: ${lot.date_expiration}`;
              }
              const opt = new Option(text, lot.id);
              lotField.add(opt);
            });
            // choisir le premier lot par défaut (optionnel)
            if (data.length > 0) {
              lotField.value = data[0].id;
              lotField.dispatchEvent(new Event("change"));
            }
          } else if (lotField.tagName === "INPUT") {
            // raw_id widget (input) — on met l'ID du lot dans le champ input
            if (data.length > 0) {
              lotField.value = data[0].id;
              // si il y a un span affichant le texte on essaie de le mettre à jour (best-effort)
              const disp = row.querySelector(".vForeignKeyRawIdAdminField, .related-lookup, span");
              if (disp) {
                try { disp.textContent = `Lot: ${data[0].numero_lot} — Stock: ${data[0].quantite}`; } catch(e){/* best effort */ }
            }
            } else {
              lotField.value = "";
            }
          }
        })
        .catch(err => {
          console.error("[filter_lots] erreur fetch get_lots:", err);
        });

      // --- récupérer les infos produit (prix) ---
      fetch(`/ventes/api/get_produit_infos/${produitId}/`)
        .then(resp => {
          if (!resp.ok) throw new Error("HTTP " + resp.status);
          return resp.json();
        })
        .then(pdata => {
          console.log("[filter_lots] produit infos:", pdata);
          if (prixField && pdata.prix_detail !== undefined) {
            prixField.value = pdata.prix_detail;
          }
        })
        .catch(err => {
          console.error("[filter_lots] erreur fetch get_produit_infos:", err);
        });
    });
  }

  // Attacher aux selects existants
  getProduitSelectors().forEach(attachHandlerTo);

  // Observer les inlines ajoutés dynamiquement (bouton "Ajouter un objet")
  const mo = new MutationObserver(mutations => {
    mutations.forEach(m => {
      m.addedNodes.forEach(node => {
        if (node.nodeType !== 1) return;
        getProduitSelectors(node).forEach(attachHandlerTo);
      });
    });
  });
  mo.observe(document.body, { childList: true, subtree: true });
});


