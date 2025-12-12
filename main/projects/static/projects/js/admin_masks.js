(function($) {
    // A função django.jQuery garante a compatibilidade com o jQuery do Django Admin
    $(document).ready(function() {
        // Itera sobre todos os elementos de input que possuem o atributo 'data-mask'
        $(':input[data-mask]').each(function() {
            var $input = $(this);
            // Aplica a função .mask() usando o valor do atributo data-mask
            $input.mask($input.data('mask'));
        });
    });
})(django.jQuery);