(function ($) {
    $(document).ready(function () {

        const taxIdInput = $('.dynamic-tax-id-mask');

        const options = {
            onChange: function (cpfcnpj, e, field, options) {
                const masks = ['000.000.000-009', '00.000.000/0000-00'];
                const cleanCpfCnpj = cpfcnpj.replace(/\D/g, '');
                const mask = (cleanCpfCnpj.length > 11) ? masks[1] : masks[0];

                taxIdInput.mask(mask, options);
            },
        };

        taxIdInput.mask('000.000.000-009', options);
    });
})(django.jQuery);