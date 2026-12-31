"""Application entry point."""

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings, setup_logging

setup_logging()

from .api import router  # noqa: E402  (logging must be configured first)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Vehicle routing with capacities and time windows (CVRPTW)",
    version="2.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run("src.app:app", host=settings.api_host, port=settings.api_port,
                log_level=settings.log_level.lower(), reload=settings.debug)
