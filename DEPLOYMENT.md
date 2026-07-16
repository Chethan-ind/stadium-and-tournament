# Deployment Guide — Stadium Guardian AI

**Default setup: one URL.** The root `Dockerfile` builds the React frontend
and bakes it into the same image as the FastAPI backend, so one container
serves everything — the app at `/` and the API at `/api/*` — on one port,
one URL, no CORS coordination, no separate frontend service to configure.

A split-service setup (frontend and backend deployed separately, e.g.
frontend on Vercel) is still fully supported and documented in §5, in case
you want it later — but it's no longer the default, since it adds real
coordination overhead (CORS, matching two services' URLs to each other,
`VITE_API_BASE_URL` build-time wiring) that a single URL avoids entirely.

**Read this first — the one thing that will bite you if you skip it:**
The project ships with SQLite (`DATABASE_URL=sqlite:///./stadium.db`) so it
runs with zero setup. On Render's free/starter web services (and most
container platforms without an attached persistent disk), the filesystem is
**ephemeral** — it's wiped on every deploy and every restart. That means
registered users, zones, alerts, tournaments, and matches all disappear
whenever the service redeploys or spins down. This is fine for a demo or
hackathon judge to click through. It is **not** fine for real production use
with real user data. Before real users depend on this data surviving, do one
of:
- Attach a [Render Disk](https://render.com/docs/disks) and point
  `DATABASE_URL` at a file inside it (a commented-out example is in
  `render.yaml`), or
- Migrate to a managed Postgres database (Render Postgres, Supabase, Neon,
  etc.) — `DATABASE_URL` is already environment-driven, so this is a
  connection-string change, not a code change, as long as you also add
  `psycopg2-binary` to `backend/requirements.txt`.

---

## 1. Architecture

```
                    one Render/Docker/AWS service
+---------------------------------------------------+
|  FastAPI (main.py)                                 |
|    /api/*      -> all backend routes (auth,        |
|                    zones, alerts, tournaments, ...) |
|    /assets/*   -> built frontend JS/CSS             |
|    everything  -> index.html (React Router          |
|    else           handles the actual route)         |
+---------------------------------------------------+
```

The frontend calls the API via a **relative** `/api` path
(`frontend/src/api/axios.js`) — it's always same-origin as whatever served
the page, so there's no URL to configure and no CORS involved in production
at all. Locally, `npm run dev` proxies `/api` to a standalone backend on
`:8000` (see `frontend/vite.config.js`), so the same relative-path code
works in both places without an env var.

---

## 2. Environment Variables

Only the backend has any to set — the frontend needs none for this setup.

| Variable | Required | Default | Notes |
|---|---|---|---|
| `SECRET_KEY` | **Yes, in production** | `dev-secret-key-change-me` | JWT signing key. Startup logs a warning if left at the default while `ENVIRONMENT=production`. Generate one with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Render's Blueprint auto-generates this for you. |
| `ENVIRONMENT` | Recommended | `development` | Set to `production` to enable startup security warnings for insecure defaults. |
| `DATABASE_URL` | No | `sqlite:///./stadium.db` | See the ephemeral-storage warning above. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` | JWT lifetime. |
| `USE_FIREBASE` | No | `false` | Reserved for a Firestore adapter; unused by default SQLite path. |
| `ALLOWED_ORIGINS` | No | `*` | Only matters if something other than this app's own frontend calls the API directly (a mobile app, another site, Postman, etc.). Same-origin browser calls never go through CORS. |
| `PORT` | No (set by platform) | `8000` | Render/Heroku-style platforms inject this automatically — don't hardcode it. |

---

## 3. Deploying with Docker (recommended)

### Build from the repo root — not from `backend/` or `frontend/`

```bash
docker build -t stadium-guardian .
docker run -p 8000:8000 -e SECRET_KEY=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))") stadium-guardian
```
Open http://localhost:8000 — that's the whole app, frontend and API both.

Or with Compose:
```bash
docker compose build
docker compose up
```

### Render (Blueprint — one click)

1. Push this repo to GitHub/GitLab.
2. Render Dashboard -> **New** -> **Blueprint** -> connect the repo. Render
   reads `render.yaml` from the repo root automatically.
3. Render provisions the one service and auto-generates `SECRET_KEY` (no
   `sync: false` secrets to fill in manually).
4. That's it — no second service, no URLs to cross-reference, no env var to
   come back and update afterward.

### Render (manual setup, without the Blueprint)

If you'd rather click through the dashboard instead of using `render.yaml`
(this is what the "New Web Service" form maps to):

| Field | Value |
|---|---|
| **Language** | Docker |
| **Root Directory** | *(leave blank — the Dockerfile is at the repo root)* |
| **Dockerfile Path** | `Dockerfile` |
| **Instance Type** | Free is fine to start |

**Environment Variables** (Add Environment Variable, once each):

| Key | Value |
|---|---|
| `ENVIRONMENT` | `production` |
| `SECRET_KEY` | click **Generate** |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` |
| `DATABASE_URL` | `sqlite:///./stadium.db` |
| `USE_FIREBASE` | `false` |

