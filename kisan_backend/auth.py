import os
import time
import uuid
import hmac
import hashlib
import json
import base64
import struct
import secrets
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, Tuple, List
from fastapi import APIRouter, HTTPException, Depends, Header, Query, Request, status
from pydantic import BaseModel
from .database import db_session
from . import config
from .config import (
    DEMO_OPEN, DATA_MODE, JWT_SECRET, FOUNDER_PHONE, FOUNDER_NAME, FOUNDER_TOTP_SECRET,
    SMS_PROVIDER, SMS_API_KEY, SMS_SENDER_ID, SMS_DLT_TEMPLATE_ID, SMS_WEBHOOK_URL
)
from .state_machine import record_audit_log, record_notification
from .events import broadcast_event

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

# Failed login attempt tracking for rate limiting / lockout
FAILED_LOGIN_ATTEMPTS: Dict[str, Dict[str, Any]] = {}

# Legacy in-memory reference kept for backwards compatibility
OTP_STORE: Dict[str, Dict[str, Any]] = {}

MOBILE_ALLOWED_ROLES = {"farmer", "buyer", "delivery_partner"}

VALID_KYC_STATES = {
    "DRAFT",
    "OTP_PENDING",
    "PHONE_VERIFIED",
    "PENDING_VERIFICATION",
    "UNDER_REVIEW",
    "CORRECTION_REQUIRED",
    "NEEDS_INFO",
    "APPROVED",
    "REJECTED",
    "SUSPENDED",
}

VEHICLE_OPTIONS = [
    {
        "id": "motorcycle_two_wheeler",
        "label_en": "Motorcycle / Two-Wheeler",
        "label_ta": "மோட்டார் சைக்கிள் / இருசக்கர வாகனம்",
        "label_hi": "मोटरसाइकिल / दोपहिया वाहन",
        "default_capacity_kg": 40.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": False,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "three_wheeler_cargo",
        "label_en": "Three-Wheeler Cargo Vehicle",
        "label_ta": "மூன்று சக்கர சரக்கு வாகனம்",
        "label_hi": "तिपहिया मालवाहक वाहन",
        "default_capacity_kg": 500.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "auto_rickshaw",
        "label_en": "Auto-Rickshaw",
        "label_ta": "ஆட்டோ ரிக்ஷா",
        "label_hi": "ऑटो-रिक्शा",
        "default_capacity_kg": 350.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "mini_goods_carrier",
        "label_en": "Mini Goods Carrier",
        "label_ta": "சிறிய சரக்கு வாகனம் (Mini Carrier)",
        "label_hi": "मिनी गुड्स कैरियर",
        "default_capacity_kg": 1200.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "pickup_truck",
        "label_en": "Pickup Truck",
        "label_ta": "பிக்கப் லாரி (Pickup Truck)",
        "label_hi": "पिकअप ट्रक",
        "default_capacity_kg": 1500.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "small_commercial_truck",
        "label_en": "Small Commercial Truck",
        "label_ta": "சிறிய வணிக சரக்கு லாரி",
        "label_hi": "छोटा वाणिज्यिक ट्रक",
        "default_capacity_kg": 3000.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": True,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "medium_commercial_truck",
        "label_en": "Medium Commercial Truck",
        "label_ta": "நடுத்தர வணிக சரக்கு லாரி",
        "label_hi": "मध्यम वाणिज्यिक ट्रक",
        "default_capacity_kg": 6000.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": True,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "heavy_goods_truck",
        "label_en": "Heavy Goods Truck",
        "label_ta": "கனரக சரக்கு லாரி",
        "label_hi": "भारी मालवाहक ट्रक",
        "default_capacity_kg": 12000.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": True,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "tractor_with_trailer",
        "label_en": "Tractor with Trailer",
        "label_ta": "டிரெய்லர் இணைந்த டிராக்டர்",
        "label_hi": "ट्रेलर सहित ट्रैक्टर",
        "default_capacity_kg": 4000.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": False,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "refrigerated_reefer_vehicle",
        "label_en": "Refrigerated / Reefer Vehicle",
        "label_ta": "குளிர்பதன / ரீஃபர் வாகனம்",
        "label_hi": "रेफ्रिजरेटेड / रीफर वाहन",
        "default_capacity_kg": 2200.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": True,
        "requires_permit": True,
        "cold_chain_supported": True,
        "requires_custom_description": False,
    },
    {
        "id": "electric_cargo_vehicle",
        "label_en": "Electric Cargo Vehicle",
        "label_ta": "மின்சார சரக்கு வாகனம் (EV)",
        "label_hi": "इलेक्ट्रिक कार्गो वाहन",
        "default_capacity_kg": 800.0,
        "requires_dl": True,
        "requires_rc": True,
        "requires_insurance": False,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": False,
    },
    {
        "id": "other",
        "label_en": "Other",
        "label_ta": "மற்றவை (குறிப்பிடவும்)",
        "label_hi": "अन्य (विवरण लिखें)",
        "default_capacity_kg": 1000.0,
        "requires_dl": True,
        "requires_rc": False,
        "requires_insurance": False,
        "requires_permit": False,
        "cold_chain_supported": False,
        "requires_custom_description": True,
    },
]

