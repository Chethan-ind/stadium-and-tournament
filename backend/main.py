import logging
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.database import Base, engine
from app.routers import auth, crowd, zones, alerts, gates, predictions, chatbot, dashboard, tournaments

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("stadium-guardian")

# --- Database initialization -------------------------------------------------
# Wrapped so a bad/unreachable DATABASE_URL in production produces a clear log
# line instead of an opaque crash trace, and so the process still reports the
# real failure reason before exiting.
try:
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized (%s).", settings.DATABASE_URL.split("://")[0])
except Exception:
    logger.exception("Database initialization failed. Check DATABASE_URL.")
    raise

# --- Startup safety checks ----------------------------------------------------
if settings.ENVIRONMENT == "production" and settings.SECRET_KEY in (
    "dev-secret-key-change-me",
    "change-this-secret-key-in-production",
):
    logger.warning(
        "SECURITY WARNING: ENVIRONMENT=production but SECRET_KEY is still the default "
        "placeholder. Set a strong, unique SECRET_KEY env var before real deployment."
    )
if settings.ENVIRONMENT == "production" and settings.ALLOWED_ORIGINS.strip() == "*":
    logger.warning(
        "SECURITY WARNING: ENVIRONMENT=production but ALLOWED_ORIGINS is '*'. "
        "Set it to your real frontend origin(s), comma-separated."
    )

limiter = Limiter(key_func=get_remote_address, default_limits=["100/minute"])

app = FastAPI(
    title="Stadium Guardian AI",
    description="AI-Powered Smart Stadium Crowd Safety & Tournament Operations Platform",
    version="1.0.0",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    # No cookies are used anywhere (auth is Bearer-token based), so credentials
    # stay disabled. This also makes allow_origins=["*"] spec-valid, since
    # allow_credentials=True + a wildcard origin is rejected by browsers.
    # Note: in the single-service deployment (frontend served by this same
    # app), the deployed frontend calls the API same-origin and never even
    # goes through CORS — this only matters for local `npm run dev` against a
    # separately running backend, or any other origin calling the API directly.
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all so unexpected errors return a clean 500 instead of leaking a
    stack trace / internal details to the client in production."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


# --- API routes, all under /api ----------------------------------------------
# Everything the frontend calls lives under this single prefix. This is what
# lets the built frontend be served from the SAME origin/port as the API
# (see the static-file section below) without any path collisions — e.g. the
# frontend's client-side route "/tournaments" and the API's "/tournaments"
# resource can coexist because the API version is actually "/api/tournaments".
api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(crowd.router)
api_router.include_router(zones.router)
api_router.include_router(alerts.router)
api_router.include_router(gates.router)
api_router.include_router(predictions.router)
api_router.include_router(chatbot.router)
api_router.include_router(dashboard.router)
api_router.include_router(tournaments.router)


@api_router.get("/health", tags=["Health"])
def health():
    """Liveness/readiness probe used by Docker, Render, and load balancers."""
    return {"status": "healthy", "environment": settings.ENVIRONMENT}


app.include_router(api_router)


# --- Frontend static files (single-URL deployment) ---------------------------
# The Dockerfile builds the frontend and copies its `dist/` output here. When
# that directory is present (i.e. in the built Docker image), this app also
# serves the frontend — one process, one URL, no separate frontend service or
# CORS/env-var-at-build-time coordination needed.
#
# When it's absent (e.g. running the backend alone for local API development,
# or under pytest, neither of which build the frontend first), the app simply
# behaves as an API-only service, same as before. This check is what keeps
# `pytest` and `uvicorn main:app` working without requiring a frontend build.
STATIC_DIR = Path(__file__).parent / "static"

if STATIC_DIR.is_dir():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="frontend-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        # A path under /api/ reaching this handler means no real API route
        # matched it (every real API route is registered before this
        # catch-all and takes priority). That's a genuine 404, not a
        # frontend route — never mask it with the SPA shell, or a client
        # hitting a typo'd or removed endpoint would silently get HTML back
        # instead of a clear error.
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")

        # Any real file that ships in the build (favicon.ico, robots.txt,
        # etc.) is served directly; everything else falls back to
        # index.html so client-side routes like /tournaments resolve
        # correctly on a direct load or a browser refresh.
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")

else:
    @app.get("/", tags=["Health"])
    def root():
        return {
            "status": "ok",
            "service": "Stadium Guardian AI backend running (API-only — no frontend build found).",
        }
