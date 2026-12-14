/*(function($) {
    $(document).ready(function() {
        $('#id_nom_client').on('change', function() {
            let client = $(this).val();
            if (!client) return;

            $.getJSON("/ventes/credit-total/" + client + "/", function(data) {
                $('#id_montant_total_du').val(data.total_du);
            });
        });
    });
})(django.jQuery);
*/

(function($) {
    $(document).ready(function() {

        $('#id_nom_client').on('change', function () {
            let client = $(this).val();
            if (!client) return;

            $.getJSON("/ventes/credit-total-client/?client=" + client, function(data) {
                $('#id_total_credits').val(data.total_du);
            });
        });

    });
})(django.jQuery);




