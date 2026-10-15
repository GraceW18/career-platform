import { defineConfig } from "@playwright/test";

const python = process.platform === "win32"
  ? ".\\venv\\Scripts\\python.exe"
  : ".venv/bin/python";

export default defineConfig({
  testDir: "./tests/browser",
  use: { baseURL: "http://127.0.0.1:8011", trace: "retain-on-failure" },
  webServer: {
    command: `${python} tests/serve_browser_fixture.py`,
    url: "http://127.0.0.1:8011/jobs/",
    reuseExistingServer: false,
  },
});
