import { defineConfig } from "@playwright/test";

const FRONTEND_PORT = Number(process.env.E2E_FRONTEND_PORT ?? 3100);
const BACKEND_PORT = Number(process.env.E2E_BACKEND_PORT ?? 4100);
const FRONTEND_ORIGIN = process.env.E2E_FRONTEND_ORIGIN ?? `http://127.0.0.1:${FRONTEND_PORT}`;
const BACKEND_ORIGIN = process.env.E2E_BACKEND_ORIGIN ?? `http://127.0.0.1:${BACKEND_PORT}`;
const CHROMIUM_EXECUTABLE_PATH = process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ?? process.env.CHROMIUM_BIN ?? '';

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  retries: 0,
  timeout: 90_000,
  use: {
    baseURL: FRONTEND_ORIGIN,
    trace: "on-first-retry",
    launchOptions: CHROMIUM_EXECUTABLE_PATH ? { executablePath: CHROMIUM_EXECUTABLE_PATH } : undefined,
  },
  webServer: {
    command: "node tests/support/e2e-server.mjs",
    url: FRONTEND_ORIGIN,
    reuseExistingServer: !process.env.CI,
    timeout: 300_000,
    env: {
      APP_ENV: "test",
      E2E_FRONTEND_PORT: String(FRONTEND_PORT),
      E2E_BACKEND_PORT: String(BACKEND_PORT),
      E2E_FRONTEND_ORIGIN: FRONTEND_ORIGIN,
      E2E_BACKEND_ORIGIN: BACKEND_ORIGIN,
      NEXT_PUBLIC_API_BASE_URL: BACKEND_ORIGIN,
      API_BASE_URL_INTERNAL: BACKEND_ORIGIN,
      NEXT_PUBLIC_APP_SESSION_COOKIE_NAME: "brvm_session",
    },
  },
});
