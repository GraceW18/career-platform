export const MILES_TO_METERS = 1609.344;
export function milesBetween(lat1, lon1, lat2, lon2) {
  const radians = (degrees) => (degrees * Math.PI) / 180;
  const a =
    Math.sin(radians(lat2 - lat1) / 2) ** 2 +
    Math.cos(radians(lat1)) *
      Math.cos(radians(lat2)) *
      Math.sin(radians(lon2 - lon1) / 2) ** 2;
  const bounded = Math.max(0, Math.min(1, a));
  return 3958.8 * 2 * Math.atan2(Math.sqrt(bounded), Math.sqrt(1 - bounded));
}
export function withinRadius(distance, radius) {
  return radius === null || distance <= radius;
}
export function parseRadius(value) {
  return ["5", "10", "25", "50", "100"].includes(value) ? Number(value) : null;
}

export function validCoordinates(latitude, longitude) {
  return (
    Number.isFinite(latitude) &&
    Number.isFinite(longitude) &&
    latitude >= -90 &&
    latitude <= 90 &&
    longitude >= -180 &&
    longitude <= 180
  );
}
