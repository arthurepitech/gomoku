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

  test("drives custom dropdowns, switches, and free-play Suggest move button", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("#game-status")).toContainText("Black to move", { timeout: 10_000 });

    // Custom dropdown (zero native <select>)
    await expect(page.locator("select")).toHaveCount(0);
    await expect(page.locator('input[type="checkbox"]')).toHaveCount(0);

    const timeTrigger = page.locator("#time-select");
    await timeTrigger.click();
    await page.locator('#time-select-listbox [data-value="150"]').click();
    await expect(timeTrigger).toContainText("Instant");
    await expect(page.locator("#protocol-log")).toContainText("INFO timeout_turn 150");

    // Custom switch
    const heatSwitch = page.locator("#toggle-heat");
    await expect(heatSwitch).toHaveAttribute("aria-checked", "false");
    await heatSwitch.click();
    await expect(heatSwitch).toHaveAttribute("aria-checked", "true");

    // Free-play Suggest move button actually computes & plays a move + triggers AI reply
    const solveBtn = page.locator("#btn-ai-solve");
    await expect(solveBtn).toHaveText("Suggest move");
    await solveBtn.click();
    await expect(page.locator("#game-status")).toContainText("Move 3", { timeout: 10_000 });
  });

  test("serves the third-party software page cleanly", async ({ page }) => {
    await page.goto("/third-party.html");
    await expect(page.locator("h1")).toContainText("Third-party software");
    await expect(page.locator(".legal__list")).toContainText("Emscripten");
  });
});
