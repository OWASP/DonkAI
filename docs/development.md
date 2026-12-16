# Development

## Development stack

`docker-compose.yml` is the development stack: the React dev server and the API reload on every change, with the source mounted from your checkout.

```bash
docker compose up --build      # first run, or after changing dependencies
docker compose up              # later runs
docker compose down -v         # stop and wipe all data
```

| Service            | Address |
|--------------------|---------|
| Web UI             | <http://localhost:3000> |
| API + Swagger docs | <http://localhost:8000/docs> |
| PostgreSQL         | `localhost:5432`, database `donk_ai_lab`, user `labuser` / `labpass123` |

## Checks

These are the checks CI runs. With the stack up:

```bash
docker compose exec ml-service python -m challenges.validate   # challenge definitions
docker compose exec ml-service python -m pytest tests/ -q      # backend tests (uses the database)
docker compose exec webapp npm run test:ci                     # frontend tests
docker compose exec webapp npm run lint                        # frontend lint
```

CI also lints the backend with `ruff check ml-service --select E9,F` and builds both Docker stacks.

Backend tests that go through the API create a temporary user for each test and delete it, with all its data, afterwards. They never touch the demo accounts.

## Production-like stack

`docker-compose.prod.yml` builds what you would deploy: the frontend compiled and served by nginx, the API without auto-reload, no source mounts, and a database volume of its own. It uses the same ports as the development stack, so stop one before starting the other.

```bash
docker compose down
docker compose -f docker-compose.prod.yml up -d --build --wait
docker compose -f docker-compose.prod.yml down    # add -v to wipe its database
```

The API address is compiled into the frontend bundle. If the browser reaches the API somewhere other than `http://localhost:8000`, build with:

```bash
REACT_APP_API_URL=http://your-host:8000 docker compose -f docker-compose.prod.yml up -d --build --wait
```

Even this stack is intentionally vulnerable: keep it on an isolated network.