STAFF_ROLE_ALIAS_MAP = {
    "super_admin": "founder",
    "founder": "founder",
    "ops_manager": "ops_manager",
    "support_agent": "support_agent",
    "quality_officer": "quality_agronomist",
    "quality_agronomist": "quality_agronomist",
    "finance_officer": "finance_officer",
    "field_officer": "field_verification_officer",
    "field_verification_officer": "field_verification_officer",
}


def hash_password(password: str, salt: Optional[str] = None) -> str:
    if not salt:
        salt = uuid.uuid4().hex[:16]
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return f"{salt}:{key.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    if not stored_hash or ":" not in stored_hash:
        return False
    salt, key_hex = stored_hash.split(":", 1)
    new_key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return hmac.compare_digest(new_key.hex(), key_hex)


def _verify_totp(secret_b32: str, code: str, window: int = 1) -> bool:
    """Pure-Python RFC 6238 TOTP check for Founder 2FA."""
    if not secret_b32 or not code:
        return False
    clean_code = code.strip()
    if not clean_code.isdigit() or len(clean_code) != 6:
        return False
    try:
        padded = secret_b32.strip().upper().replace(" ", "")
        rem = len(padded) % 8
        if rem:
            padded += "=" * (8 - rem)
        key = base64.b32decode(padded)
        counter = int(time.time() // 30)
        for offset in range(-window, window + 1):
            msg = struct.pack(">Q", counter + offset)
            digest = hmac.new(key, msg, hashlib.sha1).digest()
            pos = digest[-1] & 0x0F
            truncated = struct.unpack(">I", digest[pos:pos + 4])[0] & 0x7FFFFFFF
            expected = f"{truncated % 1000000:06d}"
            if hmac.compare_digest(expected, clean_code):
                return True
    except Exception:
        return False
    return False


def create_jwt(payload: Dict[str, Any], expires_in_seconds: int = 86400) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload_copy = dict(payload)
    payload_copy["exp"] = int(time.time()) + expires_in_seconds
    payload_copy["iat"] = int(time.time())

    def b64url(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")

    hdr_b64 = b64url(json.dumps(header).encode("utf-8"))
    pay_b64 = b64url(json.dumps(payload_copy).encode("utf-8"))
    signing_input = f"{hdr_b64}.{pay_b64}".encode("utf-8")
    sig = hmac.new(config.JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
    sig_b64 = b64url(sig)
    return f"{hdr_b64}.{pay_b64}.{sig_b64}"


def verify_jwt(token: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return False, None
        hdr_b64, pay_b64, sig_b64 = parts

        def b64urldecode(s: str) -> bytes:
            rem = len(s) % 4
            if rem > 0:
                s += "=" * (4 - rem)
            return base64.urlsafe_b64decode(s.encode("utf-8"))

        signing_input = f"{hdr_b64}.{pay_b64}".encode("utf-8")
        expected_sig = hmac.new(config.JWT_SECRET.encode("utf-8"), signing_input, hashlib.sha256).digest()
        provided_sig = b64urldecode(sig_b64)

        if not hmac.compare_digest(expected_sig, provided_sig):
            return False, None

        payload = json.loads(b64urldecode(pay_b64).decode("utf-8"))
        if payload.get("exp", 0) < time.time():
            return False, None

        return True, payload
    except Exception:
        return False, None


def get_optional_principal(authorization: Optional[str] = Header(None)) -> Optional[Dict[str, Any]]:
    if not authorization:
        return None
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization scheme. Expected Bearer token."
        )
    token = authorization.split(" ", 1)[1].strip()
    valid, payload = verify_jwt(token)
    if not valid or not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or tampered authentication token."
        )
    return payload


def require_staff_auth(authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
        valid, payload = verify_jwt(token)
        if not valid or not payload:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid, expired, or tampered authentication token."
            )
        if payload.get("role") != "staff":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: Staff credentials required."
            )
        return payload

    # Demo Mode: DEMO_OPEN=true and DATA_MODE=sample permits demo Founder view
    if DEMO_OPEN and DATA_MODE == "sample":
        return {
            "user_id": "staff_founder",
            "role": "staff",
            "staff_role": "founder",
            "name": FOUNDER_NAME,
            "principal": "demo_principal"
        }

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please provide Bearer token."
    )


def require_staff_roles(allowed_roles: List[str]):
    def _dep(staff: Dict[str, Any] = Depends(require_staff_auth)) -> Dict[str, Any]:
        s_role = staff.get("staff_role", "")
        if s_role == "founder" or s_role in {STAFF_ROLE_ALIAS_MAP.get(r, r) for r in allowed_roles}:
            return staff
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{s_role}' does not have permission for this action."
        )
    return _dep


def normalize_phone(phone: str) -> str:
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if len(digits) == 10:
        return f"+91{digits}"
    if len(digits) == 12 and digits.startswith("91"):
        return f"+{digits}"
    return (phone or "").strip()


