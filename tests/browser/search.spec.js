import { test, expect } from "@playwright/test";
test("combined search, reset, and map share query", async ({ page }) => {
  await page.goto("/jobs/");
  await page.getByLabel("Job title", { exact: false }).fill("Nearby");
  await page.getByLabel("Skills", { exact: false }).fill("python, react");
  await page.getByLabel("Location", { exact: false }).fill("atlanta");
  await page
    .getByLabel("Minimum annual salary (USD)", { exact: false })
    .fill("95000");
  await page
    .getByLabel("Maximum annual salary (USD)", { exact: false })
    .fill("115000");
  await page.getByLabel("Work mode").selectOption("remote");
  await page.getByLabel("Visa sponsorship").selectOption("yes");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page.getByRole("status")).toHaveText("1 matching role");
  await page.getByRole("link", { name: "View jobs on a map" }).click();
  await expect(page.getByLabel("Job title", { exact: false })).toHaveValue(
    "Nearby",
  );
  await expect(page.locator("[data-job-id]")).toHaveCount(1);
  await page.getByLabel("Job title", { exact: false }).fill("Nothing");
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page.locator("[data-job-id]")).toHaveCount(0);
  await page.getByRole("link", { name: "Reset search filters" }).click();
  await expect(page.locator("[data-job-id]")).toHaveCount(2);
});
test("radius synchronizes circle, pins and list and persists across reload", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 33.77, longitude: -84.39 });
  await page.goto("/jobs/map/");
  await page.getByLabel("Preferred radius").selectOption("10");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#map-count")).toHaveText(
    "1 mapped role within 10 miles",
  );
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(1);
  await expect(page.locator(".leaflet-marker-icon")).toHaveCount(1);
  await expect(page.locator(".leaflet-overlay-pane path")).toHaveCount(2);

  await page.reload();
  await expect(page.getByLabel("Preferred radius")).toHaveValue("10");

  await expect(page.locator("#map-count")).toHaveText(
    "1 mapped role within 10 miles",
  );
  await page.getByRole("button", { name: "Apply filters" }).click();
  await expect(page.locator("#map-count")).toHaveText(
    "1 mapped role within 10 miles",
  );
  await page.getByLabel("Preferred radius").selectOption("100");
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
  await context.setGeolocation({ latitude: 0, longitude: 0 });
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#radius-empty")).toBeVisible();
  await page.getByRole("button", { name: "Reset radius" }).click();
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
  await expect(page.locator(".leaflet-marker-icon")).toHaveCount(2);
});
test("permission denial preserves unfiltered list and reports inactive radius", async ({
  page,
  context,
}) => {
  await context.clearPermissions();
  await page.goto("/jobs/map/");
  await page.getByLabel("Preferred radius").selectOption("10");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#location-message")).toContainText("denied");
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
});
test("mobile layout stays within viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/jobs/map/");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("unavailable session storage does not break radius filtering", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 33.77, longitude: -84.39 });
  await page.addInitScript(() => {
    Storage.prototype.getItem = () => {
      throw new DOMException("Unavailable", "SecurityError");
    };
    Storage.prototype.setItem = () => {
      throw new DOMException("Unavailable", "SecurityError");
    };
  });
  await page.goto("/jobs/map/");
  await page.getByLabel("Preferred radius").selectOption("10");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#map-count")).toHaveText(
    "1 mapped role within 10 miles",
  );
});

test("Leaflet outage keeps the server-rendered list usable", async ({
  page,
}) => {
  await page.route("**/leaflet.js", (route) => route.abort());
  await page.goto("/jobs/map/");
  await expect(page.locator("#location-message")).toContainText(
    "map library could not load",
  );
  await expect(
    page.getByRole("button", { name: "Use my location" }),
  ).toBeDisabled();
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
});

test("location errors preserve current results and allow retry", async ({
  page,
}) => {
  await page.addInitScript(() => {
    navigator.geolocation.getCurrentPosition = (_success, failure) =>
      failure({ code: 3 });
  });
  await page.goto("/jobs/map/");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#location-message")).toContainText(
    "Could not get your location",
  );
  await expect(
    page.getByRole("button", { name: "Use my location" }),
  ).toBeEnabled();
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
});

test("invalid browser coordinates never hide results or crash the map", async ({
  page,
}) => {
  await page.addInitScript(() => {
    navigator.geolocation.getCurrentPosition = (success) =>
      success({ coords: { latitude: NaN, longitude: 0 } });
  });
  await page.goto("/jobs/map/");
  await page.getByLabel("Preferred radius").selectOption("10");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#location-message")).toContainText(
    "invalid location",
  );
  await expect(page.locator("[data-job-id]:visible")).toHaveCount(2);
});

test("tile errors do not replace location feedback or stop filtering", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 33.77, longitude: -84.39 });
  await page.route(/tile\.openstreetmap\.fr\/hot\//, (route) => route.abort());
  await page.goto("/jobs/map/");
  await expect(page.locator("#map-message")).toContainText(
    "Map tiles could not be loaded",
  );
  await page.getByLabel("Preferred radius").selectOption("10");
  await page.getByRole("button", { name: "Use my location" }).click();
  await expect(page.locator("#map-count")).toHaveText(
    "1 mapped role within 10 miles",
  );
  await expect(page.locator("#location-message")).toContainText(
    "Distances are measured",
  );
  await expect(page.locator("#map-message")).toContainText(
    "Map tiles could not be loaded",
  );
});
