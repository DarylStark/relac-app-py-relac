const mapElement = document.getElementById('work-locations-map');
const mapDataElement = document.getElementById('work-locations-map-data');
const mapCard = mapElement?.closest('.locations-map-card');

if (mapElement && mapDataElement && mapCard) {
    const locations = JSON.parse(mapDataElement.textContent);
    const map = L.map(mapElement);
    const markersById = new Map();
    const markers = locations.map((location) => {
        const marker = L.marker([
            location.latitude,
            location.longitude,
        ]).addTo(map);
        const popupContent = document.createElement('div');
        const name = document.createElement('strong');
        name.textContent = location.name;
        popupContent.append(name);

        if (location.description) {
            const description = document.createElement('p');
            description.textContent = location.description;
            popupContent.append(description);
        }

        marker.bindPopup(popupContent);
        markersById.set(location.id, marker);
        return marker;
    });

    const bounds = L.latLngBounds(markers.map((marker) => marker.getLatLng()));
    if (markers.length === 1) {
        map.setView(markers[0].getLatLng(), 10);
    } else {
        map.fitBounds(bounds, {padding: [20, 20], maxZoom: 12});
    }

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19,
    }).addTo(map);

    const locationsTable = document.getElementById(
        'literary-analysis-locations-table',
    );
    locationsTable?.addEventListener('click', (event) => {
        if (
            event.button !== 0 ||
            event.ctrlKey ||
            event.metaKey ||
            event.shiftKey ||
            event.altKey ||
            !(event.target instanceof Element)
        ) {
            return;
        }

        const button = event.target.closest('button[data-map-location-id]');
        if (!button || !locationsTable.contains(button)) {
            return;
        }

        const marker = markersById.get(button.dataset.mapLocationId);
        if (marker) {
            map.flyTo(marker.getLatLng(), Math.max(map.getZoom(), 10));
            marker.openPopup();
        }
    });

    const resizeObserver = new ResizeObserver(() => map.invalidateSize());
    resizeObserver.observe(mapElement);

    const fullscreenButton = mapCard.querySelector(
        '.locations-map-fullscreen',
    );
    const status = mapCard.querySelector('.locations-map-status');

    if (fullscreenButton && status) {
        if (!mapCard.requestFullscreen || !document.exitFullscreen) {
            fullscreenButton.hidden = true;
        } else {
            fullscreenButton.addEventListener('click', () => {
                const fullscreenChange =
                    document.fullscreenElement === mapCard
                        ? document.exitFullscreen()
                        : mapCard.requestFullscreen();

                fullscreenChange.catch(() => {
                    status.textContent = 'Could not change full-screen mode.';
                });
            });

            document.addEventListener('fullscreenchange', () => {
                fullscreenButton.textContent =
                    document.fullscreenElement === mapCard
                        ? 'Exit full screen'
                        : 'View full screen';
                map.invalidateSize();
            });
        }
    }
}
