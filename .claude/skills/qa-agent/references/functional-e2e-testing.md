# Functional & End-to-End Testing — driving the whole system like a user

E2E tests exercise the integration of everything — UI, API, DB, auth — the way a real user does.
They catch bugs no lower level can. They are also the slowest and flakiest tests you own, so the
discipline is: **cover only the critical journeys, and make each one rock-solid.** Read
`references/test-strategy.md` on why the pyramid keeps these few.

## Which journeys get an E2E test

The handful that, if broken, mean the product is broken: **signup, login/logout, the core value
action, checkout/payment, and any irreversible operation.** Everything else is better covered by
faster unit/integration/API tests. If you're writing an E2E test for a pure calculation or a
validation message, push it down a level.

Also distinguish **functional testing** (does feature X do what the spec says, from the user's
side — can be at the API or UI level) from **E2E** (a full journey across features). A functional
suite for a feature enumerates its cases (happy, boundary, error — see the strategy reference's
case-derivation list) and drives them through the real interface; an E2E test strings features
into a journey.

## Playwright — the modern default

Fast, reliable auto-waiting, real multi-browser (Chromium/Firefox/WebKit), great debugging
(trace viewer, `--ui` mode). Prefer it for new suites.

```ts
import { test, expect } from "@playwright/test";

test("user can complete checkout", async ({ page }) => {
  await page.goto("/products/widget");
  await page.getByRole("button", { name: /add to cart/i }).click();
  await page.getByRole("link", { name: /cart/i }).click();
  await page.getByRole("button", { name: /checkout/i }).click();
  await page.getByLabel("Card number").fill("4242424242424242");
  await page.getByRole("button", { name: /pay/i }).click();
  await expect(page.getByText(/order confirmed/i)).toBeVisible();
});
```

## Resilient selectors — the #1 cause of E2E flakiness is bad selectors

Selectors coupled to structure or styling break on every UI tweak. Priority order:

1. **Role + accessible name** — `getByRole("button", { name: "Submit" })`. Mirrors how a user (and
   a screen reader) finds things; survives restyling; doubles as an accessibility check.
2. **Label / placeholder / text** — `getByLabel`, `getByText`. Stable and readable.
3. **`data-testid`** — an explicit test hook the frontend adds (`data-testid="checkout-btn"`).
   Use when semantic queries don't uniquely identify an element. **Ask the frontend agent to add
   these** rather than reaching for brittle selectors.
4. **CSS/XPath structure** — last resort. `div > .btn:nth-child(3)` is a flake waiting to happen.

Never select by auto-generated class names (`.css-1a2b3c`), DOM position, or text that changes
with i18n/state.

## Killing flakiness (the whole game at this level)

- **Never use fixed `sleep()`/`waitForTimeout`.** Wait on *conditions*: element visible, network
  idle, response received, text present. Playwright auto-waits for actionability; Cypress
  auto-retries assertions. Fixed sleeps are simultaneously too short (flake) and too long (slow).
- **Assert on state, not timing.** `await expect(locator).toBeVisible()` retries until true or
  times out — that's the pattern. `expect(await locator.isVisible()).toBe(true)` checks once and
  flakes.
- **Isolate every test.** Fresh state per test: a clean/seeded user, cleared storage, a known
  starting URL. Tests that depend on order or on data left by a previous test will flake. Create
  the test's data via API/seed in setup, not by clicking through a prior journey.
- **Handle auth once, reuse it.** Log in programmatically (via API) and save the session
  (`storageState` in Playwright), then start each test already authenticated — logging in through
  the UI in every test is slow and a flake source. Keep *one* test that covers the real login UI.
- **Control the backend variability.** For deterministic E2E, point at a seeded test environment;
  for pure frontend E2E, mock the API (`page.route`) so the UI test doesn't flake on backend
  timing. Choose per goal: full-stack confidence → real seeded backend; UI behavior → mocked API.
- **Retry at the suite level sparingly** (`retries: 1` for CI) to absorb genuine infra blips —
  but a test that only passes on retry is a bug to fix, not a win. Track and fix, don't hide.

## Page Object Model (keep E2E maintainable)

Wrap each page/flow in an object that exposes intent-level methods and hides selectors, so a UI
change updates one file, not fifty tests.

```ts
class CheckoutPage {
  constructor(private page: Page) {}
  async pay(card: string) {
    await this.page.getByLabel("Card number").fill(card);
    await this.page.getByRole("button", { name: /pay/i }).click();
  }
  confirmation() { return this.page.getByText(/order confirmed/i); }
}
```
Tests read as user intent (`await checkout.pay("4242...")`); selectors live in one place. Don't
over-abstract — a page object per meaningful screen, not per element.

## Cypress (alternative, strong DX)

Great interactive runner and time-travel debugging; runs in-browser (historically Chromium-family
first; multi-browser has improved). Similar principles: auto-retrying assertions
(`cy.contains("Order confirmed").should("be.visible")`), select by `data-cy`/role/text, isolate
state (`cy.session` for auth), never `cy.wait(3000)` on time — `cy.wait("@alias")` on a stubbed
request instead. Choose Cypress or Playwright by team preference; **don't mix both** in one repo.

## Cross-browser & mobile

- Run the critical journeys on Chromium + WebKit (Safari engine) at minimum — Safari-only bugs are
  common. Playwright projects make this one config.
- **Responsive/mobile:** emulate viewports and devices (`devices["iPhone 13"]`) for the critical
  flows; test touch interactions where they differ. Real-device cloud (BrowserStack/Sauce) for
  release-gating breadth if the audience demands it.
- Include a basic **accessibility** pass (axe-core via `@axe-core/playwright`) on key pages —
  role-based selectors already push you toward accessible markup; the audit catches the rest.

## Visual regression (optional, high-signal for UI-heavy products)

Screenshot key states and diff against a baseline to catch unintended visual changes CSS refactors
introduce. `toHaveScreenshot()` (Playwright) or a service (Percy/Chromatic/Applitools). Keep
baselines per-viewport; mask dynamic regions (dates, avatars) to avoid false diffs. Use
judiciously — visual tests are noisy if every intended change requires re-baselining.

## What to request from / hand back to the frontend agent

- **Request:** stable `data-testid`/semantic markup on the elements E2E must target, and a
  programmatic login/seed path so tests don't depend on the UI for setup.
- **Provide back:** the list of elements lacking stable selectors, accessibility violations found,
  and any journey that can't be made deterministic (usually a backend-timing or state-isolation
  gap to fix).

## Pipeline placement

Critical-path E2E runs at **pre-merge** (a small, fast subset — the 2–3 journeys that must never
break); the **full** E2E suite runs at **pre-deploy** (off the critical path). Post-deploy uses
smoke, not full E2E, against prod.
