import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Read .env if present
env_path = BASE_DIR / ".env"
if env_path.exists():
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

APP_ENV = os.environ.get("APP_ENV", "production")
DATA_MODE = os.environ.get("DATA_MODE", "sample").lower()
DEMO_OPEN_STR = os.environ.get("DEMO_OPEN", "true").lower()
DEMO_OPEN = DEMO_OPEN_STR in ("true", "1", "yes")

# Safety rule: DEMO_OPEN cannot be True if DATA_MODE is real
if DATA_MODE == "real" and DEMO_OPEN:
    raise RuntimeError("CRITICAL SECURITY ERROR: DEMO_OPEN=true is strictly forbidden when DATA_MODE=real.")

FOUNDER_NAME = os.environ.get("FOUNDER_NAME", "Harish.R")
FOUNDER_PHONE = os.environ.get("FOUNDER_PHONE", "+919876543210")
FOUNDER_TOTP_SECRET = os.environ.get("FOUNDER_TOTP_SECRET", "")

# Respect both JWT_SECRET and SECRET_KEY (.env alias compatibility)
JWT_SECRET = os.environ.get("JWT_SECRET") or os.environ.get("SECRET_KEY") or "kisanai_enterprise_secure_token_secret_2026"
HMAC_SECRET_KEY = os.environ.get("HMAC_SECRET_KEY") or os.environ.get("HMAC_SECRET") or "kisanai_hmac_secret_master_key_2026"
DOC_ENCRYPTION_KEY = os.environ.get("DOC_ENCRYPTION_KEY", "")

API_PORT = int(os.environ.get("PORT", "8000"))

# SMS Provider Configuration (for real mode OTP delivery)
# Supported: "none" | "msg91" | "fast2sms" | "twilio" | "webhook"
SMS_PROVIDER = os.environ.get("SMS_PROVIDER", "none").lower()
SMS_API_KEY = os.environ.get("SMS_API_KEY", "")
SMS_SENDER_ID = os.environ.get("SMS_SENDER_ID", "KISANAI")
SMS_DLT_TEMPLATE_ID = os.environ.get("SMS_DLT_TEMPLATE_ID", "")
SMS_WEBHOOK_URL = os.environ.get("SMS_WEBHOOK_URL", "")

# Strict Database Mode Separation
_custom_db = os.environ.get("KISANAI_DB_PATH")
DB_PATH = Path(_custom_db) if _custom_db else (BASE_DIR / "kisan_backend" / f"kisanai_{DATA_MODE}.db")
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DB_PATH}")
