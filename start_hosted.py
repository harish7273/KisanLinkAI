"""Start a single hosted API + admin site with persistent, mode-specific storage."""
import json
import os
import secrets
from pathlib import Path


def configure_storage():
    mode = os.environ.get("DATA_MODE", "sample").lower()
    if mode not in {"sample", "real"}:
        raise RuntimeError("DATA_MODE must be sample or real")
    os.environ["DATA_MODE"] = mode
    os.environ.setdefault("DEMO_OPEN", "true" if mode == "sample" else "false")
    os.environ.setdefault("APP_ENV", "production")
    os.environ.setdefault("SMS_PROVIDER", "none")
    volume = os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") or os.environ.get("KISANAI_STORAGE_DIR")
    if not volume:
        raise RuntimeError("Attach a persistent volume or set KISANAI_STORAGE_DIR.")
    directory = Path(volume).resolve() / mode
    directory.mkdir(parents=True, exist_ok=True)
    # Separate SQLite databases by mode. Never use an ephemeral container database.
    os.environ["KISANAI_DB_PATH"] = str(directory / "kisanai.db")
    # Keep server-specific signing material stable through service restarts.
    path = directory / "server-secrets.json"
    if not path.exists():
        values = {
            "JWT_SECRET": secrets.token_urlsafe(48),
            "HMAC_SECRET": secrets.token_urlsafe(48),
            "DOC_ENCRYPTION_KEY": secrets.token_urlsafe(32),
        }
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(values, handle)
        except FileExistsError:
            pass
    with path.open(encoding="utf-8") as handle:
        values = json.load(handle)
    for name, value in values.items():
        os.environ.setdefault(name, value)
    return directory


def create_app():
    configure_storage()
    from fastapi.responses import RedirectResponse
    from fastapi.staticfiles import StaticFiles
    from kisan_backend.main import app

    dashboard = Path(__file__).resolve().parent / "admin-web"
    if dashboard.is_dir():
        app.mount("/admin", StaticFiles(directory=dashboard, html=True), name="admin")
        @app.get("/dashboard", include_in_schema=False)
        def dashboard_redirect():
            return RedirectResponse("/admin/")
    return app


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(create_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), workers=1)
