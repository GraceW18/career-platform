const jobs = JSON.parse(document.getElementById('map-jobs').textContent);
const map = L.map('jobs-map').setView([39.8, -98.6], 4);
const locationMessage = document.getElementById('location-message');
const jobMarkers = [];
let userMarker;

const tiles = L.tileLayer('https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png', {
    subdomains: 'abc',
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | HOT style, hosted by <a href="https://www.openstreetmap.fr/">OpenStreetMap France</a>'
}).addTo(map);

tiles.on('tileerror', () => {
    locationMessage.textContent = 'Map tiles could not be loaded. Check your internet connection and refresh.';
});

function popupFor(job) {
    const content = document.createElement('div');
    const title = document.createElement('a');
    title.href = job.url;
    title.textContent = job.title;
    content.appendChild(title);

    const company = document.createElement('div');
    company.textContent = job.company || 'Company not listed';
    content.appendChild(company);

    if (job.distance !== undefined) {
        const distance = document.createElement('div');
        distance.textContent = `${job.distance.toFixed(1)} miles away`;
        content.appendChild(distance);
    }
    return content;
}

jobs.forEach((job) => {
    const latitude = Number(job.latitude);
    const longitude = Number(job.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return;
    if (latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) return;

    const marker = L.marker([latitude, longitude]).addTo(map);
    marker.bindPopup(popupFor(job));
    jobMarkers.push({ job, marker, latitude, longitude });
});

if (jobMarkers.length === 1) {
    map.setView([jobMarkers[0].latitude, jobMarkers[0].longitude], 11);
} else if (jobMarkers.length > 1) {
    map.fitBounds(jobMarkers.map(({ latitude, longitude }) => [latitude, longitude]), { padding: [24, 24] });
}

function milesBetween(lat1, lon1, lat2, lon2) {
    const radians = (degrees) => degrees * Math.PI / 180;
    const dLat = radians(lat2 - lat1);
    const dLon = radians(lon2 - lon1);
    const a = Math.sin(dLat / 2) ** 2
        + Math.cos(radians(lat1)) * Math.cos(radians(lat2)) * Math.sin(dLon / 2) ** 2;
    return 3958.8 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

document.getElementById('find-location').addEventListener('click', () => {
    if (!navigator.geolocation) {
        locationMessage.textContent = 'Location is not available in this browser.';
        return;
    }

    locationMessage.textContent = 'Getting your location…';
    navigator.geolocation.getCurrentPosition((position) => {
        const { latitude, longitude } = position.coords;
        if (userMarker) {
            userMarker.setLatLng([latitude, longitude]);
        } else {
            userMarker = L.circleMarker([latitude, longitude], {
                radius: 8,
                color: '#245f83',
                fillColor: '#4d91b5',
                fillOpacity: 0.9
            }).addTo(map).bindPopup('You are here');
        }
        map.setView([latitude, longitude], 11);

        jobMarkers.forEach(({ job, marker, latitude: jobLat, longitude: jobLon }) => {
            job.distance = milesBetween(latitude, longitude, jobLat, jobLon);
            marker.setPopupContent(popupFor(job));
        });
        locationMessage.textContent = 'Distances are measured in a straight line.';
    }, () => {
        locationMessage.textContent = 'Could not get your location. Check your browser permission and try again.';
    });
});
