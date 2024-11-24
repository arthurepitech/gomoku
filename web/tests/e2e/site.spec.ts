import { expect, test } from "@playwright/test";

test.describe("Gomoku AI web showcase", () => {
  test("loads subject link, initializes WASM engine, and responds to a move", async ({ page }) => {
    await page.goto("/");

    await expect(page.locator(".project-card")).toBeVisible();
    await expect(page.locator(".metrics")).toBeVisible();

    const subjectLink = page.locator("a.subject-link");
    await expect(subjectLink).toHaveAttribute(
      "href",
      "https://github.com/Studio-17/Epitech-Subjects/blob/main/Semester-5/B-AIA-500/Gomoku/Gomoku/B-AIA-500_Gomoku.pdf",
    );

    const status = page.locator("#game-status");
    await expect(status).toContainText("Black to move", { timeout: 10_000 });

    // Click board center (auto-scrolls into view) to play Black, then wait for WASM engine reply.
    const canvas = page.locator("#goban-canvas");
    await canvas.scrollIntoViewIfNeeded();
    await canvas.click();

    await expect(status).toContainText("Move 3", { timeout: 10_000 });
    await expect(page.locator("#metric-depth")).not.toHaveText("—");
  });

  test("loads a tactical puzzle and solves it with the WASM engine", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#game-status")).toContainText("Black to move", { timeout: 10_000 });

    await page.locator('[data-puzzle-id="vcf-mate-in-5"]').click();
    await expect(page.locator("#game-status")).toContainText("Forced VCF Mate in 5");

    await page.locator("#btn-ai-solve").click();
    await expect(page.locator("#puzzle-banner")).toContainText("(10,10)", { timeout: 10_000 });
  });

  test("executes raw Piskvork protocol commands in the wire console", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#protocol-log")).toContainText('name="pbrain-gomoku-ai"', {
      timeout: 10_000,
    });

    await page.locator("#protocol-input").fill("START 20");
    await page.locator('#protocol-form button[type="submit"]').click();
    await expect(page.locator("#protocol-log")).toContainText("OK");
  });

  test("serves the third-party software page cleanly", async ({ page }) => {
    await page.goto("/third-party.html");
    await expect(page.locator("h1")).toContainText("Third-party software");
    await expect(page.locator(".legal__list")).toContainText("Emscripten");
  });
});
