from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.observability import initialize_observability, logger


app = FastAPI(
    title="DocPal API",
    version="1.0.0",
)


# -----------------------------------------------------------------------------
# STARTUP
# -----------------------------------------------------------------------------

@app.on_event("startup")
async def startup_event():
    initialize_observability()
    logger.info("DocPal API started successfully.")


# -----------------------------------------------------------------------------
# MIDDLEWARE
# -----------------------------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO:tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------------------------------------
# ROUTES
# -----------------------------------------------------------------------------

app.include_router(router, prefix="/api")
