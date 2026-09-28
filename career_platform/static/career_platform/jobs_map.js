import {
  milesBetween,
  withinRadius,
  parseRadius,
  MILES_TO_METERS,
  validCoordinates,
} from "./geo.js";
if (!window.L) {
  document.getElementById("location-message").textContent =
    "The map library could not load. You can still browse matching jobs below; refresh to retry.";
  for (const id of ["find-location", "commute-radius", "reset-radius"])
    document.getElementById(id).disabled = true;
} else {
  const jobs = JSON.parse(document.getElementById("map-jobs").textContent);
  const map = L.map("jobs-map").setView([39.8, -98.6], 4);
  const locationMessage = document.getElementById("location-message");
  const jobMarkers = [];
  let userMarker;

  const tiles = L.tileLayer(
    "https://{s}.tile.openstreetmap.fr/hot/{z}/{x}/{y}.png",
    {
      subdomains: "abc",
      maxZoom: 19,
      attribution:
        '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> | HOT style, hosted by <a href="https://www.openstreetmap.fr/">OpenStreetMap France</a>',
    },
  ).addTo(map);

  tiles.on("tileerror", () => {
    document.getElementById("map-message").textContent =
      "Map tiles could not be loaded. Pins, distances, and the list still work; refresh to retry the background map.";
  });

  function popupFor(job) {
    const content = document.createElement("div");
    const title = document.createElement("a");
    title.href = job.url;
    title.textContent = job.title;
    content.appendChild(title);

    const company = document.createElement("div");
    company.textContent = job.company || "Company not listed";
    content.appendChild(company);
    const location = document.createElement("div");
    location.textContent = job.location || "Location not listed";
    content.appendChild(location);

    if (job.distance !== undefined) {
      const distance = document.createElement("div");
      distance.textContent = `${job.distance.toFixed(1)} miles away`;
      content.appendChild(distance);
    }
    return content;
  }

  jobs.forEach((job) => {
    const latitude = Number(job.latitude);
    const longitude = Number(job.longitude);
    if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) return;
    if (latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180)
      return;

    const marker = L.marker([latitude, longitude]).addTo(map);
    marker.bindPopup(popupFor(job));
    jobMarkers.push({ job, marker, latitude, longitude });
  });

  if (jobMarkers.length === 1) {
    map.setView([jobMarkers[0].latitude, jobMarkers[0].longitude], 11);
  } else if (jobMarkers.length > 1) {
    map.fitBounds(
      jobMarkers.map(({ latitude, longitude }) => [latitude, longitude]),
      { padding: [24, 24] },
    );
  }

  const radiusSelect = document.getElementById("commute-radius");
  const radiusKey = "career-platform.commute-radius";
  const count = document.getElementById("map-count");
  const empty = document.getElementById("radius-empty");
  let origin = null;
  let boundary = null;
  try {
    radiusSelect.value = String(
      parseRadius(sessionStorage.getItem(radiusKey)) ?? "",
    );
  } catch {
    /* Storage can be unavailable in privacy-restricted browsers. */
  }
  const rows = new Map(
    [...document.querySelectorAll("[data-job-id]")].map((row) => [
      Number(row.dataset.jobId),
      row,
    ]),
  );

  function refreshResults(fit = false) {
    const radius = parseRadius(radiusSelect.value);
    let visibleCount = 0;
    if (boundary) {
      map.removeLayer(boundary);
      boundary = null;
    }
    if (origin && radius !== null) {
      boundary = L.circle(origin, {
        radius: radius * MILES_TO_METERS,
        color: "#245f83",
        fillOpacity: 0.08,
      }).addTo(map);
      if (fit) map.fitBounds(boundary.getBounds(), { padding: [24, 24] });
    }
    jobMarkers.forEach(({ job, marker, latitude, longitude }) => {
      job.distance = origin
        ? milesBetween(...origin, latitude, longitude)
        : undefined;
      const visible = !origin || withinRadius(job.distance, radius);
      if (visible) {
        marker.addTo(map);
        visibleCount++;
      } else {
        map.removeLayer(marker);
      }
      marker.setPopupContent(popupFor(job));
      const row = rows.get(job.id);
      if (row) {
        row.hidden = !visible;
        row.querySelector("[data-distance]").textContent =
          job.distance === undefined
            ? ""
            : `${job.distance.toFixed(1)} miles away`;
      }
    });
    count.textContent = `${visibleCount} mapped role${visibleCount === 1 ? "" : "s"}${origin && radius !== null ? ` within ${radius} miles` : ""}`;
    empty.hidden = visibleCount !== 0 || jobs.length === 0;
    if (!origin && radius !== null)
      locationMessage.textContent =
        "Radius selected. Select Use my location to apply it; all mapped matches are currently shown.";
  }
  function changeRadius() {
    try {
      sessionStorage.setItem(radiusKey, radiusSelect.value);
    } catch {
      /* Filtering works without persistence. */
    }
    if (origin)
      locationMessage.textContent =
        "Distances are measured in a straight line. Your location stays in this page.";
    else
      locationMessage.textContent =
        "Select Use my location to measure distances.";
    refreshResults(true);
  }
  radiusSelect.addEventListener("change", changeRadius);
  document.getElementById("reset-radius").addEventListener("click", () => {
    radiusSelect.value = "";
    changeRadius();
  });
  refreshResults();

  const locate = document.getElementById("find-location");
  function locateUser() {
    if (locate.disabled) return;
    if (!navigator.geolocation) {
      locationMessage.textContent =
        "Location is not available in this browser.";
      return;
    }
    locate.disabled = true;
    locationMessage.textContent = "Getting your location…";
    navigator.geolocation.getCurrentPosition(
      (position) => {
        locate.disabled = false;
        const { latitude, longitude } = position.coords;
        if (!validCoordinates(latitude, longitude)) {
          locationMessage.textContent =
            "The browser returned an invalid location. Try again; the current results have not changed.";
          return;
        }
        origin = [latitude, longitude];
        if (userMarker) userMarker.setLatLng(origin);
        else
          userMarker = L.circleMarker(origin, {
            radius: 8,
            color: "#245f83",
            fillOpacity: 0.9,
          })
            .addTo(map)
            .bindPopup("You are here");
        map.setView(origin, 11);
        locationMessage.textContent =
          "Distances are measured in a straight line. Your location stays in this page.";
        refreshResults(true);
      },
      (error) => {
        locate.disabled = false;
        locationMessage.textContent =
          error.code === 1
            ? "Location permission was denied. Allow location in your browser and try again. The radius has not been updated."
            : "Could not get your location. Try again; the current results have not changed.";
      },
      { timeout: 10000, maximumAge: 0 },
    );
  }
  locate.addEventListener("click", locateUser);

  // Restore an active preference without storing coordinates or prompting again.
  // Browsers without the Permissions API keep the explicit button fallback.
  if (parseRadius(radiusSelect.value) !== null && navigator.permissions) {
    navigator.permissions
      .query({ name: "geolocation" })
      .then((permission) => {
        if (
          permission.state === "granted" &&
          !origin &&
          parseRadius(radiusSelect.value) !== null
        )
          locateUser();
      })
      .catch(() => {
        /* An unsupported permission query must not break manual location. */
      });
  }
}
