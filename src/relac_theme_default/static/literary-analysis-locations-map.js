const mapElement = document.getElementById('work-locations-map');
const mapDataElement = document.getElementById('work-locations-map-data');

if (mapElement && mapDataElement) {
    const locations = JSON.parse(mapDataElement.textContent);
    const map = L.map(mapElement);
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
}
