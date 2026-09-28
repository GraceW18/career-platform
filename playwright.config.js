import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests/browser",
  use: { baseURL: "http://127.0.0.1:8011", trace: "retain-on-failure" },
  webServer: {
    command: ".venv/bin/python tests/serve_browser_fixture.py",
    url: "http://127.0.0.1:8011/jobs/",
    reuseExistingServer: false,
  },
});
