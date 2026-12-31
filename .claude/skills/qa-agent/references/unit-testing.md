# Unit Testing — the base of the pyramid, done well

Unit tests are the highest-ROI tests you own: milliseconds to run, deterministic, and they
pinpoint a failure to one function. This is where the bulk of logic coverage belongs. Read
`references/test-strategy.md` for *what* to test; this covers *how*, idiomatically, per stack.

## What makes a unit test good

- **One behavior per test.** If the name needs "and", split it. A failing test should name exactly
  one broken thing.
- **The name states the behavior**, not the method: `returns_zero_for_empty_cart`, not `testTotal`.
  When it fails in CI, the name alone should tell you what broke.
- **Arrange–Act–Assert**, visually separated. Arrange the inputs, do the one action, assert the
  outcome. No logic in the test (no loops/conditionals deciding the expected value — that just
  reimplements the bug).
- **Assert observable behavior, not implementation.** Assert the return value / emitted event /
  state change a caller can see — not that a private method was called. Implementation-coupled
  tests break on every refactor and provide false friction.
- **Fast and isolated.** No real network, no real clock, no real filesystem where avoidable, no
  shared mutable state. A unit test that touches the DB is an integration test in disguise.
- **Deterministic.** Same input → same result, every time, in any order. Inject time and
  randomness (see the flakiness policy in the strategy reference).

## Mocking — the discipline

Mock the *boundaries* of the unit (its collaborators: the repository, the HTTP client, the
clock), not the *internals* of the unit under test. Over-mocking produces tests that pass while
the real integration is broken. Rule of thumb: mock what you don't own and what's slow/
nondeterministic; use the real thing for pure logic and value objects. Prefer **fakes** (a simple
in-memory implementation of an interface) over deeply-stubbed mocks where you can — they're more
robust to refactoring.

## Table-driven tests

The single most effective pattern for covering many cases without duplication: one test body,
a table of `(name, input, expected)` rows. Adding a case is adding a row. Native and idiomatic in
Go; `@pytest.mark.parametrize` in Python; `test.each` in Jest/Vitest; `@ParameterizedTest` in
JUnit.

---

## Go (`testing` + testify)

Co-locate `foo_test.go` next to `foo.go`. Table-driven is the norm.

```go
func TestDiscount(t *testing.T) {
    tests := []struct {
        name    string
        price   int
        pct     int
        want    int
        wantErr bool
    }{
        {"no discount", 100, 0, 100, false},
        {"half off", 100, 50, 50, false},
        {"boundary 100pct", 100, 100, 0, false},
        {"negative pct rejected", 100, -1, 0, true},
    }
    for _, tt := range tests {
        t.Run(tt.name, func(t *testing.T) {
            got, err := Discount(tt.price, tt.pct)
            if tt.wantErr {
                require.Error(t, err)
                return
            }
            require.NoError(t, err)
            assert.Equal(t, tt.want, got)
        })
    }
}
```

- `require` stops the test on failure (use for preconditions); `assert` continues (use for the
  final checks). Mock collaborators behind interfaces with `testify/mock` or a hand-written fake.
- Run: `go test ./...`; coverage: `go test -cover ./...` or `-coverprofile=cover.out` then
  `go tool cover -html=cover.out`. Race detector on concurrent code: `go test -race ./...`.
- Subtests (`t.Run`) give each row its own name in the output and allow `-run TestDiscount/half`.

## Python (pytest) — FastAPI / AI services

```python
import pytest
from billing import discount

@pytest.mark.parametrize("price,pct,expected", [
    (100, 0, 100),
    (100, 50, 50),
    (100, 100, 0),
])
def test_discount(price, pct, expected):
    assert discount(price, pct) == expected

def test_discount_rejects_negative():
    with pytest.raises(ValueError):
        discount(100, -1)
```

- **Fixtures** for setup/teardown (`@pytest.fixture`), scoped `function`/`module`/`session`.
  Prefer factory fixtures (a fixture that returns a builder function) over static data.
- **Mocking**: `unittest.mock` / `pytest-mock`'s `mocker`. Patch where the name is *used*, not
  where it's defined (`patch("billing.http_client")`, not `patch("requests.get")`).
- **Time/randomness**: `freezegun` or inject a clock; seed RNG. Never `time.sleep` in a unit test.
- Run: `pytest -q`; coverage: `pytest --cov=pkg --cov-report=term-missing` (shows unhit lines —
  the useful view). `-x` stops on first failure; `-k expr` filters by name.

## TypeScript / JavaScript (Vitest or Jest) — Next.js frontend + Node

Vitest and Jest have near-identical APIs; Vitest is faster and the modern default for Vite/Next.

```ts
import { describe, it, expect, vi } from "vitest";
import { discount } from "./billing";

describe("discount", () => {
  it.each([
    [100, 0, 100],
    [100, 50, 50],
    [100, 100, 0],
  ])("price %i at %i%% -> %i", (price, pct, expected) => {
    expect(discount(price, pct)).toBe(expected);
  });

  it("throws on negative percent", () => {
    expect(() => discount(100, -1)).toThrow();
  });
});
```

- **Mocking**: `vi.fn()` / `vi.mock("./module")` (Vitest) or `jest.fn()` / `jest.mock` (Jest).
  Mock modules at the boundary; don't mock the function under test.
- **Time**: `vi.useFakeTimers()` / `jest.useFakeTimers()` — never real `setTimeout` waits.
- **React components**: use React Testing Library — query by role/label/text (what a user sees),
  assert behavior, not internal state. `getByRole("button", { name: /submit/i })`. Avoid testing
  implementation details like state variables or CSS classes. (Component tests straddle unit and
  integration; keep them fast and behavior-focused.)
- Run: `vitest run` / `jest`; coverage: `vitest run --coverage` / `jest --coverage`.

## JVM (JUnit 5) — for any Java/Kotlin services

```java
@ParameterizedTest
@CsvSource({"100,0,100", "100,50,50", "100,100,0"})
void discount(int price, int pct, int expected) {
    assertEquals(expected, Billing.discount(price, pct));
}

@Test
void rejectsNegative() {
    assertThrows(IllegalArgumentException.class, () -> Billing.discount(100, -1));
}
```

- Mock with Mockito (`mock()`, `when().thenReturn()`, `verify()` for interactions — sparingly).
  AssertJ (`assertThat(x).isEqualTo(y)`) reads better than raw asserts. Run via Maven/Gradle.

---

## Coverage — read it right

Coverage tells you what code *ran during tests*, not whether it's *well tested*. A line can be
covered by a test that asserts nothing meaningful. Use it to **find untested branches** (the
`--cov-report=term-missing` / `go tool cover -html` views), then judge whether the covered code
is actually asserted. Chase branch coverage on risky code, not line coverage everywhere.

## TDD, briefly

When building new logic (or fixing a bug), write the failing test first: it forces you to define
"correct" before implementing, and guarantees the test can actually fail. For bug fixes this is
non-negotiable — the failing test *is* the reproduction, and keeping it forever prevents the
regression from returning. Red → green → refactor.

## Common anti-patterns to avoid

- Testing the framework/language instead of your logic.
- Asserting nothing (a test that runs code but checks no outcome).
- One giant test that exercises ten behaviors — a failure tells you nothing.
- Logic in the test that recomputes the expected value (reimplements the bug).
- Mocking the unit under test, or mocking so much that nothing real is exercised.
- Order-dependent tests / shared mutable state → flakes.
- Snapshot tests used as a substitute for real assertions (they lock in current behavior,
  including current bugs, and get blindly re-approved).
