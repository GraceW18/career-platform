(function () {
    if (!window.L) {
        const status = document.getElementById('location-status');
        if (status) status.textContent = 'The map could not load. You can still enter or clear latitude and longitude manually.';
        return;
    }
    const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
    const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>';
    const RECRUITER_TILE_URL = 'https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png';
    const RECRUITER_ATTRIBUTION =
        `${ATTRIBUTION} | HOT style, hosted by <a href="https://www.openstreetmap.fr/">OpenStreetMap France</a>`;

    function makeMap(element, center, zoom, options, tileUrl = TILE_URL, attribution = ATTRIBUTION) {
        const map = L.map(element, options).setView(center, zoom);
    const tiles = L.tileLayer(tileUrl, {
        subdomains: 'abc',
            maxZoom: 19,
            attribution,
        }).addTo(map);
        tiles.on('tileerror', () => {
            const status = element.id === 'location-picker'
                ? document.getElementById('location-status')
                : null;
            if (status) {
                status.textContent = 'Map tiles could not be loaded. You can still click the map to place a pin; check your connection and try again.';
            }
        });
        return map;
    }

    const picker = document.getElementById('location-picker');
    if (picker) {
        const latInput = document.getElementById('id_latitude');
        const lngInput = document.getElementById('id_longitude');
        const status = document.getElementById('location-status');
        const clearButton = document.getElementById('clear-pin');
        const map = makeMap(picker, [39.8, -98.6], 4, {}, RECRUITER_TILE_URL, RECRUITER_ATTRIBUTION);
        let marker = null;

        function setPin(lat, lng) {
            latInput.value = lat.toFixed(6);
            lngInput.value = lng.toFixed(6);

            if (marker) {
                marker.setLatLng([lat, lng]);
            } else {
                marker = L.marker([lat, lng], { draggable: true }).addTo(map);
                marker.on('dragend', (event) => {
                    const point = event.target.getLatLng();
                    setPin(point.lat, point.lng);
                });
            }

            status.textContent = `Pin set at ${lat.toFixed(4)}, ${lng.toFixed(4)}. Drag it to adjust.`;
        }

        function clearPin() {
            latInput.value = '';
            lngInput.value = '';
            if (marker) {
                map.removeLayer(marker);
                marker = null;
            }
            status.textContent = 'No pin set. Click the map to place one.';
        }

        map.on('click', (event) => setPin(event.latlng.lat, event.latlng.lng));
        clearButton.addEventListener('click', clearPin);

        const lat = parseFloat(latInput.value);
        const lng = parseFloat(lngInput.value);
        if (Number.isFinite(lat) && Number.isFinite(lng)) {
            setPin(lat, lng);
            map.setView([lat, lng], 13);
        } else {
            status.textContent = 'No pin set. Click the map to place one.';
        }
    }

    const display = document.getElementById('location-display');
    if (display) {
        const lat = parseFloat(display.dataset.lat);
        const lng = parseFloat(display.dataset.lng);
        if (Number.isFinite(lat) && Number.isFinite(lng)) {
            const map = makeMap(display, [lat, lng], 14, { scrollWheelZoom: false });
            L.marker([lat, lng]).addTo(map);
        }
    }
})();