Under **Advanced**, set **Health Check Path** to `/api/health`.

Click **Deploy Web Service**. You get exactly one URL
(`https://your-service-name.onrender.com`) that serves the whole app —
nothing else to configure.

### AWS / any other Docker host

The Dockerfile is a standard multi-stage build with no platform-specific
assumptions beyond reading `$PORT`. For ECS/Fargate/App Runner/etc., set
`PORT` to whatever the platform expects (or leave it — default is `8000`)
and set the env vars from §2 at the task/service level.

---

## 4. Deployment Verification Checklist

Run through this before calling a deploy done. Every item below was verified
against this exact codebase during this change — including running the
actual built frontend inside the actual backend process, not just building
each piece separately:

- [x] `npm install && npm run build` succeeds with zero errors, and needs
      **no environment variable at all** for this setup
- [x] Backend imports cleanly from a fresh virtualenv, both with and without
      a frontend build present (`STATIC_DIR` check degrades gracefully —
      this matters because `pytest` runs the backend without building the
      frontend first)
- [x] `pytest` passes — 20/20 tests, covering auth, zones, alerts, crowd
      detection, gate recommendations, dashboard summary, and full tournament
      CRUD, all now exercised through the real `/api/*` paths
- [x] `/api/health` returns `200` on a dynamically injected `$PORT`
- [x] With the built frontend copied into `backend/static` (exactly what the
      Dockerfile does) and the server actually running:
  - `/` serves the React app
  - `/tournaments`, `/alerts` (client-side routes) return the SPA shell with
    `200`, not a 404, simulating a browser refresh on a deep link
  - `/assets/*.js` serves the real compiled bundle
  - `/api/zones`, `/api/tournaments/dashboard/summary` return real, seeded
    data
  - `/api/nonexistent-route` correctly returns a real `404`, **not** the SPA
    shell — this was a genuine bug caught during testing (see below) and
    fixed, not assumed to be fine
- [x] CORS is spec-valid (`allow_credentials=False` + configurable
      `allow_origins`, since auth uses Bearer tokens, not cookies) — though
      for this single-origin deployment it barely matters, since the
      frontend never crosses origins to reach its own API
- [x] `render.yaml` and `docker-compose.yml` are valid YAML
- [x] Unhandled backend exceptions return a generic 500 instead of leaking a
      stack trace to the client
- [x] `.dockerignore` at the repo root so `.env` files, `venv/`,
      `node_modules/`, and `.db` files can't leak into the built image
- [x] Docker volume scoped to `/app/data` only, not the whole app directory
      (avoids silently serving stale code after a rebuild)

**A real bug caught during this verification pass, worth calling out
explicitly rather than glossing over:** the first version of the
frontend-serving catch-all route matched *any* unrecognized path — including
`/api/whatever-doesnt-exist` — and served it the React app's `index.html`
with a `200` instead of a proper `404`. That would have silently masked
typo'd or removed API calls as if they'd succeeded. It's fixed now (the
catch-all explicitly 404s anything starting with `api/`), and the fix itself
was verified by hitting that exact path before and after.

Not independently re-verified in this pass (unchanged by this round of
work): image upload handling, gate recommendation logic, chatbot response
shape.

---

