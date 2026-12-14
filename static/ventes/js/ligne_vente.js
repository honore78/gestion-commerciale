(function($){
    $(document).ready(function(){
        // récupère la valeur du champ statut dans le formulaire de Vente
        // adapt to your field id: check page source; commonly 'id_statut' or 'id_statut'
        var $statutField = $('#id_statut, select[name="statut"], input#id_statut');

        function normalize(s) {
            if(!s) return '';
            return s.toString().toLowerCase().replace(/\s+/g,'').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
        }

        function applyColoring(){
            var statutText = $statutField.length ? $statutField.val() : '';
            var statut = normalize(statutText);

            // decide classes
            var rowClass = '';
            if (statut.indexOf('valid') !== -1 || statut.indexOf('validée') !== -1 || statut.indexOf('validé') !== -1) {
                rowClass = 'ligne-vente-row-valide';
            } else if (statut.indexOf('annul') !== -1 || statut.indexOf('annulée') !== -1 || statut.indexOf('annulé') !== -1) {
                rowClass = 'ligne-vente-row-annule';
            } else {
                rowClass = '';
            }

            // clear existing classes first
            $('.inline-related tbody tr').removeClass('ligne-vente-row-valide ligne-vente-row-annule');
            if (rowClass) {
                $('.inline-related tbody tr').addClass(rowClass);
            }
        }

        // initial apply
        applyColoring();

        // if statut field changes in the form, reapply (rare in add page, but useful)
        $statutField.on('change input', function(){
            applyColoring();
        });

        // handle dynamically added inlines (formset added)
        $(document.body).on('formset:added', function(e, row, formsetName) {
            applyColoring();
        });
    });
})(django.jQuery);
