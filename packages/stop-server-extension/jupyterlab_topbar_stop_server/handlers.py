import json
import os
import shutil
from pathlib import Path

import tornado
from jupyter_server.base.handlers import APIHandler
from jupyter_server.utils import url_path_join


class GeolabVersionHandler(APIHandler):
    """Expose the server's GEOLAB_VERSION environment variable.

    The browser can't read the single-user server's environment directly,
    so the frontend asks for it here.
    """

    @tornado.web.authenticated
    def get(self):
        self.finish(json.dumps({"geolab_version": os.environ.get("GEOLAB_VERSION")}))


def sessions_cache_dir():
    """The directory cleared before the server stops: ~/.cache/sessions."""
    return Path.home() / ".cache" / "sessions"


def clear_sessions_cache(log=None):
    """Delete everything inside ~/.cache/sessions, keeping the directory.

    Symlinks are removed, not followed, so nothing outside the directory is
    touched. A missing directory is not an error. Returns (removed, failed)
    counts; failures are logged and skipped so one bad entry doesn't stop
    the rest from being cleared.
    """
    cache_dir = sessions_cache_dir()
    if not cache_dir.is_dir() or cache_dir.is_symlink():
        return 0, 0

    removed = failed = 0
    for entry in cache_dir.iterdir():
        try:
            if entry.is_dir() and not entry.is_symlink():
                shutil.rmtree(entry)
            else:
                entry.unlink()
            removed += 1
        except OSError as error:
            failed += 1
            if log is not None:
                log.warning("Could not remove %s: %s", entry, error)
    return removed, failed


class ClearSessionsCacheHandler(APIHandler):
    """Clear ~/.cache/sessions. The Stop Server button calls this just
    before it asks the server to shut down."""

    @tornado.web.authenticated
    def post(self):
        removed, failed = clear_sessions_cache(self.log)
        self.log.info(
            "Cleared %s: removed %d entries, %d failed",
            sessions_cache_dir(),
            removed,
            failed,
        )
        self.finish(json.dumps({"removed": removed, "failed": failed}))


def setup_handlers(web_app):
    base_url = web_app.settings["base_url"]
    namespace = url_path_join(base_url, "jupyterlab-topbar-stop-server")
    web_app.add_handlers(
        ".*$",
        [
            (url_path_join(namespace, "geolab-version"), GeolabVersionHandler),
            (
                url_path_join(namespace, "clear-sessions-cache"),
                ClearSessionsCacheHandler,
            ),
        ],
    )
