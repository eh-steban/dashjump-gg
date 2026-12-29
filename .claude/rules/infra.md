---
paths:
  - "docker-compose*.yaml"
  - ".devcontainer/**"
  - "**/Dockerfile"
  - ".github/workflows/**"
  - "scripts/wt"
---
# Infrastructure

Local Compose and CI are all that exists. There is no deployment, no Kubernetes and no cloud storage; do not write as if there were.

| Service | Port | Reloads by |
|---|---|---|
| `dashjump-frontend` | 3000 | Vite |
| `dashjump-backend` | 8000 | uvicorn `--reload` |
| `dashjump-parser` | 9000 | `cargo watch`, ignoring the replay folders |
| `dashjump-db` (PostgreSQL 16) | 5432 | -- |

- Services reach each other by name (`http://dashjump-parser:9000`), never `localhost`.
- A worktree takes the lowest free slot N and adds 10 x N to every port. Ports are `PORT_*` variables in the base Compose file, because an override file adds ports instead of replacing them.
- Containers run as UID 1000 to match the host user.
- The `dashjump-gg-cargo-cache` volume is mounted at `/home/lifted/.cargo` but cargo uses `/usr/local/cargo`, so it caches nothing today.
- "SSL certificate" errors inside a container while the host is fine mean antivirus on Windows is re-signing the traffic. That is the owner's setting to change. If the host or CI fails too, the source is gone, not blocked. Never turn certificate checks off to get past it.
- CI runs the commands in each service's `index.md`, except the frontend browser tests, which have no Playwright set up there. Run those yourself. Change both together.
