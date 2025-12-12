(function ($) {
    $(document).ready(function () {
        $(':input[data-mask]').each(function () {
            const input = $(this);
            input.mask(input.data('mask'));
        });
    });
})(django.jQuery);