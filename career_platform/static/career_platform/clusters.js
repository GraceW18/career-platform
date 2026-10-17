export function clusterApplicants(applicants, project, cellSize = 64) {
  const cells = new Map();
  for (const applicant of applicants) {
    const point = project(applicant);
    const key = `${Math.floor(point.x / cellSize)}:${Math.floor(point.y / cellSize)}`;
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push(applicant);
  }
  return [...cells.values()].map((members) => ({
    members,
    latitude: members.reduce((sum, item) => sum + item.latitude, 0) / members.length,
    longitude: members.reduce((sum, item) => sum + item.longitude, 0) / members.length,
  }));
}
