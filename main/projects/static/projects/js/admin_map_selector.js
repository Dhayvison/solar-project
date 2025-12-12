(function ($) {

    // Adicione esta função ANTES de initializeMapSelector
    function geocodeAddress(address, latField, lonField, mapUpdateCallback) {
        // 1. URL da API Nominatim
        const nominatimUrl = 'https://nominatim.openstreetmap.org/search';

        // 2. Parâmetros da Requisição
        const params = {
            q: address, // A string de endereço a ser pesquisada
            format: 'jsonv2',
            limit: 1, // Queremos apenas o melhor resultado
            addressdetails: 0,
            polygon_svg: 0
        };

        // Constrói a URL com os parâmetros
        const queryString = new URLSearchParams(params).toString();
        const finalUrl = `${nominatimUrl}?${queryString}`;

        console.log("Buscando coordenadas no Nominatim para:", address);

        // 3. Realiza a chamada Fetch (assíncrona)
        fetch(finalUrl)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                if (data && data.length > 0) {
                    const result = data[0];
                    const lat = parseFloat(result.lat);
                    const lon = parseFloat(result.lon);

                    // 4. Se o resultado for válido, atualiza os campos
                    if (!isNaN(lat) && !isNaN(lon)) {
                        latField.val(lat.toFixed(7)).trigger('change');
                        lonField.val(lon.toFixed(7)).trigger('change');

                        // 5. Atualiza o mapa após o preenchimento dos campos
                        mapUpdateCallback();
                        console.log(`Nominatim SUCESSO. Coordenadas: ${lat.toFixed(7)}, ${lon.toFixed(7)}`);
                        return true;
                    }
                }
                console.log("Nominatim: Nenhum resultado de geolocalização encontrado para o endereço.");
                return false;
            })
            .catch(error => {
                console.error("Erro ao consultar Nominatim:", error);
                return false;
            });
    }

    function initializeMapSelector(prefix) {
        const zipField = $('#' + prefix + 'zip_code');
        const addressField = $('#' + prefix + 'address');
        const numberField = $('#' + prefix + 'number');
        const cityField = $('#' + prefix + 'city');
        const stateField = $('#' + prefix + 'state');
        const latField = $('#' + prefix + 'latitude');
        const lonField = $('#' + prefix + 'longitude');

        const mapContainerId = prefix + 'map_container';
        const mapDiv = $('<div>', { id: mapContainerId, class: 'leaflet-map-container' });

        latField.closest('div.form-row').before(mapDiv);

        let map;
        let marker;

        // Função para inicializar o mapa e o marcador
        function createMap(initialLat = 0, initialLon = 0, initialZoom = 5) {

            // Se os campos Lat/Lon tiverem valor, usa-os e aumenta o zoom
            const defaultLat = latField.val() ? parseFloat(latField.val()) : initialLat;
            const defaultLon = lonField.val() ? parseFloat(lonField.val()) : initialLon;
            const finalZoom = latField.val() ? 15 : initialZoom;

            map = L.map(mapContainerId).setView([defaultLat, defaultLon], finalZoom);

            L.tileLayer('https://www.google.cn/maps/vt?lyrs=s@189&gl=cn&x={x}&y={y}&z={z}', {
                attribution: 'Google Maps Satellite',
                maxZoom: 20
            }).addTo(map);

            marker = L.marker([defaultLat, defaultLon], {
                draggable: true
            }).addTo(map);

            // Adiciona o botão de localização após a inicialização do mapa
            addLocationButton();

            // Eventos do Marcador
            marker.on('dragend', function (e) {
                const latlng = marker.getLatLng();
                latField.val(latlng.lat.toFixed(6)).trigger('change');
                lonField.val(latlng.lng.toFixed(6)).trigger('change');
            });

            // Eventos dos Campos
            latField.on('change', updateMapAndMarker);
            lonField.on('change', updateMapAndMarker);

            if (!latField.val()) {
                zipField.on('change', function () {
                    setTimeout(updateMapAndMarker, 100);
                });
            }

            map.invalidateSize();
        }

        // Use a função para atualizar o mapa e o marcador
        function updateMapAndMarker() {
            const newLat = parseFloat(latField.val());
            const newLon = parseFloat(lonField.val());

            // Se a geolocalização for inválida (provavelmente 0, 0 após um CEP sem retorno)
            if (isNaN(newLat) || isNaN(newLon) || (newLat === 0 && newLon === 0)) {

                // Constrói a string de endereço a partir dos campos preenchidos
                const fullAddress = `${addressField.val()}, ${numberField.val()}, ${cityField.val()}, ${stateField.val()}`;

                // Chama o fallback do Nominatim
                geocodeAddress(fullAddress, latField, lonField, updateMapAndMarker);

            } else if (!isNaN(newLat) && !isNaN(newLon) && map) {
                // Se houver coordenadas válidas (pela API de CEP ou Nominatim)
                const newLatLng = L.latLng(newLat, newLon);
                marker.setLatLng(newLatLng);
                map.setView(newLatLng);
            }
        }

        // Função PRINCIPAL para obter e aplicar a localização atual
        function getLocationAndSetMap() {
            if ("geolocation" in navigator) {
                // Remove o foco do botão e adiciona feedback visual (opcional)
                $('#' + prefix + 'locate-btn').text('... Localizando').prop('disabled', true);

                navigator.geolocation.getCurrentPosition((position) => {
                    const lat = position.coords.latitude;
                    const lon = position.coords.longitude;

                    // 1. Atualiza os campos do formulário
                    latField.val(lat.toFixed(6)).trigger('change');
                    lonField.val(lon.toFixed(6)).trigger('change');

                    // 2. Chama a função de atualização para mover o mapa e o marcador
                    updateMapAndMarker();

                    // 3. Restaura o botão
                    $('#' + prefix + 'locate-btn').text('📍 Posição Atual').prop('disabled', false);

                }, (error) => {
                    alert('Não foi possível obter a posição atual: ' + error.message);
                    $('#' + prefix + 'locate-btn').text('📍 Posição Atual').prop('disabled', false);
                }, {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 0,
                });
            } else {
                alert('Seu navegador não suporta geolocalização.');
            }
        }

        // Função para criar e adicionar o botão
        function addLocationButton() {
            const LocateControl = L.Control.extend({
                onAdd: function (map) {
                    const button = L.DomUtil.create('button', 'leaflet-bar leaflet-control leaflet-locate-button');
                    button.id = prefix + 'locate-btn';
                    button.innerHTML = '📍 Posição Atual';
                    button.title = 'Usar a posição atual do GPS';

                    // Impede que cliques no botão fechem o popup do Leaflet (se estiver em um)
                    L.DomEvent.disableClickPropagation(button);

                    // Adiciona o evento de clique
                    L.DomEvent.on(button, 'click', getLocationAndSetMap);

                    return button;
                },
                onRemove: function (map) {
                    L.DomEvent.off($('#' + prefix + 'locate-btn')[0], 'click', getLocationAndSetMap);
                }
            });

            map.addControl(new LocateControl({ position: 'topright' }));
        }

        // --- Lógica de Inicialização Principal ---

        if ("geolocation" in navigator && !latField.val()) {

            navigator.geolocation.getCurrentPosition((position) => {
                // SUCESSO DO GPS
                const lat = position.coords.latitude;
                const lon = position.coords.longitude;
                // Preenche os campos de latitude/longitude com a posição do GPS
                latField.val(lat.toFixed(6));
                lonField.val(lon.toFixed(6));
                createMap(lat, lon, 12);
            }, (error) => {
                // FALHA DO GPS
                console.warn(`Geolocation failed: ${error.message}`);
                createMap(0, 0, 5);
            }, {
                enableHighAccuracy: true,
                timeout: 5000,
                maximumAge: 0,
            });

        } else {
            // Inicializa o mapa imediatamente (se já houver dados ou GPS não suportado)
            createMap(0, 0, latField.val() ? 15 : 5);
        }

    }

    $(document).ready(function () {
        $('input[id$="-latitude"]').each(function () {
            const latFieldId = $(this).attr('id');
            const prefix = latFieldId.replace('latitude', '');
            $(this).closest('div.form-row').addClass('map-lat-lon-fields');
            initializeMapSelector(prefix);
        });
    });

})(django.jQuery);