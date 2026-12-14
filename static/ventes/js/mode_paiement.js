

(function($) {
    $(document).ready(function() {

        function toggleCreditFields() {
            const mode = $('#id_mode_paiement').val();

            if (mode === 'credit') {
                // Afficher les champs paiement à crédit
                $('#id_creancier').closest('.form-row, .field-creancier').show();
                $('#id_numero_tele').closest('.form-row, .field-numero_tele').show();
                $('#id_montant_a_payer').closest('.form-row, .field-montant_a_payer').show();
            } else {
                // Cacher les champs mais ne pas les désactiver
                $('#id_creancier').closest('.form-row, .field-creancier').hide();
                $('#id_numero_tele').closest('.form-row, .field-numero_tele').hide();
                $('#id_montant_a_payer').closest('.form-row, .field-montant_a_payer').hide();
            }
        }

        // Initialisation au chargement de la page
        toggleCreditFields();

        // Mise à jour quand on change le mode de paiement
        $('#id_mode_paiement').on('change', toggleCreditFields);

        // ⚡ Pour les inlines dynamiques DAL
        document.body.addEventListener('formset:added', function(event) {
            toggleCreditFields();
        });

    });
})(django.jQuery);


