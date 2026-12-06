import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import API_PREFIX
from app.core.exceptionHandlers import failureResponse

logger = logging.getLogger(__name__)

INDEX_FILE = "index.html"
# index.html names the current hashed bundles, and a stale service worker or manifest
# would keep an installed app on an old build: browsers must re-check them after every build.
NO_CACHE_HEADERS = {"Cache-Control": "no-cache"}
NO_CACHE_FILES = {INDEX_FILE, "sw.js", "manifest.webmanifest"}
ASSETS_DIR = "assets"
NOT_FOUND_STATUS = 404


class WebServer:
    """Serves the web module (app/web, built to app/web/dist) at /.

    FastAPI is the only way into Recall: the API lives under /api and every
    other path is the web app. Hashed bundles are under /assets, other build
    files (favicon) are served as-is, and any other path returns index.html so
    the React router can handle it.
    """

    def __init__(self, distDir: Path):
        self.distDir = distDir.resolve()

    def isAvailable(self) -> bool:
        return (self.distDir / INDEX_FILE).is_file()

    def mount(self, app: FastAPI) -> None:
        if not self.isAvailable():
            logger.warning("No web build at %s; run `npm run build` in app/web. Serving the API only", self.distDir)
            return

        assetsDir = self.distDir / ASSETS_DIR
        if assetsDir.is_dir():
            app.mount(f"/{ASSETS_DIR}", StaticFiles(directory=assetsDir), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def serveWebApp(path: str):
            if path == API_PREFIX.strip("/") or path.startswith(f"{API_PREFIX.strip('/')}/"):
                return failureResponse(NOT_FOUND_STATUS, "Not Found")
            file = self.resolve(path)
            headers = NO_CACHE_HEADERS if file.name in NO_CACHE_FILES else None
            return FileResponse(file, headers=headers)

    def resolve(self, path: str) -> Path:
        """The requested build file, or index.html for app routes."""
        candidate = (self.distDir / path).resolve()
        if path and candidate.is_file() and candidate.is_relative_to(self.distDir):
            return candidate
        return self.distDir / INDEX_FILE
