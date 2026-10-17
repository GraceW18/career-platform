import { clusterApplicants } from './clusters.js';

const status = document.getElementById('applicant-map-message');
const data = JSON.parse(document.getElementById('applicant-map-data').textContent);
const reset = document.getElementById('show-all-applicants');
const selection = document.getElementById('cluster-selection');
const rows = [...document.querySelectorAll('[data-applicant-id]')];

function showApplicants(ids = null) {
  for (const row of rows) row.hidden = ids !== null && !ids.has(Number(row.dataset.applicantId));
  reset.hidden = ids === null;
  selection.textContent = ids === null ? 'Showing all applicants.' : `Showing ${ids.size} applicant${ids.size === 1 ? '' : 's'} in the selected cluster.`;
}
reset.addEventListener('click', () => showApplicants());

if (!window.L) {
  status.textContent = 'The map could not load. All applicant details remain available below.';
} else {
  const map = L.map('applicant-map').setView([39.8, -98.6], 4);
  const tiles = L.tileLayer('https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png', {
    subdomains: 'abc', maxZoom: 18,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | HOT style, hosted by <a href="https://www.openstreetmap.fr/">OpenStreetMap France</a>',
  }).addTo(map);
  tiles.on('tileerror', () => {
    status.textContent = 'Map tiles could not load. Cluster counts and the applicant list are still available.';
  });
  const markers = L.layerGroup().addTo(map);
  if (data.length) map.fitBounds(data.map((item) => [item.latitude, item.longitude]), { padding: [40, 40], maxZoom: 9 });
  else status.textContent = 'No applicants have a map location for this selection. Candidates can add an approximate location in Edit Profile.';

  function drawClusters() {
    markers.clearLayers();
    const clusters = clusterApplicants(data, (item) => map.project([item.latitude, item.longitude], map.getZoom()));
    for (const cluster of clusters) {
      const count = cluster.members.length;
      const icon = L.divIcon({
        className: 'applicant-cluster', html: `<span>${count}</span>`,
        iconSize: [42, 42], iconAnchor: [21, 21],
      });
      const marker = L.marker([cluster.latitude, cluster.longitude], {
        icon, title: `${count} applicant${count === 1 ? '' : 's'} in this area`,
        alt: `${count} applicant${count === 1 ? '' : 's'} in this area`,
      }).addTo(markers);
      marker.on('click', () => showApplicants(new Set(cluster.members.map((item) => item.id))));
    }
  }
  map.on('zoomend', () => { showApplicants(); drawClusters(); });
  drawClusters();
}