def _dispatch_sms_otp(phone: str, otp_code: str) -> Tuple[bool, str]:
    """Dispatches OTP through configured SMS provider; never fakes success in real mode."""
    provider = (config.SMS_PROVIDER or "none").lower()
    if provider == "none":
        return False, "SMS_PROVIDER is not configured."

    try:
        if provider == "fast2sms":
            if not config.SMS_API_KEY:
                return False, "SMS_API_KEY missing for Fast2SMS."
            req = urllib.request.Request(
                "https://www.fast2sms.com/dev/bulkV2",
                data=json.dumps({
                    "route": "dlt" if config.SMS_DLT_TEMPLATE_ID else "otp",
                    "variables_values": otp_code,
                    "numbers": phone.replace("+91", "").replace("+", ""),
                }).encode("utf-8"),
                headers={
                    "authorization": config.SMS_API_KEY,
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                if 200 <= resp.status < 300:
                    return True, "SENT_FAST2SMS"
            return False, "Fast2SMS gateway rejected request."

        if provider == "msg91":
            if not config.SMS_API_KEY:
                return False, "SMS_API_KEY missing for MSG91."
            url = (
                f"https://control.msg91.com/api/v5/otp?"
                f"mobile={urllib.parse.quote(phone.replace('+', ''))}&otp={otp_code}"
            )
            if config.SMS_DLT_TEMPLATE_ID:
                url += f"&template_id={urllib.parse.quote(config.SMS_DLT_TEMPLATE_ID)}"
            req = urllib.request.Request(url, headers={"authkey": config.SMS_API_KEY}, method="POST")
            with urllib.request.urlopen(req, timeout=8) as resp:
                if 200 <= resp.status < 300:
                    return True, "SENT_MSG91"
            return False, "MSG91 gateway rejected request."

        if provider == "webhook" and config.SMS_WEBHOOK_URL:
            req = urllib.request.Request(
                config.SMS_WEBHOOK_URL,
                data=json.dumps({"phone": phone, "otp": otp_code, "sender_id": config.SMS_SENDER_ID}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": f"Bearer {config.SMS_API_KEY}"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                if 200 <= resp.status < 300:
                    return True, "SENT_WEBHOOK"
            return False, "SMS webhook failed."
    except Exception as exc:
        return False, f"SMS gateway error: {exc}"

    return False, f"Unsupported or incomplete SMS provider: {provider}"


class StaffLoginRequest(BaseModel):
    phone: Optional[str] = None
    email: Optional[str] = None
    password: str
    totp_code: Optional[str] = None


@router.post("/staff/login")
def staff_login(req: StaffLoginRequest):
    identifier = (req.email or req.phone or "").strip()
    if not identifier:
        raise HTTPException(status_code=400, detail="Staff email or phone number is required.")

    now_ts = time.time()
    lock_info = FAILED_LOGIN_ATTEMPTS.get(identifier, {"count": 0, "lockout_until": 0})
    if lock_info["lockout_until"] > now_ts:
        rem_min = int((lock_info["lockout_until"] - now_ts) / 60) + 1
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed login attempts. Account locked for {rem_min} minutes."
        )

    with db_session() as conn:
        cursor = conn.cursor()
        norm_phone = normalize_phone(identifier) if "@" not in identifier else identifier
        cursor.execute("""
            SELECT u.*, sp.staff_role, sp.department, sp.permissions
            FROM users u
            JOIN staff_profiles sp ON u.id = sp.user_id
            WHERE u.role = 'staff' AND (lower(u.email) = lower(?) OR u.phone = ? OR u.phone = ?);
        """, (identifier, identifier, norm_phone))
        staff = cursor.fetchone()

        login_failed = False
        if not staff:
            login_failed = True
        else:
            stored_hash = staff["password_hash"] or ""
            sha256_legacy = hashlib.sha256(req.password.encode("utf-8")).hexdigest()
            if verify_password(req.password, stored_hash) or hmac.compare_digest(sha256_legacy, stored_hash):
                login_failed = False
            elif DATA_MODE == "sample" and DEMO_OPEN and bool(os.environ.get("KISANAI_DEMO_PASSWORD")) and hmac.compare_digest(req.password, os.environ["KISANAI_DEMO_PASSWORD"]):
                login_failed = False
            else:
                login_failed = True

            # Require Founder 2FA in real mode when TOTP secret is configured
            if not login_failed and DATA_MODE == "real" and staff["staff_role"] == "founder":
                secret = staff["two_factor_secret"] or FOUNDER_TOTP_SECRET
                if secret and not _verify_totp(secret, req.totp_code or ""):
                    login_failed = True

        if login_failed:
            lock_info["count"] += 1
            if lock_info["count"] >= 5:
                lock_info["lockout_until"] = now_ts + 900
                FAILED_LOGIN_ATTEMPTS[identifier] = lock_info
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many failed attempts. Account locked for 15 minutes."
                )
            FAILED_LOGIN_ATTEMPTS[identifier] = lock_info
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials or 2FA code. Please verify your login details."
            )

        if identifier in FAILED_LOGIN_ATTEMPTS:
            del FAILED_LOGIN_ATTEMPTS[identifier]

        token = create_jwt({
            "user_id": staff["id"],
            "role": "staff",
            "staff_role": staff["staff_role"],
            "name": staff["name"],
            "department": staff["department"]
        })

        record_audit_log(
            cursor, "STAFF_LOGIN", staff["id"], "staff", f"users/{staff['id']}",
            f"Staff member {staff['name']} logged in ({staff['staff_role']})"
        )

        return {
            "token": token,
            "user": {
                "id": staff["id"],
                "name": staff["name"],
                "email": staff["email"],
                "role": "staff",
                "staff_role": staff["staff_role"],
                "department": staff["department"],
                "permissions": json.loads(staff["permissions"])
            }
        }


@router.get("/demo-session")
def get_demo_staff_session(role: str = Query("founder")):
    """Issues a short-lived sample-mode JWT for the requested staff workstation. Strictly blocked when DEMO_OPEN=false or DATA_MODE=real."""
    if not (DEMO_OPEN and DATA_MODE == "sample"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo session switcher is disabled when DEMO_OPEN=false or DATA_MODE=real."
        )
    canonical_staff_role = "field_verification_officer" if role == "ai_review" else STAFF_ROLE_ALIAS_MAP.get(role)
    if not canonical_staff_role:
        raise HTTPException(status_code=400, detail="Unknown staff demo role")
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.*, sp.staff_role, sp.department, sp.permissions
            FROM users u
            JOIN staff_profiles sp ON u.id = sp.user_id
            WHERE u.role = 'staff' AND sp.staff_role = ?
            LIMIT 1;
        """, (canonical_staff_role,))
        staff = cursor.fetchone()
        if not staff:
            raise HTTPException(status_code=404, detail="Staff demo profile not found")

        session_role = "ai_review" if role == "ai_review" else staff["staff_role"]
        token = create_jwt({
            "user_id": staff["id"],
            "role": "staff",
            "staff_role": session_role,
            "name": staff["name"],
            "department": staff["department"]
        })
        return {
            "token": token,
            "demo_open": DEMO_OPEN,
            "data_mode": DATA_MODE,
            "user": {
                "id": staff["id"],
                "name": staff["name"],
                "email": staff["email"],
                "role": "staff",
                "staff_role": session_role,
                "department": staff["department"],
                "permissions": json.loads(staff["permissions"])
            }
        }


class MobileRegisterRequest(BaseModel):
    name: str
    phone: str
    password: str
    role: str = "farmer"  # farmer | buyer | delivery_partner
    preferred_language: str = "en"
    email: Optional[str] = ""
    location_id: str = "loc_udumalpet"
    state: Optional[str] = "Tamil Nadu"
    district: str = "Coimbatore"
    block_taluk: Optional[str] = ""
    village: str = "Ukkadam"
    address: Optional[str] = ""
    # Farmer fields
    farm_name: Optional[str] = ""
    farm_size_acres: float = 2.0
    land_unit: Optional[str] = "acres"
    crops_grown: Optional[str] = ""
    irrigation_type: Optional[str] = ""
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    bank_account: Optional[str] = None
    bank_ifsc: Optional[str] = None
    upi_id: Optional[str] = None
    # Buyer fields
    buyer_type: Optional[str] = "retailer"
    buyer_type_other: Optional[str] = ""
    business_name: Optional[str] = ""
    business_reg_no: Optional[str] = ""
    gstin: Optional[str] = ""
    usual_crops: Optional[str] = ""
    monthly_volume_kg: float = 500.0
    # Delivery fields
    partner_type: Optional[str] = "own_vehicle"
    vehicle_category: Optional[str] = "mini_goods_carrier"
    vehicle_type: Optional[str] = "Mini Goods Carrier"
    vehicle_type_other: Optional[str] = ""
    vehicle_specs: Optional[str] = ""
    plate_number: Optional[str] = ""
    capacity_kg: float = 1500.0
    has_cold_chain: bool = False
    driving_licence: Optional[str] = ""
    rc_number: Optional[str] = ""
    insurance: Optional[str] = ""
    permit_number: Optional[str] = ""
    experience_years: int = 2
    districts_covered: Optional[str] = "Coimbatore, Tiruppur"
    availability_hours: Optional[str] = "06:00 AM - 09:00 PM"
    # Documents & workflow
    id_type: Optional[str] = "Aadhaar"
    id_number_last4: Optional[str] = ""
    documents: Optional[List[Dict[str, str]]] = None
    emergency_contact: Optional[str] = ""
    selfie_ref: Optional[str] = None
    consent_given: bool = True
    otp_code: Optional[str] = None
    otp_verification_token: Optional[str] = None
    verification_stage: Optional[str] = None


def _default_reviewer_for_role(role: str) -> Tuple[str, str]:
    if role == "farmer":
        return "staff_ops", "ops_manager"
    return "staff_ops", "ops_manager"


def parse_correction_fields(raw_val: Any) -> List[str]:
    if isinstance(raw_val, list):
        return [str(x) for x in raw_val if x is not None and str(x).strip()]
    if isinstance(raw_val, str) and raw_val.strip():
        try:
            parsed = json.loads(raw_val)
            if isinstance(parsed, list):
                return [str(x) for x in parsed if x is not None and str(x).strip()]
        except Exception:
            return [s.strip() for s in raw_val.split(",") if s.strip()]
    return []


def enrich_user_dict(user_obj: Dict[str, Any]) -> Dict[str, Any]:
    user_obj.pop("password_hash", None)
    user_obj.pop("two_factor_secret", None)
    user_obj["correction_fields"] = parse_correction_fields(user_obj.get("correction_fields"))
    reason = user_obj.get("kyc_rejection_reason") or user_obj.get("rejection_reason") or ""
    user_obj["kyc_rejection_reason"] = reason
    return user_obj


@router.post("/register")
async def register_mobile_user(req: MobileRegisterRequest):
    if req.role not in MOBILE_ALLOWED_ROLES:
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Mobile registration is strictly restricted to farmer, buyer, and delivery_partner."
        )
    if len((req.name or "").strip()) < 2:
        raise HTTPException(status_code=400, detail="Full name must be at least 2 characters.")
    if len((req.password or "").strip()) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    if not req.consent_given:
        raise HTTPException(status_code=400, detail="Terms & verification consent is required to register.")

    clean_phone = normalize_phone(req.phone)
    digits = "".join(ch for ch in clean_phone if ch.isdigit())
    if len(digits) < 10:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit phone number.")

    if req.role == "farmer":
        if req.farm_size_acres <= 0:
            raise HTTPException(status_code=400, detail="Landholding size must be greater than zero.")
    elif req.role == "buyer":
        btype = (req.buyer_type or "retailer").strip().lower()
        if btype == "other" and not (req.buyer_type_other or "").strip():
            raise HTTPException(status_code=400, detail="Please specify the buyer type when 'Other' is selected.")
    elif req.role == "delivery_partner":
        vcat = (req.vehicle_category or req.vehicle_type or "").strip().lower().replace(" ", "_")
        vtype_raw = (req.vehicle_type or "").strip().lower()
        if (vcat == "other" or vtype_raw == "other") and not (req.vehicle_type_other or "").strip():
            raise HTTPException(
                status_code=400,
                detail="Custom vehicle description is mandatory when selecting 'Other' as vehicle option."
            )
        if req.capacity_kg <= 0:
            raise HTTPException(status_code=400, detail="Vehicle payload capacity must be greater than zero.")

    now = datetime.now(timezone.utc).isoformat()
    uid = f"{req.role[:3]}_{uuid.uuid4().hex[:8]}"
    app_ref = f"APP-{req.role[:3].upper()}-{datetime.now(timezone.utc).year}-{uuid.uuid4().hex[:5].upper()}"
    pw_hash = hash_password(req.password.strip())
    rev_id, rev_role = _default_reviewer_for_role(req.role)

    has_docs = bool(req.documents and len(req.documents) > 0) or bool(req.id_number_last4) or bool(req.driving_licence)

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, role FROM users WHERE phone = ?;", (clean_phone,))
        existing = cursor.fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="An account with this phone number is already registered.")

        # Determine phone verification state honestly (never fake verified status)
        phone_verified_flag = 0
        phone_verification_method = "unverified"
        if req.otp_verification_token:
            tok_ok, tok_payload = verify_jwt(req.otp_verification_token.strip())
            if (
                not tok_ok
                or not tok_payload
                or tok_payload.get("purpose") != "register_phone_verify"
                or tok_payload.get("phone") != clean_phone
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Phone OTP verification expired or does not match phone number. Please verify OTP again."
                )
            tok_method = str(tok_payload.get("method") or "sms").lower()
            if DATA_MODE == "real" and tok_method != "sms":
                raise HTTPException(
                    status_code=400,
                    detail="Demo OTP tokens cannot be used in real production mode."
                )
            phone_verified_flag = 1
            phone_verification_method = tok_method
        elif req.otp_code:
            otp_str = req.otp_code.strip()
            if DATA_MODE == "real":
                if otp_str in ["123456", "4821", "1923"]:
                    raise HTTPException(status_code=400, detail="Demo OTP codes are disabled in real mode.")
                provided_hash = hashlib.sha256(f"{clean_phone}:{otp_str}".encode("utf-8")).hexdigest()
                cursor.execute(
                    "SELECT * FROM otp_records WHERE phone = ? AND consumed = 0 ORDER BY created_at DESC LIMIT 1;",
                    (clean_phone,)
                )
                rec = cursor.fetchone()
                if not rec:
                    raise HTTPException(status_code=400, detail="No active OTP found. Please request a new OTP.")
                if rec["attempts"] >= 5:
                    raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded. Request a new OTP.")
                if datetime.now(timezone.utc).isoformat() > rec["expires_at"]:
                    raise HTTPException(status_code=400, detail="OTP has expired. Please request a new OTP.")
                if rec["otp_hash"] != provided_hash:
                    cursor.execute("UPDATE otp_records SET attempts = attempts + 1 WHERE id = ?;", (rec["id"],))
                    conn.commit()
                    raise HTTPException(status_code=400, detail="Invalid OTP code.")
                cursor.execute("UPDATE otp_records SET consumed = 1 WHERE id = ?;", (rec["id"],))
                phone_verified_flag = 1
                phone_verification_method = "sms"
            else:
                if otp_str in ["123456", "4821", "1923"]:
                    phone_verified_flag = 1
                    phone_verification_method = "demo_otp"
                else:
                    provided_hash = hashlib.sha256(f"{clean_phone}:{otp_str}".encode("utf-8")).hexdigest()
                    cursor.execute(
                        "SELECT * FROM otp_records WHERE phone = ? AND consumed = 0 ORDER BY created_at DESC LIMIT 1;",
                        (clean_phone,)
                    )
                    rec = cursor.fetchone()
                    if not rec or rec["otp_hash"] != provided_hash:
                        raise HTTPException(status_code=400, detail="Invalid OTP code.")
                    cursor.execute("UPDATE otp_records SET consumed = 1 WHERE id = ?;", (rec["id"],))
                    phone_verified_flag = 1
                    phone_verification_method = "demo_otp"

        req_stage = (req.verification_stage or "").strip().upper()
        if DATA_MODE == "real" and not phone_verified_flag and req_stage not in ("DRAFT", "OTP_PENDING"):
            raise HTTPException(
                status_code=400,
                detail="PHONE_OTP_REQUIRED: Phone verification via SMS OTP is mandatory before creating an account."
            )

        if req_stage in VALID_KYC_STATES and req_stage != "APPROVED":
            if DATA_MODE == "real" and not phone_verified_flag and req_stage not in ("DRAFT", "OTP_PENDING"):
                initial_kyc_status = "OTP_PENDING"
            else:
                initial_kyc_status = req_stage
        else:
            initial_kyc_status = "UNDER_REVIEW" if has_docs else ("PHONE_VERIFIED" if phone_verified_flag else "OTP_PENDING")

        is_sample_flag = 1 if DATA_MODE == "sample" else 0
        user_email = (req.email or "").strip() or f"{uid}@kisanai.app"
        cursor.execute("""
            INSERT INTO users (
                id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active,
                application_ref, assigned_reviewer_id, assigned_reviewer_role, consent_given,
                state, district_anchor, password_hash, preferred_language, selfie_ref, emergency_contact,
                is_sample, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """.replace("district_anchor", "block_taluk"), (
            uid, clean_phone, req.name.strip(), user_email, req.role,
            initial_kyc_status, phone_verified_flag, app_ref, rev_id, rev_role, 1 if req.consent_given else 0,
            req.state or "Tamil Nadu", req.block_taluk or req.district, pw_hash, req.preferred_language,
            req.selfie_ref, req.emergency_contact, is_sample_flag, now, now
        ))

        if req.role == "farmer":
            cursor.execute("""
                INSERT INTO farmer_profiles (
                    user_id, farm_name, farm_size_acres, district, village, location_id,
                    gps_latitude, gps_longitude, bank_account, bank_ifsc, upi_id, irrigation_type,
                    state, block_taluk, land_unit, crops_grown
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                uid, req.farm_name or f"{req.name.strip()}'s Farm", req.farm_size_acres,
                req.district or "Coimbatore", req.village or "Ukkadam", req.location_id,
                req.gps_latitude or 10.9930, req.gps_longitude or 76.9600,
                req.bank_account, req.bank_ifsc, req.upi_id, req.irrigation_type,
                req.state or "Tamil Nadu", req.block_taluk or "", req.land_unit or "acres", req.crops_grown or ""
            ))
        elif req.role == "buyer":
            cursor.execute("""
                INSERT INTO buyer_profiles (
                    user_id, business_name, gstin, delivery_location_id, address,
                    buyer_type, buyer_type_other, business_reg_no, state, district,
                    usual_crops, monthly_volume_kg, latitude, longitude
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                uid, req.business_name or req.name.strip(), req.gstin, req.location_id,
                req.address or req.district, (req.buyer_type or "retailer").lower(),
                req.buyer_type_other or "", req.business_reg_no or "", req.state or "Tamil Nadu",
                req.district or "Coimbatore", req.usual_crops, req.monthly_volume_kg,
                req.gps_latitude, req.gps_longitude
            ))
        elif req.role == "delivery_partner":
            veh_id = f"veh_{uid}"
            resolved_vtype = (
                req.vehicle_type_other.strip()
                if ((req.vehicle_category or "").lower() == "other" or (req.vehicle_type or "").lower() == "other")
                else (req.vehicle_type or "Mini Goods Carrier")
            )
            plate = (req.plate_number or f"TN-38-{uuid.uuid4().hex[:4].upper()}").strip().upper()
            cursor.execute("""
                INSERT INTO vehicles (
                    id, partner_id, vehicle_type, vehicle_category, vehicle_type_other,
                    plate_number, capacity_kg, has_cold_chain, permit_number, insurance_number, specs, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1);
            """, (
                veh_id, uid, resolved_vtype, req.vehicle_category or resolved_vtype,
                req.vehicle_type_other or "", plate, req.capacity_kg,
                1 if req.has_cold_chain else 0, req.permit_number or "", req.insurance or "", req.vehicle_specs or ""
            ))
            cursor.execute("""
                INSERT INTO delivery_profiles (
                    user_id, vehicle_id, driving_licence, rc_number, insurance,
                    is_online, rating, active_orders_count, total_deliveries, partner_type,
                    experience_years, districts_covered, state, district, address,
                    vehicle_category, vehicle_type_other, vehicle_specs, permit_number, availability_hours,
                    support_call_status
                ) VALUES (?, ?, ?, ?, ?, 0, 5.0, 0, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING');
            """, (
                uid, veh_id, req.driving_licence, req.rc_number, req.insurance,
                req.partner_type or "own_vehicle", req.experience_years, req.districts_covered,
                req.state or "Tamil Nadu", req.district or "Coimbatore", req.address or "",
                req.vehicle_category or resolved_vtype, req.vehicle_type_other or "",
                req.vehicle_specs or "", req.permit_number or "", req.availability_hours or "Flexible"
            ))

        # Persist submitted documents into verification_documents
        if req.id_number_last4:
            doc_id = f"doc_{uuid.uuid4().hex[:10]}"
            cursor.execute("""
                INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                VALUES (?, ?, 'ID_PROOF', ?, ?, 'SUBMITTED', ?);
            """, (doc_id, uid, f"{req.id_type or 'ID'} ****{req.id_number_last4[-4:]}", f"/api/v1/kyc/documents/{doc_id}", now))

        if req.documents:
            for d in req.documents:
                doc_id = f"doc_{uuid.uuid4().hex[:10]}"
                d_type = d.get("doc_type", "ID_PROOF")
                masked = d.get("masked_number", "")
                f_ref = d.get("file_ref") or f"/api/v1/kyc/documents/{doc_id}"
                cursor.execute("""
                    INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                    VALUES (?, ?, ?, ?, ?, 'SUBMITTED', ?);
                """, (doc_id, uid, d_type, masked, f_ref, now))

        # Wallet initialized to 0.0 (never fabricated)
        cursor.execute("""
            INSERT INTO wallets (id, user_id, balance, pending_withdrawal, updated_at)
            VALUES (?, ?, 0.0, 0.0, ?);
        """, (f"wal_{uid}", uid, now))

        cursor.execute("""
            INSERT INTO verification_reviews (
                id, user_id, user_role, action, reviewer_id, reviewer_role,
                previous_status, new_status, notes, created_at
            ) VALUES (?, ?, ?, 'APPLICATION_SUBMITTED', ?, ?, 'DRAFT', ?, ?, ?);
        """, (f"rev_{uuid.uuid4().hex[:10]}", uid, req.role, uid, req.role, initial_kyc_status, f"Application {app_ref} created", now))

        record_audit_log(
            cursor, "USER_REGISTERED", uid, req.role, f"users/{uid}",
            f"Registered {req.role} '{req.name.strip()}' ({initial_kyc_status}, phone={phone_verification_method}, ref={app_ref})"
        )
        record_notification(
            cursor, uid, req.role,
            "Application Received",
            f"Ref {app_ref}: Status is {initial_kyc_status.replace('_', ' ').title()}.",
            "registration"
        )

        cursor.execute("SELECT * FROM users WHERE id = ?;", (uid,))
        user = enrich_user_dict(dict(cursor.fetchone()))

    await broadcast_event("user_registered", {
        "user_id": uid,
        "role": req.role,
        "name": req.name.strip(),
        "kyc_status": initial_kyc_status,
        "application_ref": app_ref,
        "is_sample": bool(is_sample_flag),
    })

    token = create_jwt({
        "user_id": uid,
        "role": req.role,
        "phone": clean_phone,
        "name": req.name.strip()
    })
    return {
        "status": "success",
        "token": token,
        "application_ref": app_ref,
        "phone_verified": bool(phone_verified_flag),
        "phone_verification_method": phone_verification_method,
        "user": user,
        "data_mode": DATA_MODE,
        "demo_open": DEMO_OPEN
    }


class ResubmitVerificationRequest(BaseModel):
    user_id: Optional[str] = None
    name: Optional[str] = None
    district: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None
    farm_name: Optional[str] = None
    farm_size_acres: Optional[float] = None
    crops_grown: Optional[str] = None
    business_name: Optional[str] = None
    buyer_type: Optional[str] = None
    buyer_type_other: Optional[str] = None
    gstin: Optional[str] = None
    vehicle_category: Optional[str] = None
    vehicle_type: Optional[str] = None
    vehicle_type_other: Optional[str] = None
    plate_number: Optional[str] = None
    driving_licence: Optional[str] = None
    rc_number: Optional[str] = None
    insurance: Optional[str] = None
    note: Optional[str] = "Applicant updated details and resubmitted for verification."
    documents: Optional[List[Dict[str, str]]] = None


@router.post("/resubmit-verification")
async def resubmit_verification(
    req: ResubmitVerificationRequest,
    principal: Optional[Dict[str, Any]] = Depends(get_optional_principal)
):
    uid = req.user_id or (principal.get("user_id") if principal else None)
    if not uid:
        raise HTTPException(status_code=400, detail="user_id is required.")
    if principal and principal.get("role") != "staff" and principal.get("user_id") != uid:
        raise HTTPException(status_code=403, detail="Cannot modify another applicant's verification record.")

    now = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?;", (uid,))
        u = cursor.fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="Applicant account not found.")
        if u["kyc_status"] in ("REJECTED", "SUSPENDED"):
            raise HTTPException(
                status_code=403,
                detail=f"Account status '{u['kyc_status']}' cannot be self-resubmitted. Contact Support."
            )

        prev_status = u["kyc_status"]
        new_status = "PENDING_VERIFICATION"
        cursor.execute("""
            UPDATE users
            SET name = COALESCE(?, name),
                kyc_status = ?,
                is_verified = 0,
                rejection_reason = NULL,
                correction_fields = NULL,
                updated_at = ?
            WHERE id = ?;
        """, (req.name, new_status, now, uid))

        if u["role"] == "farmer":
            cursor.execute("""
                UPDATE farmer_profiles
                SET farm_name = COALESCE(?, farm_name),
                    farm_size_acres = COALESCE(?, farm_size_acres),
                    district = COALESCE(?, district),
                    village = COALESCE(?, village),
                    crops_grown = COALESCE(?, crops_grown)
                WHERE user_id = ?;
            """, (req.farm_name, req.farm_size_acres, req.district, req.village, req.crops_grown, uid))
        elif u["role"] == "buyer":
            if (req.buyer_type or "").lower() == "other" and not (req.buyer_type_other or "").strip():
                raise HTTPException(status_code=400, detail="Custom buyer type description required for 'Other'.")
            cursor.execute("""
                UPDATE buyer_profiles
                SET business_name = COALESCE(?, business_name),
                    buyer_type = COALESCE(?, buyer_type),
                    buyer_type_other = COALESCE(?, buyer_type_other),
                    gstin = COALESCE(?, gstin),
                    address = COALESCE(?, address),
                    district = COALESCE(?, district)
                WHERE user_id = ?;
            """, (req.business_name, req.buyer_type, req.buyer_type_other, req.gstin, req.address, req.district, uid))
        elif u["role"] == "delivery_partner":
            if ((req.vehicle_category or "").lower() == "other" or (req.vehicle_type or "").lower() == "other") and not (req.vehicle_type_other or "").strip():
                raise HTTPException(status_code=400, detail="Custom vehicle description required for 'Other'.")
            cursor.execute("""
                UPDATE delivery_profiles
                SET vehicle_category = COALESCE(?, vehicle_category),
                    vehicle_type_other = COALESCE(?, vehicle_type_other),
                    driving_licence = COALESCE(?, driving_licence),
                    rc_number = COALESCE(?, rc_number),
                    insurance = COALESCE(?, insurance)
                WHERE user_id = ?;
            """, (req.vehicle_category, req.vehicle_type_other, req.driving_licence, req.rc_number, req.insurance, uid))
            if req.vehicle_type or req.plate_number or req.vehicle_category:
                cursor.execute("""
                    UPDATE vehicles
                    SET vehicle_type = COALESCE(?, vehicle_type),
                        vehicle_category = COALESCE(?, vehicle_category),
                        vehicle_type_other = COALESCE(?, vehicle_type_other),
                        plate_number = COALESCE(?, plate_number)
                    WHERE partner_id = ?;
                """, (req.vehicle_type, req.vehicle_category, req.vehicle_type_other, req.plate_number, uid))

        if req.documents:
            for d in req.documents:
                doc_id = f"doc_{uuid.uuid4().hex[:10]}"
                cursor.execute("""
                    INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                    VALUES (?, ?, ?, ?, ?, 'SUBMITTED', ?);
                """, (doc_id, uid, d.get("doc_type", "CORRECTION_DOC"), d.get("masked_number", ""), d.get("file_ref") or f"/api/v1/kyc/documents/{doc_id}", now))

        cursor.execute("""
            INSERT INTO verification_reviews (
                id, user_id, user_role, action, reviewer_id, reviewer_role,
                previous_status, new_status, notes, created_at
            ) VALUES (?, ?, ?, 'RESUBMITTED', ?, ?, ?, ?, ?, ?);
        """, (f"rev_{uuid.uuid4().hex[:10]}", uid, u["role"], uid, u["role"], prev_status, new_status, req.note or "Applicant resubmitted", now))

        record_audit_log(cursor, "VERIFICATION_RESUBMITTED", uid, u["role"], f"users/{uid}", f"{prev_status} -> {new_status}: {req.note}")
        record_notification(cursor, uid, u["role"], "Corrections Submitted", "Your updated verification application is back in queue.", "kyc_update")

        cursor.execute("SELECT * FROM users WHERE id = ?;", (uid,))
        updated = enrich_user_dict(dict(cursor.fetchone()))
    await broadcast_event("verification_resubmitted", {"user_id": uid, "status": new_status})
    return {"status": "success", "user": updated, "kyc_status": new_status}


class MobilePasswordLoginRequest(BaseModel):
    phone: str
    password: str
    role: Optional[str] = None


@router.post("/login")
def login_mobile_user(req: MobilePasswordLoginRequest):
    clean_phone = normalize_phone(req.phone)
    now_ts = time.time()
    lock_info = FAILED_LOGIN_ATTEMPTS.get(clean_phone, {"count": 0, "lockout_until": 0})
    if lock_info["lockout_until"] > now_ts:
        rem_min = int((lock_info["lockout_until"] - now_ts) / 60) + 1
        raise HTTPException(status_code=429, detail=f"Too many failed attempts. Try again in {rem_min} minute(s).")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE phone = ? OR phone = ?;", (clean_phone, req.phone.strip()))
        user_row = cursor.fetchone()
        if not user_row:
            raise HTTPException(status_code=404, detail="Account not found for this phone number. Please register first.")

        if user_row["role"] == "staff":
            raise HTTPException(status_code=403, detail="Staff accounts cannot log in inside the mobile app.")

        if req.role and user_row["role"] != req.role:
            raise HTTPException(status_code=403, detail=f"This number is registered as '{user_row['role']}', not '{req.role}'.")

        stored_hash = user_row["password_hash"] or ""
        if not stored_hash:
            if DATA_MODE == "sample" and DEMO_OPEN and bool(os.environ.get("KISANAI_DEMO_PASSWORD")) and hmac.compare_digest(req.password, os.environ["KISANAI_DEMO_PASSWORD"]):
                pass
            else:
                raise HTTPException(status_code=401, detail="Password login is not configured for this account. Use OTP login.")
        elif not verify_password(req.password, stored_hash):
            lock_info["count"] += 1
            if lock_info["count"] >= 5:
                lock_info["lockout_until"] = now_ts + 900
            FAILED_LOGIN_ATTEMPTS[clean_phone] = lock_info
            raise HTTPException(status_code=401, detail="Incorrect password or mobile number.")

        if clean_phone in FAILED_LOGIN_ATTEMPTS:
            del FAILED_LOGIN_ATTEMPTS[clean_phone]

        user = enrich_user_dict(dict(user_row))

    token = create_jwt({
        "user_id": user["id"],
        "role": user["role"],
        "phone": user["phone"],
        "name": user["name"]
    })
    return {
        "status": "success",
        "token": token,
        "user": user,
        "data_mode": DATA_MODE,
        "demo_open": DEMO_OPEN
    }