## 5. Alternative: deploying frontend and backend as separate services

Skip this section unless you specifically want two independently-scaled
services (e.g. serving the frontend from a CDN edge network while the API
runs elsewhere). The single-URL setup in §3 covers the common case.

The standalone `backend/Dockerfile` and `frontend/Dockerfile` are still
present and still work for this. Differences from the single-URL setup:

- **Frontend build now needs `VITE_API_BASE_URL` set explicitly.** Since the
  default changed to a same-origin relative `/api` path, a frontend built
  standalone (via `frontend/Dockerfile`) without this variable would call
  its *own* origin's `/api` — which 404s, since a static file server has no
  API behind it. Build with:
  ```bash
  docker build --build-arg VITE_API_BASE_URL=https://your-backend-url ./frontend
  ```
  This is still baked in at **build time**, not runtime — see the comments
  in `frontend/Dockerfile` and `frontend/src/api/axios.js`.
- **Backend needs `ALLOWED_ORIGINS` set to the frontend's real URL**, since
  now the two are genuinely different origins and CORS actually applies.
- **Vercel** is a good fit for the frontend half of this split:
  `frontend/vercel.json` is already configured with the SPA rewrite rule
  it needs. Set `VITE_API_BASE_URL` in the Vercel project's environment
  variables (Vercel's own build system picks it up automatically — no
  build-arg workaround needed there, that's specific to Docker).
- Deploy the backend exactly as in §3's manual Render steps, but with
  **Root Directory** set to `backend` and **Dockerfile Path** `Dockerfile`.
  Health Check Path is still `/api/health` regardless of which Dockerfile
  builds it, since that route is defined in `main.py` itself, not the
  Dockerfile.

---

## 6. Troubleshooting

**Refreshing a page like `/tournaments` gives a 404**
For the single-URL setup, this means the frontend build wasn't actually
copied into the image, or you're running the backend without it (e.g. bare
`uvicorn main:app` outside Docker, which correctly falls back to API-only
mode). Confirm you built the root `Dockerfile`, not `backend/Dockerfile`
alone. For the split-service alternative, confirm `serve -s` is still used
(the `-s` flag enables SPA fallback) or that `vercel.json`'s `rewrites`
block is present.

**An API call returns HTML instead of JSON**
This would mean the `/api/*` prefix isn't matching — check the frontend is
actually calling `/api/...` (relative) and not an unprefixed path. Every
backend route lives under `/api` now; there's no unprefixed `/zones` or
`/tournaments` anymore, only `/api/zones`, `/api/tournaments`, etc.

**Backend container exits immediately / "address already in use"**
Something else is already bound to the port, or `$PORT` wasn't set and the
platform expected a different port than the image's default. Check platform
logs for the actual port the platform assigned vs. what the container is
listening on.

**Data (users, zones, tournaments) disappears after a redeploy**
This is the ephemeral-storage issue described at the top of this doc — not
a bug, but a SQLite-on-ephemeral-disk limitation. Attach a persistent disk
or migrate to Postgres.

**`ModuleNotFoundError` or missing files when running via `docker-compose
up`**
Confirm `docker-compose.yml`'s volume is `app_data:/app/data`, not mounted
over the whole `/app` directory — the latter causes Docker to keep serving
whatever code existed in the image the first time the volume was populated,
silently ignoring later rebuilds.

**Registration/login fails with a `ValueError` about a 72-byte password
limit**
Known `passlib` + `bcrypt` version incompatibility. Confirm
`backend/requirements.txt` pins `bcrypt==3.2.2` (not `4.x`) alongside
`passlib[bcrypt]==1.7.4`.

**`ImportError: email-validator is not installed`**
Confirm `backend/requirements.txt` includes `email-validator==2.1.1` — it's
required by Pydantic's `EmailStr` type used in the auth schemas but isn't
pulled in automatically by a plain `pydantic` install.

**(Split-service only) "CORS error" in the browser console**
`ALLOWED_ORIGINS` on the backend doesn't include the frontend's actual
origin. Check the exact scheme + host + port the browser shows in the
address bar and match it exactly (no trailing slash). This can't happen in
the default single-URL setup, since there's only one origin.
