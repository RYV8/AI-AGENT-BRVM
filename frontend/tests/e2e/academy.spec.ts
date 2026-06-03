import { expect, test, type BrowserContext } from "@playwright/test";

const FRONTEND_ORIGIN = process.env.E2E_FRONTEND_ORIGIN ?? "http://127.0.0.1:3100";
const BACKEND_ORIGIN = process.env.E2E_BACKEND_ORIGIN ?? "http://127.0.0.1:4100";

async function addSessionCookie(context: BrowserContext, value: string) {
  await context.addCookies([
    {
      name: "brvm_session",
      value,
      url: FRONTEND_ORIGIN,
    },
  ]);
}

async function resetAcademyMock(page: import("@playwright/test").Page) {
  await page.request.post(`${BACKEND_ORIGIN}/api/v1/app/academy/debug/reset`);
}

test("public academy page presents course covers by level", async ({ page }) => {
  await page.goto("/academie", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("img", { name: "Parcours Debutant" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Parcours Intermediaire" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Parcours Expert" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Fondations BRVM" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Lecture financiere BRVM" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Valorisation avancee" })).toBeVisible();
});

test("academy dashboard shows cover images across the three levels", async ({ page, context }) => {
  await resetAcademyMock(page);
  await addSessionCookie(context, "session-standard");

  await page.goto("/app/academie", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("img", { name: "Parcours Debutant" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Parcours Intermediaire" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Parcours Expert" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Fondations BRVM" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Lecture financiere BRVM" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Valorisation avancee" })).toBeVisible();
});

test("academy course pages expose validation resources", async ({ page, context }) => {
  await resetAcademyMock(page);
  await addSessionCookie(context, "session-standard");

  await page.goto("/app/academie/fondations-brvm", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("img", { name: "Fondations BRVM" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Support PDF pilote/ })).toHaveAttribute(
    "href",
    "/academy/support-pdfs/pilote/fondations-brvm-v7.pdf",
  );
  await expect(page.getByText("Tests et validation")).toBeVisible();
  await expect(page.getByText("Quiz final debutant")).toBeVisible();
  await expect(page.getByText("Simulation du premier achat complet")).toBeVisible();
});

test("academy support pages render the document content", async ({ page, context }) => {
  await resetAcademyMock(page);
  await addSessionCookie(context, "session-standard");

  await page.goto("/app/academie/supports/fiche-memoire-brvm", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("heading", { name: "Fiche memoire BRVM" })).toBeVisible();
  await expect(page.getByText("Support interne")).toBeVisible();
  await expect(page.getByText("Objectif")).toBeVisible();
  await expect(page.getByText("A retenir")).toBeVisible();
});

test("academy lesson actions update progression and resume state", async ({ page, context }) => {
  await resetAcademyMock(page);
  await addSessionCookie(context, "session-standard");

  await page.goto("/app/academie/fondations-brvm/ecosysteme-brvm", { waitUntil: "domcontentloaded" });
  await page.waitForLoadState("networkidle");

  await expect(page.getByRole("img", { name: "L'ecosysteme BRVM" })).toBeVisible();
  await page.locator('form').first().evaluate((form) => {
    if (form instanceof HTMLFormElement) {
      form.requestSubmit();
    }
  });
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("listitem").filter({ hasText: "L'ecosysteme BRVM" })).toContainText("25% complete");
  await page.locator('form').nth(1).evaluate((form) => {
    if (form instanceof HTMLFormElement) {
      form.requestSubmit();
    }
  });
  await page.waitForLoadState("networkidle");
  await expect(page.getByRole("button", { name: "Lecon terminee" })).toBeVisible();

  await page.goto("/app/academie", { waitUntil: "domcontentloaded" });
  await expect(page.getByRole("link", { name: "Reprendre la lecon" })).toHaveAttribute(
    "href",
    "/app/academie/fondations-brvm/lire-une-cotation",
  );
});
