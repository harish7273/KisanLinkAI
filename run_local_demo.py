"""Run an isolated KisanAI demo backend and dashboard on the laptop."""
import json
import os
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.environ.update(
    APP_ENV="local",
    DATA_MODE="sample",
    DEMO_OPEN="true",
    SMS_PROVIDER="none",
    KISANAI_DB_PATH=str(ROOT / "kisan_backend" / "kisanai_local_demo.db"),
)

from fastapi.staticfiles import StaticFiles
import uvicorn
from kisan_backend.main import app

app.mount("/admin", StaticFiles(directory=ROOT / "admin-web", html=True), name="admin")


def open_when_ready():
    for _ in range(80):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1) as response:
                health = json.load(response)
                if (response.status == 200 and health.get("brand") == "KisanAI"
                        and health.get("app_env") == "local" and health.get("db_ready")):
                    webbrowser.open("http://127.0.0.1:8000/admin/")
                    return
        except OSError:
            time.sleep(0.5)
    print("Backend did not become ready. Check the errors above.")


if __name__ == "__main__":
    import sys
    if "--no-browser" not in sys.argv:
        threading.Thread(target=open_when_ready, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
