import { expect, test, type BrowserContext } from "@playwright/test";

const FRONTEND_ORIGIN = process.env.E2E_FRONTEND_ORIGIN ?? "http://127.0.0.1:3100";

async function addSessionCookie(context: BrowserContext, value: string) {
  await context.addCookies([
    {
      name: "brvm_session",
      value,
      url: FRONTEND_ORIGIN,
    },
  ]);
}

test("signup opens the app with the discovery plan", async ({ page }) => {
  await page.goto("/inscription", { waitUntil: "domcontentloaded" });
  await page.getByLabel("Nom complet").fill("Awa Diop");
  await page.getByLabel("E-mail").fill("awa@example.com");
  await page.getByLabel("Mot de passe").fill("password123");
  await page.getByRole("button", { name: "Creer mon compte" }).click();

  await expect(page).toHaveURL(/\/app$/);
  await expect(page.getByText("Parle-moi de Sonatel sur 10 ans", { exact: true })).toBeVisible();
});

test("login errors are shown in clear French", async ({ page }) => {
  await page.goto("/connexion", { waitUntil: "domcontentloaded" });
  await page.getByLabel("E-mail").fill("awa@example.com");
  await page.getByLabel("Mot de passe").fill("wrongpassword");
  await page.getByRole("button", { name: "Se connecter" }).click();

  await expect(page.getByText("E-mail ou mot de passe incorrect.")).toBeVisible();
});

test("protected comparer route redirects unauthenticated users", async ({ page }) => {
  await page.goto("/app/comparer", { waitUntil: "domcontentloaded" });

  await expect(page).toHaveURL(/\/connexion\?next=.*reason=auth_required/);
});

test("standard plan is redirected to the denied page for comparer", async ({ page }) => {
  await page.goto("/connexion", { waitUntil: "domcontentloaded" });
  await page.getByLabel("E-mail").fill("awa@example.com");
  await page.getByLabel("Mot de passe").fill("password123");
  await page.getByRole("button", { name: "Se connecter" }).click();

  await expect(page).toHaveURL(/\/app$/);

  await page.goto("/app/comparer", { waitUntil: "domcontentloaded" });
  await expect(page).toHaveURL(/\/app\/acces-refuse\?resource=app\.compare/);
  await expect(page.getByRole("heading", { name: "Comparateur reserve au plan Investisseur" })).toBeVisible();
  await expect(page.getByText("Le comparateur 4 valeurs est active a partir du plan Investisseur.")).toBeVisible();
});

test("investisseur plan sees pricing and comparer access", async ({ page, context }: { page: import("@playwright/test").Page; context: import("@playwright/test").BrowserContext }) => {
  await addSessionCookie(context, "session-investisseur");

  await page.goto("/tarifs", { waitUntil: "domcontentloaded" });
  await expect(page.getByText("Plan actuel: Investisseur")).toBeVisible();
  await expect(page.getByText("Comparateur de 4 valeurs", { exact: true })).toBeVisible();
  await expect(page.getByText("Les aperçus audio et vidéo visibles ailleurs restent des démonstrations.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Gérer mon abonnement" })).toBeVisible();

  await page.goto("/app/comparer", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("heading", { name: "Comparateur" })).toBeVisible();
  await expect(page.getByRole("table")).toBeVisible();
});

test("admin session can open academy administration", async ({ page, context }: { page: import("@playwright/test").Page; context: import("@playwright/test").BrowserContext }) => {
  await addSessionCookie(context, "session-admin");

  await page.goto("/app/admin/academie", { waitUntil: "domcontentloaded" });

  await expect(page).toHaveURL(/\/app\/admin\/academie/);
  await expect(page.getByRole("heading", { name: "Piloter les parcours de formation" })).toBeVisible();
  await expect(page.getByText("Administration academie")).toBeVisible();
});

test("academy support pages render internal documents", async ({ page, context }: { page: import("@playwright/test").Page; context: import("@playwright/test").BrowserContext }) => {
  await addSessionCookie(context, "session-standard");

  await page.goto("/app/academie/supports/glossaire-brvm-simple?title=Glossaire%20BRVM%20simple&description=Definitions%20claires", {
    waitUntil: "domcontentloaded",
  });

  await expect(page).toHaveURL(/\/app\/academie\/supports\/glossaire-brvm-simple/);
  await expect(page.getByRole("heading", { name: "Glossaire BRVM simple" })).toBeVisible();
  await expect(page.getByText("Document interne de l'academie.")).toBeVisible();
});
