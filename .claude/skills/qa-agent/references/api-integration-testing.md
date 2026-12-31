# API & Integration Testing — the seams unit tests mock away

Unit tests mock the database, the queue, and the network. Integration and API tests verify those
exact seams: does the query actually run against the real schema, does serialization round-trip,
do two services agree on the request/response shape. This is where "green unit tests, broken in
prod" bugs get caught. Fewer tests than unit, higher value per test.

## API testing at the HTTP level (per stack)

Test the API through its real interface — send a request, assert on status, headers, and body.
Cover: success shape, every error status the endpoint can return (400/401/403/404/409/422/5xx),
auth (authenticated vs not vs wrong-role), validation, and pagination/filtering.

**Go** — `net/http/httptest` drives the handler in-process (fast, no port):
```go
func TestGetUser_401_WhenUnauthenticated(t *testing.T) {
    req := httptest.NewRequest("GET", "/api/v1/me", nil)
    rec := httptest.NewRecorder()
    router.ServeHTTP(rec, req)
    require.Equal(t, http.StatusUnauthorized, rec.Code)
}
```
For Gin, build the router as in production and `ServeHTTP` against it. Assert the JSON body by
decoding into a struct, not string-matching.

**Python / FastAPI** — `TestClient` (or `httpx.AsyncClient` for async) runs the app in-process:
```python
def test_create_order_requires_auth(client):
    r = client.post("/api/v1/orders", json={"item": "x"})
    assert r.status_code == 401

def test_create_order_happy(client, auth_headers):
    r = client.post("/api/v1/orders", json={"item": "x", "qty": 2}, headers=auth_headers)
    assert r.status_code == 201
    assert r.json()["qty"] == 2
```
Override dependencies (`app.dependency_overrides`) to inject test doubles for auth, DB session,
external clients.

**Node / TypeScript** — `supertest` against the Express/Nest/Fastify app:
```ts
await request(app).get("/api/v1/me").expect(401);
await request(app).post("/api/v1/orders").set("Authorization", token)
    .send({ item: "x", qty: 2 }).expect(201);
```

**Rule:** assert the *contract* (status + body shape + key fields), not the exact full payload —
over-specific assertions break on every additive change. But do assert error bodies have the
right shape; a 500 with a stack trace leaking to the client is a bug an API test should catch.

## Contract testing — catch breaking changes before deploy

The most valuable API tests for a multi-service system. Two flavors:

**Schema/spec conformance (OpenAPI / JSON Schema).** If there's an `openapi.yaml`/`openapi.json`
(a contract-first, OpenAPI-driven repo), assert that real responses **validate against
the schema**. Generate cases from the spec: every path, every documented status. Tools:
`schemathesis` (Python — property-based, generates requests from the OpenAPI spec and finds
violations automatically — excellent ROI), `dredd`, or a JSON-Schema validator in the test.
```bash
# schemathesis: point it at the spec + a running instance; it fuzzes the API against the schema
schemathesis run openapi.yaml --base-url http://localhost:8000
```

**Consumer-driven contracts (Pact).** When service A consumes service B: A publishes a *contract*
(the requests it makes + responses it expects); B verifies it can honor that contract in its own
CI. B can't ship a breaking change without B's pipeline going red. This decouples the services'
release cycles while guaranteeing they stay compatible — the right tool when teams/services
deploy independently.

**gRPC / protobuf.** The `.proto` *is* the contract; test that the schema evolves compatibly
(no changed field numbers/types, additive-only) and test the service methods with the generated
client against a real or in-memory server.

**GraphQL.** Test against the schema: query for the fields you depend on and assert shape; watch
for breaking schema changes (removed fields, changed nullability). Assert error handling in the
`errors` array, not just HTTP 200 (GraphQL returns 200 with errors in the body).

## Integration testing — real dependencies, disposable

The point is to exercise the code against the *real* thing it mocks in unit tests: the actual
database dialect, the real message broker, the real serialization. Keep them isolated and
reproducible by making the dependency **ephemeral**.

**Testcontainers** is the gold standard: spin up a real Postgres/Redis/Kafka in a throwaway
Docker container per test run, get correct behavior with zero shared state.
```python
# pytest + testcontainers
@pytest.fixture(scope="session")
def pg():
    with PostgresContainer("postgres:16") as p:
        yield p.get_connection_url()
```
Go (`testcontainers-go`), Node (`testcontainers` npm), and JVM all have first-class support.

**Alternatives when containers aren't available:** an in-memory implementation (SQLite for simple
SQL, `miniredis` for Redis, in-memory queue), or a **dedicated disposable schema** on a shared
test DB that's created and dropped per run. Weakest option: a shared test DB with per-test
transactions rolled back at teardown — works but risks cross-test bleed if isolation levels
aren't right.

**Database integration checklist:**
- Run **real migrations** against the container, then test — this catches migration bugs and
  schema/code drift that mocks never see.
- Test the queries you actually run: joins, constraints, unique violations (assert the 409/error),
  transactions (assert rollback on failure leaves no partial write), and N+1 patterns.
- Seed with factories; tear down (drop schema / stop container) so runs are independent.
- **Safety:** integration tests must point at ephemeral or explicitly-test databases. Never run
  the integration suite against a shared/staging DB with real data without confirmation — a test
  that truncates a table will truncate whatever it's pointed at.

**External-service integration:** for third-party APIs you don't control, use a **stub server**
(WireMock, `respx` for httpx, `nock` for Node) with recorded responses, or a sanctioned sandbox.
Real calls to a live third party in CI are flaky and rate-limited — avoid them.

## Test data & seeding

- Provide a **seed hook** the tests call (a `seed(db, spec)` helper or factory set) so each test
  arranges exactly the data it needs and nothing else.
- Keep seed data minimal and meaningful; huge shared seed files couple every test to every field.
- For contract/API tests against a running instance, seed via the API itself where possible (it
  exercises more real code) or via a dedicated test-only seeding endpoint gated to non-prod.

## What to hand back to / request from the backend agent

- **Request** from the backend agent: the OpenAPI/proto/GraphQL schema, the list of endpoints and
  their auth/role requirements, error-code semantics, and a seeding hook.
- **Provide** back: the contract tests (so a breaking change fails their CI), the list of
  endpoints lacking documented error handling, and any schema/response mismatches found.

## Pipeline placement

API + integration tests run at the **pre-merge** tier (they need a container/app but are still
minutes, not hours) and again in the full **pre-deploy** regression. Contract verification is a
merge gate for any service others depend on.
