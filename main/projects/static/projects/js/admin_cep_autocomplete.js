(function($) {
    const API_URL = 'https://brasilapi.com.br/api/cep/v2/';
    
    let is_searching_cep = false;

    function debounce(func, wait) {
        let timeout;
        return function(...args) {
            const context = this;
            clearTimeout(timeout);
            timeout = setTimeout(() => func.apply(context, args), wait);
        };
    }

    function search_cep(zip_input) {
        const cep = zip_input.val().replace(/\D/g, ''); 

        if (cep.length !== 8 || is_searching_cep) {
            return;
        }
        
        is_searching_cep = true; 

        const prefix = zip_input.attr('id').replace('zip_code', ''); 

        const street_field = $('#' + prefix + 'address');
        const neighborhood_field = $('#' + prefix + 'complement');
        const city_field = $('#' + prefix + 'city');
        const state_field = $('#' + prefix + 'state');
        const number_field = $('#' + prefix + 'number');
        const latitude_field = $('#' + prefix + 'latitude');
        const longitude_field = $('#' + prefix + 'longitude');

        const input_list = [
            street_field, 
            neighborhood_field, 
            city_field, 
            state_field, 
            number_field, 
            latitude_field, 
            longitude_field
        ];

        input_list.forEach(field => {
            field.val('Buscando...').prop('disabled', true);
        });
        zip_input.addClass('loading'); 

        $.ajax({
            url: API_URL + cep,
            type: 'GET',
            dataType: 'json',
            success: function(data) {
                input_list.forEach(field => {
                    field.val('').prop('disabled', false);
                });

                if (data.message && data.message.includes("CEP não encontrado")) {
                    alert("CEP não encontrado. Por favor, preencha o endereço manualmente.");
                    street_field.focus();
                } else if (!data.city || data.length === 0) {
                    alert("Erro ou CEP inválido retornado pela API. Tente novamente ou preencha manualmente.");
                    street_field.focus();
                } else {
                    const result = Array.isArray(data) ? data[0] : data;
                    
                    street_field.val(result.street ?? '').trigger('change');
                    neighborhood_field.val(result.neighborhood ?? '').trigger('change'); 
                    city_field.val(result.city ?? '').trigger('change');
                    state_field.val(result.state ?? '').trigger('change');
                    
                    const lat = result.location?.coordinates?.latitude ?? '';
                    const lon = result.location?.coordinates?.longitude ?? '';
                    
                    latitude_field.val(lat).trigger('change');
                    longitude_field.val(lon).trigger('change');

                    if (result.street === null || result.street === '') {
                        street_field.focus();
                    } else {
                        number_field.focus();
                    }
                }
            },
            error: function() {
                alert("Erro na conexão com a API de CEP. Verifique sua rede.");
                input_list.forEach(field => {
                    field.val('').prop('disabled', false);
                });
            },
            complete: function() {
                zip_input.removeClass('loading');
                is_searching_cep = false; 
            }
        });
    }

    const debounced_search = debounce(search_cep, 500);

    $(document).ready(function() {
        const zip_inputs = $('input[id$="-zip_code"]');
        
        zip_inputs.on('input', function() {
            debounced_search($(this));
        });
        
        zip_inputs.on('blur', function() {
            const zip_input = $(this);
            const raw_cep = zip_input.val().replace(/\D/g, '');
            
            if (raw_cep.length === 8 && !is_searching_cep) {
                search_cep(zip_input);
            }
        });
    });

})(django.jQuery);