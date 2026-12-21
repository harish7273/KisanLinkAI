import os
import json
import uuid
import asyncio
import hashlib
import secrets
import threading
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from .config import APP_ENV, DEMO_OPEN, DATA_MODE, FOUNDER_NAME, FOUNDER_PHONE, API_PORT, SMS_PROVIDER
from .database import db_session, init_db, is_turso_enabled
from .state_machine import (
    transition_order, record_audit_log, record_notification,
    STATE_DEMAND_POSTED, STATE_ACCEPTED, STATE_PARTNER_ASSIGNED,
    STATE_READY_FOR_PICKUP, STATE_IN_TRANSIT, STATE_DELIVERED, STATE_SETTLED, STATE_CANCELLED, STATE_DISPUTED
)
from .seed import seed_database
from .integrity import check_integrity
from .kyc import router as kyc_router
from .support import router as support_router
from .auth import (
    router as auth_router, require_staff_auth, create_jwt, normalize_phone,
    _dispatch_sms_otp, _default_reviewer_for_role, enrich_user_dict,
    VEHICLE_OPTIONS, VALID_KYC_STATES
)
from .events import event_subscribers, broadcast_event
from .quality import router as quality_router
from .delivery_trust import router as delivery_trust_router
from .integrity_engine import router as integrity_router
from .logistics_auctions import router as logistics_auctions_router
from .marketplace import router as marketplace_router

_DEMO_RESET_LOCK = threading.Lock()
_BOOTSTRAP_LOCK = threading.Lock()
_BOOTSTRAPPED = False

app = FastAPI(
    title="KisanAI Unified Cloud API",
    description="Authoritative backend for KisanAI Farmer, Buyer, Delivery apps & Enterprise Admin Dashboard",
    version="2.5.0"
)

def _ensure_ready():
    global _BOOTSTRAPPED
    if _BOOTSTRAPPED and not os.environ.get("KISANAI_DB_PATH"):
        return
    with _BOOTSTRAP_LOCK:
        init_db()
        if DATA_MODE == "sample":
            try:
                with db_session() as conn:
                    cnt = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
                if cnt == 0:
                    seed_database()
            except Exception:
                pass
        _BOOTSTRAPPED = True

if not os.environ.get("VERCEL"):
    init_db()

@app.on_event("startup")
def ensure_sample_bootstrap():
    """Populate sample data once if running in sample mode against a fresh DB container."""
    _ensure_ready()
    from .market_history import start_market_sync
    start_market_sync()

# CORS configuration for GitHub Pages and cloud clients
from .assisted import router as assisted_router
from .market_history import router as market_history_router
app.include_router(assisted_router)
app.include_router(market_history_router)
app.include_router(kyc_router)
app.include_router(support_router)
app.include_router(auth_router)
app.include_router(quality_router)
app.include_router(delivery_trust_router)
app.include_router(integrity_router)
app.include_router(logistics_auctions_router)
app.include_router(marketplace_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    if not _BOOTSTRAPPED:
        _ensure_ready()
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response

# Realtime pub/sub helpers imported cleanly from .events

# ============================================================
# HEALTH & VERSION
# ============================================================

@app.get("/")
def root_service_info():
    return {
        "service": "KisanAI Unified Cloud API",
        "brand": "KisanAI",
        "status": "healthy",
        "app_env": APP_ENV,
        "data_mode": DATA_MODE,
        "demo_open": DEMO_OPEN,
        "health_url": "/health",
        "docs_url": "/docs",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/health")
def health_check():
    db_ready = False
    try:
        with db_session() as conn:
            conn.execute("SELECT 1;").fetchone()
            db_ready = True
    except Exception:
        db_ready = False
    return JSONResponse(status_code=200 if db_ready else 503, content={
        "status": "healthy" if db_ready else "degraded",
        "db_ready": db_ready,
        "storage_backend": "turso" if is_turso_enabled() else "sqlite",
        "app_env": APP_ENV,
        "demo_open": DEMO_OPEN,
        "data_mode": DATA_MODE,
        "sms_provider": SMS_PROVIDER,
        "sms_configured": bool(SMS_PROVIDER and SMS_PROVIDER.lower() != "none"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "brand": "KisanAI"
    })

@app.get("/version")
def version_info():
    return {
        "version": "2.1.0",
        "build": 20261108,
        "name": "KisanAI Enterprise Core",
        "min_mobile_version": "2.0.0"
    }

# ============================================================
# AUTHENTICATION & SESSIONS
# ============================================================

class OtpRequest(BaseModel):
    phone: str
    role: str = "farmer" # farmer | buyer | delivery_partner

class OtpVerifyRequest(BaseModel):
    phone: str
    otp: str
    name: Optional[str] = None
    role: Optional[str] = "farmer"

@app.post("/api/v1/auth/otp/send")
async def send_otp(req: OtpRequest):
    if req.role not in ["farmer", "buyer", "delivery_partner"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Mobile OTP is restricted to farmer, buyer, and delivery_partner."
        )

    clean_phone = normalize_phone(req.phone)
    otp_code = f"{100000 + secrets.randbelow(900000)}"
    otp_hash = hashlib.sha256(f"{clean_phone}:{otp_code}".encode("utf-8")).hexdigest()
    now_dt = datetime.now(timezone.utc)
    expires_at = (now_dt + timedelta(minutes=5)).isoformat()
    provider_status = "SAMPLE_MODE"

    if DATA_MODE == "real":
        ok, status_msg = _dispatch_sms_otp(clean_phone, otp_code)
        if not ok:
            raise HTTPException(
                status_code=503,
                detail=f"SMS_PROVIDER_UNCONFIGURED: Cannot send real OTP ({status_msg}). Configure SMS_PROVIDER & SMS_API_KEY in .env."
            )
        provider_status = status_msg

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE otp_records SET consumed = 1 WHERE phone = ? AND consumed = 0;",
            (clean_phone,)
        )
        cursor.execute("""
            INSERT INTO otp_records (id, phone, role, otp_hash, purpose, attempts, expires_at, consumed, provider_status, created_at)
            VALUES (?, ?, ?, ?, 'LOGIN', 0, ?, 0, ?, ?);
        """, (f"otp_{uuid.uuid4().hex[:10]}", clean_phone, req.role, otp_hash, expires_at, provider_status, now_dt.isoformat()))

    return {
        "status": "success",
        "message": f"OTP sent to {clean_phone}",
        "provider_status": provider_status,
        "data_mode": DATA_MODE,
        "expires_in_seconds": 300,
        "dev_otp": otp_code if DATA_MODE == "sample" else None,
        "demo_hint": "In demo/sample mode, OTP 123456 (or generated demo code) is accepted." if DATA_MODE == "sample" else None
    }


@app.post("/api/v1/auth/otp/check")
async def check_registration_otp(req: OtpVerifyRequest):
    """Verify phone OTP for registration without creating a premature user row."""
    if req.role not in ["farmer", "buyer", "delivery_partner"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Mobile OTP is restricted to farmer, buyer, and delivery_partner."
        )

    clean_phone = normalize_phone(req.phone)
    otp_str = (req.otp or "").strip()
    if len(otp_str) < 4:
        raise HTTPException(status_code=400, detail="Please enter the verification OTP code.")

    provided_hash = hashlib.sha256(f"{clean_phone}:{otp_str}".encode("utf-8")).hexdigest()
    verification_method = "sms"

    if DATA_MODE == "real":
        if otp_str in ["123456", "4821", "1923"]:
            raise HTTPException(status_code=400, detail="Demo OTP codes are disabled in real production mode.")
        with db_session() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM otp_records
                WHERE phone = ? AND consumed = 0
                ORDER BY created_at DESC LIMIT 1;
            """, (clean_phone,))
            rec = cursor.fetchone()
            if not rec:
                raise HTTPException(status_code=400, detail="No active SMS OTP found. Please tap Send OTP first.")
            if rec["attempts"] >= 5:
                raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded. Request a new OTP.")
            if datetime.now(timezone.utc).isoformat() > rec["expires_at"]:
                raise HTTPException(status_code=400, detail="OTP has expired. Please request a new OTP.")
            if rec["otp_hash"] != provided_hash:
                cursor.execute("UPDATE otp_records SET attempts = attempts + 1 WHERE id = ?;", (rec["id"],))
                conn.commit()
                raise HTTPException(status_code=400, detail="Invalid OTP code.")
            cursor.execute("UPDATE otp_records SET consumed = 1 WHERE id = ?;", (rec["id"],))
        verification_method = "sms"
    else:
        is_demo_otp = otp_str in ["123456", "4821", "1923"]
        if not is_demo_otp:
            with db_session() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM otp_records
                    WHERE phone = ? AND consumed = 0
                    ORDER BY created_at DESC LIMIT 1;
                """, (clean_phone,))
                rec = cursor.fetchone()
                if not rec:
                    raise HTTPException(status_code=400, detail="Invalid OTP code. Tap Send OTP or use demo test code 123456.")
                if rec["otp_hash"] != provided_hash:
                    raise HTTPException(status_code=400, detail="Invalid OTP code.")
                cursor.execute("UPDATE otp_records SET consumed = 1 WHERE id = ?;", (rec["id"],))
        verification_method = "demo_otp"

    token = create_jwt({
        "purpose": "register_phone_verify",
        "phone": clean_phone,
        "role": req.role,
        "method": verification_method,
        "data_mode": DATA_MODE,
    }, expires_in_seconds=900)

    return {
        "status": "success",
        "verified": True,
        "phone": clean_phone,
        "verification_method": verification_method,
        "data_mode": DATA_MODE,
        "otp_verification_token": token,
    }


@app.post("/api/v1/auth/otp/verify")
async def verify_otp(req: OtpVerifyRequest):
    # Rule 2.3: Mobile registration is restricted to Farmer, Buyer, Delivery Partner (No staff in mobile app)
    if req.role not in ["farmer", "buyer", "delivery_partner"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role. Mobile app accounts are strictly restricted to farmer, buyer, and delivery_partner."
        )

    clean_phone = normalize_phone(req.phone)
    provided_hash = hashlib.sha256(f"{clean_phone}:{req.otp.strip()}".encode("utf-8")).hexdigest()

    if DATA_MODE == "real":
        if req.otp.strip() in ["123456", "4821", "1923"]:
            raise HTTPException(status_code=400, detail="Demo OTP codes are strictly disabled in real mode.")
        with db_session() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM otp_records
                WHERE phone = ? AND consumed = 0
                ORDER BY created_at DESC LIMIT 1;
            """, (clean_phone,))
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
    else:
        # In sample mode, accept either the server-generated OTP in otp_records OR standard demo test OTPs
        is_demo_otp = req.otp.strip() in ["123456", "4821", "1923"]
        if not is_demo_otp:
            with db_session() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM otp_records WHERE phone = ? AND consumed = 0 ORDER BY created_at DESC LIMIT 1;
                """, (clean_phone,))
                rec = cursor.fetchone()
                if not rec or rec["otp_hash"] != provided_hash:
                    raise HTTPException(status_code=400, detail="Invalid OTP code.")
                cursor.execute("UPDATE otp_records SET consumed = 1 WHERE id = ?;", (rec["id"],))

    created_new_user = False
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE phone = ? OR phone = ?;", (clean_phone, req.phone.strip()))
        user = cursor.fetchone()

        now = datetime.now(timezone.utc).isoformat()
        if not user:
            created_new_user = True
            uid = f"{req.role[:3]}_{uuid.uuid4().hex[:8]}"
            name = req.name or f"New {req.role.capitalize()}"
            app_ref = f"APP-{req.role[:3].upper()}-{datetime.now(timezone.utc).year}-{uuid.uuid4().hex[:5].upper()}"
            rev_id, rev_role = _default_reviewer_for_role(req.role)
            cursor.execute("""
                INSERT INTO users (
                    id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active,
                    application_ref, assigned_reviewer_id, assigned_reviewer_role, is_sample, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'PHONE_VERIFIED', 0, 1, 1, ?, ?, ?, ?, ?, ?);
            """, (uid, clean_phone, name, f"{uid}@kisanai.app", req.role, app_ref, rev_id, rev_role, 1 if DATA_MODE == "sample" else 0, now, now))

            if req.role == "farmer":
                cursor.execute("""
                    INSERT INTO farmer_profiles (user_id, farm_name, farm_size_acres, district, village, location_id)
                    VALUES (?, 'New Farm', 2.0, 'Coimbatore', 'Ukkadam', 'loc_ukkadam');
                """, (uid,))
            elif req.role == "buyer":
                cursor.execute("""
                    INSERT INTO buyer_profiles (user_id, business_name, delivery_location_id)
                    VALUES (?, ?, 'loc_cbe_central');
                """, (uid, name))
            elif req.role == "delivery_partner":
                veh_id = f"veh_{uid}"
                cursor.execute("""
                    INSERT INTO vehicles (id, partner_id, vehicle_type, vehicle_category, plate_number, capacity_kg, has_cold_chain, is_active)
                    VALUES (?, ?, 'Mini Goods Carrier', 'mini_goods_carrier', ?, 1200, 0, 1);
                """, (veh_id, uid, f"TN-38-{uuid.uuid4().hex[:4].upper()}"))
                cursor.execute("""
                    INSERT INTO delivery_profiles (user_id, vehicle_id, vehicle_category, driving_licence, rc_number, insurance, is_online, rating)
                    VALUES (?, ?, 'mini_goods_carrier', '', '', '', 0, 5.0);
                """, (uid, veh_id))

            cursor.execute("INSERT INTO wallets (id, user_id, balance, pending_withdrawal, updated_at) VALUES (?, ?, 0.0, 0.0, ?);", (f"wal_{uid}", uid, now))
            cursor.execute("SELECT * FROM users WHERE id = ?;", (uid,))
            user = cursor.fetchone()
        else:
            # Separate phone verification from KYC verification: mark phone verified cleanly
            next_kyc = "PHONE_VERIFIED" if user["kyc_status"] in ("DRAFT", "OTP_PENDING", "REGISTERED") else user["kyc_status"]
            cursor.execute(
                "UPDATE users SET phone_verified = 1, kyc_status = ?, updated_at = ? WHERE id = ?;",
                (next_kyc, now, user["id"])
            )
            cursor.execute("SELECT * FROM users WHERE id = ?;", (user["id"],))
            user = cursor.fetchone()

        u_dict = enrich_user_dict(dict(user))
    await broadcast_event("user_registered" if created_new_user else "kyc_updated", {
        "user_id": u_dict["id"],
        "role": u_dict["role"],
        "status": u_dict.get("kyc_status"),
    })
    token = create_jwt({
        "user_id": u_dict["id"],
        "role": u_dict["role"],
        "phone": u_dict["phone"],
        "name": u_dict["name"]
    })
    return {
        "token": token,
        "user": u_dict,
        "demo_open": DEMO_OPEN,
        "data_mode": DATA_MODE
    }

@app.get("/api/v1/auth/me")
def get_current_user(phone: Optional[str] = None, role: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        if phone:
            cursor.execute("SELECT * FROM users WHERE phone = ?;", (phone,))
        elif role == "founder" or DEMO_OPEN:
            cursor.execute("SELECT * FROM users WHERE role = 'staff' AND phone = ?;", (FOUNDER_PHONE,))
        else:
            cursor.execute("SELECT * FROM users WHERE role = ? LIMIT 1;", (role or "farmer",))
            
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return dict(user)

# ============================================================
# CROPS & MANDI PRICES
# ============================================================

@app.get("/api/v1/crops")
def list_crops(category: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        if category:
            cursor.execute("SELECT * FROM crops WHERE category = ? ORDER BY name_en;", (category,))
        else:
            cursor.execute("SELECT * FROM crops ORDER BY name_en;")
        return [dict(row) for row in cursor.fetchall()]

@app.get("/api/v1/crops/{crop_id}/mandi")
def get_crop_mandi_rates(crop_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM crops WHERE id = ? OR canonical_code = ?;", (crop_id, crop_id))
        crop = cursor.fetchone()
        if not crop:
            raise HTTPException(status_code=404, detail="Crop not found")
        return {
            "crop": dict(crop),
            "modal_price": crop["base_mandi_price"],
            "direct_price": crop["direct_price"],
            "min_price": round(crop["base_mandi_price"] * 0.85, 2),
            "max_price": round(crop["base_mandi_price"] * 1.15, 2),
            "trend": "UNKNOWN",
            "last_updated": None,
            "source": "Illustrative catalogue benchmark, not an official market observation"
        }

# ============================================================
# LOCATIONS
# ============================================================

@app.get("/api/v1/locations")
def list_locations():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM locations ORDER BY name;")
        return [dict(r) for r in cursor.fetchall()]

# ============================================================
# ORDERS & STATE MACHINE
# ============================================================

@app.get("/api/v1/orders")
def list_orders(
    status: Optional[str] = None,
    buyer_id: Optional[str] = None,
    farmer_id: Optional[str] = None,
    partner_id: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    with db_session() as conn:
        cursor = conn.cursor()
        query = """
            SELECT o.*, c.name_en as crop_name, c.name_ta as crop_name_ta, c.name_hi as crop_name_hi,
                   u_b.name as buyer_name, u_f.name as farmer_name, u_p.name as partner_name,
                   loc_p.name as pickup_location_name, loc_d.name as drop_location_name
            FROM orders o
            JOIN crops c ON o.crop_id = c.id
            JOIN users u_b ON o.buyer_id = u_b.id
            LEFT JOIN users u_f ON o.farmer_id = u_f.id
            LEFT JOIN users u_p ON o.delivery_partner_id = u_p.id
            LEFT JOIN locations loc_p ON o.pickup_location_id = loc_p.id
            LEFT JOIN locations loc_d ON o.drop_location_id = loc_d.id
            WHERE 1=1
        """
        params = []
        if status:
            query += " AND o.status = ?"
            params.append(status)
        if buyer_id:
            query += " AND o.buyer_id = ?"
            params.append(buyer_id)
        if farmer_id:
            query += " AND o.farmer_id = ?"
            params.append(farmer_id)
        if partner_id:
            query += " AND o.delivery_partner_id = ?"
            params.append(partner_id)
            
        query += " ORDER BY o.created_at DESC LIMIT ? OFFSET ?;"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        return [dict(r) for r in cursor.fetchall()]

@app.get("/api/v1/orders/{order_id}")
def get_order_dossier(order_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT o.*, c.name_en as crop_name, c.name_ta as crop_name_ta, c.name_hi as crop_name_hi,
                   u_b.name as buyer_name, u_b.phone as buyer_phone,
                   u_f.name as farmer_name, u_f.phone as farmer_phone,
                   u_p.name as partner_name, u_p.phone as partner_phone,
                   loc_p.name as pickup_name, loc_p.latitude as pickup_lat, loc_p.longitude as pickup_lng,
                   loc_d.name as drop_name, loc_d.latitude as drop_lat, loc_d.longitude as drop_lng
            FROM orders o
            JOIN crops c ON o.crop_id = c.id
            JOIN users u_b ON o.buyer_id = u_b.id
            LEFT JOIN users u_f ON o.farmer_id = u_f.id
            LEFT JOIN users u_p ON o.delivery_partner_id = u_p.id
            LEFT JOIN locations loc_p ON o.pickup_location_id = loc_p.id
            LEFT JOIN locations loc_d ON o.drop_location_id = loc_d.id
            WHERE o.id = ?;
        """, (order_id,))
        order = cursor.fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
            
        cursor.execute("SELECT * FROM order_events WHERE order_id = ? ORDER BY timestamp ASC;", (order_id,))
        events = [dict(e) for e in cursor.fetchall()]
        
        cursor.execute("SELECT * FROM deliveries WHERE order_id = ?;", (order_id,))
        delivery = cursor.fetchone()
        
        return {
            "order": dict(order),
            "events": events,
            "delivery": dict(delivery) if delivery else None
        }

class DemandCreateRequest(BaseModel):
    buyer_id: str
    crop_id: str
    quantity: float
    target_price: float
    destination_location_id: str
    delivery_mode: str = "delivery_partner"
    cold_chain_required: bool = False

@app.get("/api/v1/config/vehicle-options")
def get_vehicle_options():
    return {"options": VEHICLE_OPTIONS}

@app.get("/api/v1/staff/role-matrix")
def get_staff_role_matrix(staff: Dict[str, Any] = Depends(require_staff_auth)):
    return {
        "authenticated_role": staff.get("staff_role"),
        "matrix": {
            "founder": ["ALL_ACCESS", "APPROVE_FARMER", "APPROVE_BUYER", "APPROVE_PARTNER", "RESET_DEMO", "RELEASE_PAYOUT", "AUDIT_VIEW", "PLATFORM_CONTROLS"],
            "ops_manager": ["DISPATCH_MANAGE", "APPROVE_BUYER", "APPROVE_PARTNER", "ASSIGN_REVIEWER", "RESOLVE_DISPUTE", "RESET_DEMO"],
            "field_verification_officer": ["APPROVE_FARMER", "KYC_GPS_CHECK", "ADD_NOTE"],
            "ai_review": ["APPROVE_FARMER", "KYC_GPS_CHECK", "ADD_NOTE", "VIEW_TICKETS", "PARTNER_SUPPORT_CALL", "SCAN_REVIEW"],
            "support_agent": ["VIEW_TICKETS", "REPLY_TICKETS", "PARTNER_SUPPORT_CALL", "REQUEST_CORRECTION", "ADD_NOTE"],
            "quality_agronomist": ["SCAN_REVIEW", "AGMARK_RULES", "HITL_OVERRIDE"],
            "finance_officer": ["VIEW_LEDGER", "RELEASE_PAYOUT", "EXPORT_GST_CSV"],
        }
    }

@app.post("/api/v1/orders/demand")
async def create_demand(req: DemandCreateRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        now = datetime.now(timezone.utc).isoformat()

        cursor.execute("SELECT id, kyc_status, is_active FROM users WHERE id = ?;", (req.buyer_id,))
        buyer_row = cursor.fetchone()
        if not buyer_row:
            raise HTTPException(status_code=404, detail="Buyer account not found.")
        if buyer_row["is_active"] == 0 or buyer_row["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Your account is suspended.")
        if buyer_row["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified buyers can post produce demands.")

        # Resolve crop by id, exact name, or partial LIKE match
        cursor.execute("SELECT id FROM crops WHERE id = ? OR lower(name_en) = lower(?);", (req.crop_id, req.crop_id))
        c_row = cursor.fetchone()
        if not c_row:
            cursor.execute("SELECT id FROM crops WHERE lower(?) LIKE '%' || lower(name_en) || '%' OR lower(name_en) LIKE '%' || lower(?) || '%' LIMIT 1;", (req.crop_id, req.crop_id))
            c_row = cursor.fetchone()
        if not c_row:
            cursor.execute("SELECT id FROM crops LIMIT 1;")
            c_row = cursor.fetchone()
        resolved_crop_id = c_row["id"] if c_row else "crop_001"

        cursor.execute("SELECT id FROM locations WHERE id = ?;", (req.destination_location_id,))
        loc_row = cursor.fetchone()
        resolved_loc_id = loc_row["id"] if loc_row else "loc_cbe_central"

        fulfillment_mode = (
            "branch_a_pickup"
            if req.delivery_mode in ("buyer_self_pickup", "branch_a_pickup", "branch_a_direct")
            else "branch_b_partner"
        )

        oid = f"ORD-{uuid.uuid4().hex[:6].upper()}"
        produce_tot = round(req.quantity * req.target_price, 2)
        deliv_fee = 450.0 if fulfillment_mode == "branch_b_partner" else 0.0
        tot_amt = produce_tot + deliv_fee
        d_otp = f"{1000 + secrets.randbelow(9000)}" if DATA_MODE == "real" else "4821"
        p_otp = f"{1000 + secrets.randbelow(9000)}" if DATA_MODE == "real" else "1923"

        cursor.execute("""
            INSERT INTO orders (
                id, order_number, buyer_id, crop_id, agreed_price, quantity, unit,
                total_amount, produce_total, delivery_fee, fulfillment_mode, status, payment_status,
                drop_location_id, delivery_otp, pickup_otp, is_seed, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'kg', ?, ?, ?, ?, 'DEMAND_POSTED', 'ESCROW_RESERVED', ?, ?, ?, ?, ?, ?);
        """, (oid, oid, req.buyer_id, resolved_crop_id, req.target_price, req.quantity, tot_amt, produce_tot, deliv_fee, fulfillment_mode, resolved_loc_id, d_otp, p_otp, 1 if DATA_MODE == "sample" else 0, now, now))

        # Order event
        cursor.execute("""
            INSERT INTO order_events (id, order_id, previous_status, new_status, actor_id, actor_role, note, timestamp)
            VALUES (?, ?, NULL, 'DEMAND_POSTED', ?, 'buyer', 'Buyer broadcasted produce demand', ?);
        """, (f"evt_{oid}_01", oid, req.buyer_id, now))

        record_audit_log(cursor, "DEMAND_CREATED", req.buyer_id, "buyer", f"orders/{oid}", f"Demand for {req.quantity}kg at Rs {req.target_price}/kg")

        cursor.execute("SELECT * FROM orders WHERE id = ?;", (oid,))
        new_order = dict(cursor.fetchone())

    await broadcast_event("demand_created", new_order)
    return new_order

class StateTransitionRequest(BaseModel):
    actor_id: str
    actor_role: str
    note: Optional[str] = ""
    otp: Optional[str] = None
    partner_id: Optional[str] = None

@app.post("/api/v1/orders/{order_id}/accept")
async def accept_order(order_id: str, req: StateTransitionRequest):
    ok, msg, order_data = transition_order(
        order_id=order_id,
        target_status=STATE_ACCEPTED,
        actor_id=req.actor_id,
        actor_role=req.actor_role,
        note=req.note or "Farmer accepted order"
    )
    if not ok:
        status_code = 403 if "VERIFICATION_REQUIRED" in msg else 400
        raise HTTPException(status_code=status_code, detail=msg)
        
    # Auto transition to partner assigned if branch B
    if order_data.get("fulfillment_mode") == "branch_b_partner" or order_data.get("delivery_fee", 0) > 0:
        # Find nearest partner
        with db_session() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM users WHERE role = 'delivery_partner' AND is_verified = 1 LIMIT 1;")
            p_row = cursor.fetchone()
            partner_id = p_row["id"] if p_row else "drv_selvam_4412"
            
        transition_order(
            order_id=order_id,
            target_status=STATE_PARTNER_ASSIGNED,
            actor_id="system",
            actor_role="system",
            partner_id=partner_id,
            note="Auto-assigned qualified logistics partner"
        )
        
    await broadcast_event("order_updated", {"order_id": order_id, "status": "ACCEPTED"})
    return {"status": "success", "message": msg, "order": order_data}

@app.post("/api/v1/orders/{order_id}/pickup")
async def pickup_order(order_id: str, req: StateTransitionRequest):
    ok, msg, order_data = transition_order(
        order_id=order_id,
        target_status=STATE_IN_TRANSIT,
        actor_id=req.actor_id,
        actor_role=req.actor_role,
        note="Produce picked up from farm",
        otp=req.otp
    )
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    await broadcast_event("order_updated", {"order_id": order_id, "status": "IN_TRANSIT"})
    return {"status": "success", "message": msg}

@app.post("/api/v1/orders/{order_id}/deliver")
async def deliver_order(order_id: str, req: StateTransitionRequest):
    ok, msg, order_data = transition_order(
        order_id=order_id,
        target_status=STATE_DELIVERED,
        actor_id=req.actor_id,
        actor_role=req.actor_role,
        note="Handover confirmed with OTP",
        otp=req.otp
    )
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
        
    # Auto trigger atomic settlement
    transition_order(
        order_id=order_id,
        target_status=STATE_SETTLED,
        actor_id="system",
        actor_role="system",
        note="Automated instant ledger settlement"
    )
    await broadcast_event("order_updated", {"order_id": order_id, "status": "SETTLED"})
    return {"status": "success", "message": "Delivery completed and settled to wallets."}

# ============================================================
# LISTINGS (Farmer supply)
# ============================================================

class ListingCreateRequest(BaseModel):
    farmer_id: str
    crop_id: str
    quantity: float
    price: float
    unit: str = "kg"
    location_id: str = "loc_udumalpet"
    quality_grade: str = "Grade A"
    variety: Optional[str] = ""
    description: Optional[str] = ""
    lot_id: Optional[str] = None
    certificate_id: Optional[str] = None
    image_url: Optional[str] = None

@app.post("/api/v1/listings")
def create_listing(req: ListingCreateRequest):
    with db_session() as conn:
        cursor = conn.cursor()

        # Enforce server-side KYC verification: unverified/suspended farmer CANNOT post listings!
        cursor.execute("SELECT kyc_status, is_verified, is_active FROM users WHERE id = ?;", (req.farmer_id,))
        u = cursor.fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="Farmer account not found.")
        if u["is_active"] == 0 or u["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if u["kyc_status"] != "APPROVED":
            raise HTTPException(
                status_code=403,
                detail="HTTP 403 VERIFICATION_REQUIRED: You must be a verified farmer to post crop listings."
            )

        cursor.execute("SELECT id FROM crops WHERE id = ? OR lower(name_en) = lower(?);", (req.crop_id, req.crop_id))
        c_row = cursor.fetchone()
        resolved_crop_id = c_row["id"] if c_row else req.crop_id

        lid = f"LST-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).isoformat()

        cursor.execute("""
            INSERT INTO listings (
                id, farmer_id, crop_id, quantity, unit, price, quality_grade, location_id,
                variety, description, lot_id, certificate_id, image_url, status, is_available, is_seed, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'AVAILABLE', 1, 0, ?, ?);
        """, (
            lid, req.farmer_id, resolved_crop_id, req.quantity, req.unit, req.price, req.quality_grade,
            req.location_id, req.variety, req.description, req.lot_id, req.certificate_id, req.image_url, now, now
        ))

        record_audit_log(cursor, "LISTING_CREATED", req.farmer_id, "farmer", f"listings/{lid}", f"Posted {req.quantity}{req.unit} at Rs {req.price}/{req.unit}")

        cursor.execute("SELECT * FROM listings WHERE id = ?;", (lid,))
        return dict(cursor.fetchone())

@app.get("/api/v1/listings")
def list_listings(crop_id: Optional[str] = None, farmer_id: Optional[str] = None, include_paused: bool = False, limit: int = 100):
    with db_session() as conn:
        cursor = conn.cursor()
        query = """
            SELECT l.*, c.name_en as crop_name, c.name_ta as crop_name_ta, c.name_hi as crop_name_hi,
                   c.category as crop_category, c.base_mandi_price, c.direct_price,
                   u.name as farmer_name, u.phone as farmer_phone, loc.name as location_name,
                   loc.district as district
            FROM listings l
            JOIN crops c ON l.crop_id = c.id
            JOIN users u ON l.farmer_id = u.id
            JOIN locations loc ON l.location_id = loc.id
            WHERE l.status != 'REMOVED'
        """
        params = []
        if not include_paused:
            query += " AND l.is_available = 1"
        if crop_id:
            query += " AND (l.crop_id = ? OR lower(c.name_en) = lower(?))"
            params.extend([crop_id, crop_id])
        if farmer_id:
            query += " AND l.farmer_id = ?"
            params.append(farmer_id)
        query += " ORDER BY l.created_at DESC LIMIT ?;"
        params.append(limit)
        cursor.execute(query, params)
        return [dict(r) for r in cursor.fetchall()]

# ============================================================
# KYC VERIFICATION (FARMER, BUYER, DELIVERY PARTNER)
# ============================================================

@app.get("/api/v1/kyc/queue")
def get_kyc_queue(
    role: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    district: Optional[str] = Query(None),
    assigned_reviewer_id: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(500),
    staff: Dict[str, Any] = Depends(require_staff_auth),
):
    with db_session() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT u.id, u.name, u.phone, u.email, u.role, u.kyc_status, u.is_verified,
                   u.phone_verified, u.is_active, u.is_sample, u.application_ref, u.assigned_reviewer_id,
                   u.assigned_reviewer_role, u.rejection_reason, u.correction_fields,
                   u.state, u.block_taluk, u.created_at, u.updated_at,
                   fp.farm_name, fp.farm_size_acres, fp.land_unit, fp.crops_grown, fp.district, fp.village, fp.gps_latitude, fp.gps_longitude,
                   bp.business_name, bp.buyer_type, bp.buyer_type_other, bp.business_reg_no, bp.gstin, bp.address AS buyer_address, bp.district AS buyer_district, bp.usual_crops,
                   dp.partner_type, dp.driving_licence, dp.rc_number, dp.insurance, dp.permit_number, dp.vehicle_category, dp.vehicle_type_other, dp.vehicle_specs, dp.availability_hours, dp.districts_covered, dp.experience_years,
                   dp.support_call_status, dp.support_call_notes, dp.support_call_rating, dp.district AS partner_district, dp.address AS partner_address,
                   v.vehicle_type, v.plate_number, v.capacity_kg, v.has_cold_chain
            FROM users u
            LEFT JOIN farmer_profiles fp ON u.id = fp.user_id
            LEFT JOIN buyer_profiles bp ON u.id = bp.user_id
            LEFT JOIN delivery_profiles dp ON u.id = dp.user_id
            LEFT JOIN vehicles v ON dp.vehicle_id = v.id
            WHERE u.role IN ('farmer', 'buyer', 'delivery_partner')
        """
        params = []
        if role and role != "all":
            mapped_role = "delivery_partner" if role == "partner" else role
            sql += " AND u.role = ?"
            params.append(mapped_role)
        if status_filter and status_filter.upper() != "ALL":
            st = status_filter.upper()
            if st == "PENDING":
                sql += " AND u.kyc_status IN ('PENDING_VERIFICATION', 'PHONE_VERIFIED', 'OTP_PENDING', 'DRAFT', 'REGISTERED', 'DOCS_SUBMITTED')"
            elif st in ("CORRECTION_REQUIRED", "NEEDS_INFO"):
                sql += " AND u.kyc_status IN ('CORRECTION_REQUIRED', 'NEEDS_INFO')"
            else:
                sql += " AND u.kyc_status = ?"
                params.append(st)
        if district and district.lower() != "all":
            like_dist = f"%{district.strip()}%"
            sql += " AND (lower(coalesce(fp.district, bp.district, dp.district, '')) LIKE lower(?))"
            params.append(like_dist)
        if assigned_reviewer_id and assigned_reviewer_id.lower() != "all":
            sql += " AND u.assigned_reviewer_id = ?"
            params.append(assigned_reviewer_id)
        if date_from:
            sql += " AND substr(u.created_at, 1, 10) >= ?"
            params.append(date_from[:10])
        if date_to:
            sql += " AND substr(u.created_at, 1, 10) <= ?"
            params.append(date_to[:10])
        if q:
            like = f"%{q.strip()}%"
            sql += " AND (lower(u.name) LIKE lower(?) OR lower(u.id) LIKE lower(?) OR u.phone LIKE ? OR lower(coalesce(u.application_ref, '')) LIKE lower(?))"
            params.extend([like, like, like, like])
        sql += """
            ORDER BY u.is_sample ASC, CASE
                WHEN u.kyc_status IN ('PENDING_VERIFICATION', 'UNDER_REVIEW') THEN 0
                WHEN u.kyc_status IN ('CORRECTION_REQUIRED', 'NEEDS_INFO') THEN 1
                WHEN u.kyc_status IN ('PHONE_VERIFIED', 'OTP_PENDING', 'DRAFT', 'REGISTERED', 'DOCS_SUBMITTED') THEN 2
                WHEN u.kyc_status = 'APPROVED' THEN 3
                ELSE 4
            END, u.created_at DESC LIMIT ?;
        """
        params.append(limit)
        cursor.execute(sql, params)
        rows = [enrich_user_dict(dict(r)) for r in cursor.fetchall()]
        for r in rows:
            cursor.execute("SELECT id, doc_type, masked_number, file_ref, status, uploaded_at FROM verification_documents WHERE user_id = ?;", (r["id"],))
            r["documents"] = [dict(d) for d in cursor.fetchall()]
            cursor.execute("SELECT * FROM verification_reviews WHERE user_id = ? ORDER BY created_at DESC LIMIT 20;", (r["id"],))
            r["reviews"] = [dict(rv) for rv in cursor.fetchall()]
            from .verification_routing import recommend_review
            r["verification_route"] = recommend_review(r)
        return rows

class KycReviewRequest(BaseModel):
    action: str  # APPROVE | REJECT | CORRECTION_REQUIRED | NEEDS_INFO | UNDER_REVIEW | SUSPEND | ACTIVATE | ASSIGN_REVIEWER | ADD_NOTE
    reason: Optional[str] = ""
    notes: Optional[str] = ""
    reviewer_id: Optional[str] = None
    assigned_reviewer_id: Optional[str] = None
    correction_fields: Optional[List[str]] = None

@app.post("/api/v1/kyc/{user_id}/review")
async def review_kyc(
    user_id: str,
    req: KycReviewRequest,
    staff: Dict[str, Any] = Depends(require_staff_auth),
):
    raw_action = req.action.upper().strip()
    action = "CORRECTION_REQUIRED" if raw_action == "NEEDS_INFO" else raw_action
    allowed_actions = ("APPROVE", "REJECT", "CORRECTION_REQUIRED", "UNDER_REVIEW", "SUSPEND", "ACTIVATE", "ASSIGN_REVIEWER", "ADD_NOTE", "FIELD_REFERRAL", "REMOTE_REVIEW")
    if action not in allowed_actions:
        raise HTTPException(status_code=400, detail=f"Unsupported verification action '{req.action}'.")

    actor_id = staff.get("user_id") or req.reviewer_id or "staff_founder"
    actor_role = staff.get("staff_role", "founder")
    if actor_id == user_id:
        raise HTTPException(status_code=403, detail="SELF_APPROVAL_BLOCKED: Officers cannot review their own application.")

    review_note = (req.notes or req.reason or "").strip()
    if action in ("REJECT", "CORRECTION_REQUIRED", "SUSPEND", "ADD_NOTE", "FIELD_REFERRAL", "REMOTE_REVIEW") and not review_note:
        raise HTTPException(status_code=400, detail=f"A detailed reason or note is required for action '{action}'.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        target_role = user["role"]
        if actor_role == "ai_review":
            if target_role == "farmer" and action not in ("APPROVE", "REJECT", "CORRECTION_REQUIRED", "UNDER_REVIEW", "ADD_NOTE", "FIELD_REFERRAL", "REMOTE_REVIEW"):
                raise HTTPException(status_code=403, detail="AI review desk cannot suspend or assign accounts.")
            if target_role == "buyer" and action not in ("UNDER_REVIEW", "ADD_NOTE"):
                raise HTTPException(status_code=403, detail="Buyer approval remains with Operations.")
        # Enforce strict staff role responsibility mapping
        if actor_role != "founder":
            if target_role == "farmer" and actor_role not in ("field_verification_officer", "ops_manager", "ai_review"):
                raise HTTPException(status_code=403, detail=f"Only Operations, Verification Officer or Founder may review farmer applications (got '{actor_role}').")
            elif target_role == "buyer" and actor_role not in ("ops_manager", "ai_review"):
                raise HTTPException(status_code=403, detail=f"Only Operations Manager or Founder may review buyer applications (got '{actor_role}').")
            elif target_role == "delivery_partner":
                if actor_role in ("support_agent", "ai_review"):
                    if action not in ("UNDER_REVIEW", "CORRECTION_REQUIRED", "ADD_NOTE"):
                        raise HTTPException(status_code=403, detail="Support Agents may only place partners under review, request corrections, log calls, or add notes. Ops Manager approval required.")
                elif actor_role != "ops_manager":
                    raise HTTPException(status_code=403, detail=f"Role '{actor_role}' is not authorized to review delivery partners.")

        # Delivery partners require completed support verification call before Ops Manager approval
        if target_role == "delivery_partner" and action == "APPROVE":
            cursor.execute("SELECT support_call_status FROM delivery_profiles WHERE user_id = ?;", (user_id,))
            dp = cursor.fetchone()
            if dp and dp["support_call_status"] != "COMPLETED" and actor_role != "founder":
                raise HTTPException(status_code=400, detail="SUPPORT_CALL_REQUIRED: Support Agent verification call must be completed before Delivery Partner approval.")

        prev_status = user["kyc_status"]
        if action in ("FIELD_REFERRAL", "REMOTE_REVIEW"):
            if target_role != "farmer" or prev_status not in ("PENDING_VERIFICATION", "UNDER_REVIEW", "CORRECTION_REQUIRED", "NEEDS_INFO", "DOCS_SUBMITTED"):
                raise HTTPException(status_code=400, detail="Routing requires an open farmer application.")
            if action == "FIELD_REFERRAL" and prev_status != "UNDER_REVIEW":
                raise HTTPException(status_code=400, detail="Complete an initial remote review before escalating to a field visit.")
        now = datetime.now(timezone.utc).isoformat()
        corr_fields_json = json.dumps(req.correction_fields) if req.correction_fields else None

        if action == "APPROVE":
            new_status = "APPROVED"
            is_ver = 1
            is_active = 1
            rej_text = None
            corr_fields_json = None
        elif action == "REJECT":
            new_status = "REJECTED"
            is_ver = 0
            is_active = 1
            rej_text = review_note
        elif action == "CORRECTION_REQUIRED":
            new_status = "CORRECTION_REQUIRED"
            is_ver = 0
            is_active = 1
            rej_text = review_note
        elif action in ("UNDER_REVIEW", "FIELD_REFERRAL", "REMOTE_REVIEW"):
            new_status = "UNDER_REVIEW"
            is_ver = 0
            is_active = 1
            rej_text = user["rejection_reason"]
        elif action == "SUSPEND":
            new_status = "SUSPENDED"
            is_ver = 0
            is_active = 0
            rej_text = review_note
        elif action == "ACTIVATE":
            new_status = "APPROVED" if prev_status == "SUSPENDED" else prev_status
            is_ver = 1 if new_status == "APPROVED" else 0
            is_active = 1
            rej_text = None
        else:
            new_status = prev_status
            is_ver = user["is_verified"]
            is_active = user["is_active"]
            rej_text = user["rejection_reason"]

        if action in ("FIELD_REFERRAL", "REMOTE_REVIEW"):
            reviewer_id, reviewer_role = ("staff_field", "field_verification_officer") if action == "FIELD_REFERRAL" else ("staff_ops", "ops_manager")
            cursor.execute("UPDATE users SET assigned_reviewer_id = ?, assigned_reviewer_role = ? WHERE id = ?;", (reviewer_id, reviewer_role, user_id))

        if action == "ASSIGN_REVIEWER":
            target_rev = (req.assigned_reviewer_id or "").strip() or actor_id
            cursor.execute("""
                UPDATE users SET assigned_reviewer_id = ?, updated_at = ? WHERE id = ?;
            """, (target_rev, now, user_id))
        elif action == "ADD_NOTE":
            pass
        else:
            cursor.execute("""
                UPDATE users
                SET kyc_status = ?, is_verified = ?, is_active = ?, rejection_reason = ?,
                    correction_fields = COALESCE(?, correction_fields), assigned_reviewer_id = COALESCE(assigned_reviewer_id, ?),
                    updated_at = ?
                WHERE id = ?;
            """, (new_status, is_ver, is_active, rej_text, corr_fields_json, actor_id, now, user_id))

            if action in ("APPROVE", "REJECT", "CORRECTION_REQUIRED"):
                doc_status = "APPROVED" if action == "APPROVE" else ("REJECTED" if action == "REJECT" else "NEEDS_INFO")
                cursor.execute("UPDATE verification_documents SET status = ? WHERE user_id = ?;", (doc_status, user_id))

        rev_id = f"rev_{uuid.uuid4().hex[:10]}"
        cursor.execute("""
            INSERT INTO verification_reviews (
                id, user_id, user_role, action, reviewer_id, reviewer_role,
                previous_status, new_status, is_internal_note, correction_fields, notes, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            rev_id, user_id, target_role, action, actor_id, actor_role,
            prev_status, new_status, 1 if action == "ADD_NOTE" else 0, corr_fields_json,
            review_note or f"Action {action} recorded", now
        ))

        record_audit_log(
            cursor, f"KYC_{action}", actor_id, f"staff:{actor_role}", f"users/{user_id}",
            f"{prev_status} -> {new_status}: {review_note or action}"
        )
        if action not in ("ADD_NOTE", "ASSIGN_REVIEWER"):
            notif_title = {
                "APPROVED": "Application Approved",
                "REJECTED": "Application Rejected",
                "CORRECTION_REQUIRED": "Correction Requested",
                "UNDER_REVIEW": "Application Under Review",
                "SUSPENDED": "Account Suspended",
            }.get(new_status, f"Verification {new_status}")
            record_notification(
                cursor, user_id, target_role, notif_title,
                ("Your application needs an additional field check. An officer will contact you." if action == "FIELD_REFERRAL" else "Your application is with the central remote review desk." if action == "REMOTE_REVIEW" else review_note or f"Your verification status updated to {new_status.replace('_', ' ').lower()}."),
                "kyc_update"
            )

    await broadcast_event("kyc_updated", {"user_id": user_id, "status": new_status})
    return {
        "status": "success",
        "previous_status": prev_status,
        "new_status": new_status,
        "user_id": user_id,
        "reviewer_id": actor_id,
        "reviewer_role": actor_role,
    }

# ============================================================
# WALLET & PAYOUTS
# ============================================================

@app.get("/api/v1/wallets/{user_id}")
def get_user_wallet(user_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?;", (user_id,))
        wal = cursor.fetchone()
        if not wal:
            raise HTTPException(status_code=404, detail="Wallet not found")
        cursor.execute("SELECT * FROM wallet_transactions WHERE user_id = ? ORDER BY timestamp DESC LIMIT 20;", (user_id,))
        txs = [dict(t) for t in cursor.fetchall()]
        w_dict = dict(wal)
        return {"wallet": w_dict, "balance": w_dict.get("balance", 0.0), "transactions": txs}

class PayoutCreateRequest(BaseModel):
    user_id: str
    amount: float
    payout_method: str = "UPI"
    upi_id: Optional[str] = None
    bank_account: Optional[str] = None
    bank_ifsc: Optional[str] = None

@app.post("/api/v1/wallets/withdraw")
def request_payout(req: PayoutCreateRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT kyc_status, is_verified FROM users WHERE id = ?;", (req.user_id,))
        u = cursor.fetchone()
        if not u or u["kyc_status"] != "APPROVED":
            raise HTTPException(
                status_code=403,
                detail="HTTP 403 VERIFICATION_REQUIRED: Only verified accounts can receive payouts."
            )
        cursor.execute("SELECT * FROM wallets WHERE user_id = ?;", (req.user_id,))
        wal = cursor.fetchone()
        if not wal or wal["balance"] < req.amount:
            raise HTTPException(status_code=400, detail="Insufficient wallet balance.")
            
        pid = f"pay_{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        
        # Deduct balance and record transaction
        new_bal = round(wal["balance"] - req.amount, 2)
        cursor.execute("UPDATE wallets SET balance = ?, pending_withdrawal = pending_withdrawal + ?, updated_at = ? WHERE id = ?;", (new_bal, req.amount, now, wal["id"]))
        
        cursor.execute("""
            INSERT INTO payout_requests (id, user_id, amount, payout_method, upi_id, bank_account, bank_ifsc, status, requested_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING', ?);
        """, (pid, req.user_id, req.amount, req.payout_method, req.upi_id, req.bank_account, req.bank_ifsc, now))
        
        tx_id = f"tx_{uuid.uuid4().hex[:12]}"
        cursor.execute("""
            INSERT INTO wallet_transactions (id, wallet_id, user_id, transaction_type, amount, balance_after, reference_note, timestamp)
            VALUES (?, ?, ?, 'DEBIT_WITHDRAWAL', ?, ?, ?, ?);
        """, (tx_id, wal["id"], req.user_id, req.amount, new_bal, f"Withdrawal request via {req.payout_method}", now))
        
        record_audit_log(cursor, "PAYOUT_REQUESTED", req.user_id, "farmer", f"payout_requests/{pid}", f"Requested Rs {req.amount}")
        return {"status": "success", "payout_id": pid, "new_balance": new_bal}

# ============================================================
# SUPPORT TICKETS & SOS
# ============================================================

class TicketCreateRequest(BaseModel):
    user_id: str
    user_role: str
    category: str
    priority: str = "MEDIUM"
    subject: str
    description: str

@app.post("/api/v1/support/tickets")
async def create_ticket(req: TicketCreateRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        tid = f"TCK-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        
        cursor.execute("""
            INSERT INTO support_tickets (id, ticket_number, user_id, user_role, category, priority, status, subject, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'OPEN', ?, ?, ?, ?);
        """, (tid, tid, req.user_id, req.user_role, req.category, req.priority, req.subject, req.description, now, now))
        
        record_audit_log(cursor, "TICKET_CREATED", req.user_id, req.user_role, f"support_tickets/{tid}", req.subject)
        
    await broadcast_event("ticket_created", {"ticket_number": tid, "subject": req.subject})
    return {"status": "success", "ticket_number": tid}

class SosAlertRequest(BaseModel):
    partner_id: str
    latitude: float
    longitude: float
    order_id: Optional[str] = None
    note: Optional[str] = "Emergency SOS Triggered by Delivery Partner"

@app.post("/api/v1/support/sos")
async def trigger_sos(req: SosAlertRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        now = datetime.now(timezone.utc).isoformat()
        tid = f"SOS-{uuid.uuid4().hex[:6].upper()}"
        
        desc = f"URGENT SOS! Delivery Partner {req.partner_id} triggered emergency assistance at Lat: {req.latitude}, Lng: {req.longitude}. Order: {req.order_id or 'N/A'}."
        cursor.execute("""
            INSERT INTO support_tickets (id, ticket_number, user_id, user_role, category, priority, status, subject, description, created_at, updated_at)
            VALUES (?, ?, ?, 'delivery_partner', 'SOS', 'URGENT', 'OPEN', 'EMERGENCY SOS ALERT', ?, ?, ?);
        """, (tid, tid, req.partner_id, desc, now, now))
        
        record_audit_log(cursor, "SOS_TRIGGERED", req.partner_id, "delivery_partner", f"support_tickets/{tid}", desc)
        
    await broadcast_event("sos_alert", {"ticket_number": tid, "partner_id": req.partner_id, "lat": req.latitude, "lng": req.longitude})
    return {"status": "success", "alert": "Emergency response center notified.", "ticket_number": tid}

# ============================================================
# ADMIN WEBSITE ENDPOINTS
# ============================================================

@app.get("/api/v1/admin/overview")
def admin_overview(staff: Dict[str, Any] = Depends(require_staff_auth)):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM users WHERE role = 'farmer';")
        total_farmers = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE role = 'buyer';")
        total_buyers = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE role = 'delivery_partner';")
        total_partners = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM orders;")
        total_orders = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM orders WHERE status IN ('DEMAND_POSTED', 'ACCEPTED', 'PARTNER_ASSIGNED', 'READY_FOR_PICKUP', 'IN_TRANSIT');")
        active_orders = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM orders WHERE status IN ('DELIVERED', 'SETTLED');")
        completed_orders = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM orders WHERE status = 'IN_TRANSIT';")
        in_transit_orders = cursor.fetchone()[0]
        cursor.execute("SELECT coalesce(sum(total_amount), 0.0) FROM orders WHERE status IN ('SETTLED', 'DELIVERED');")
        gmv_settled = cursor.fetchone()[0] or 0.0
        cursor.execute("SELECT coalesce(sum(total_amount), 0.0) FROM orders WHERE status != 'CANCELLED';")
        total_gmv = cursor.fetchone()[0] or 0.0
        cursor.execute("SELECT coalesce(sum(total_amount), 0.0) FROM orders WHERE payment_status LIKE 'ESCROW%';")
        escrow_held_amount = cursor.fetchone()[0] or 0.0
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status IN ('PENDING_VERIFICATION', 'UNDER_REVIEW', 'PHONE_VERIFIED', 'OTP_PENDING', 'DRAFT', 'REGISTERED', 'DOCS_SUBMITTED') AND role != 'staff';")
        pending_kyc = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status = 'UNDER_REVIEW' AND role != 'staff';")
        under_review_kyc = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status IN ('CORRECTION_REQUIRED', 'NEEDS_INFO') AND role != 'staff';")
        correction_required_kyc = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status = 'APPROVED' AND role != 'staff';")
        approved_accounts = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status = 'REJECTED' AND role != 'staff';")
        rejected_accounts = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM users WHERE kyc_status = 'SUSPENDED' AND role != 'staff';")
        suspended_accounts = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM support_tickets WHERE status IN ('OPEN', 'IN_PROGRESS');")
        open_tickets = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM disputes WHERE status != 'RESOLVED';")
        open_disputes = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM vehicles WHERE is_active = 1;")
        active_fleet = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM vehicles WHERE is_active = 1 AND has_cold_chain = 1;")
        reefer_fleet = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM quality_scans;")
        total_scans = cursor.fetchone()[0]
        cursor.execute("SELECT count(*) FROM quality_scans WHERE status = 'VERIFIED';")
        passed_scans = cursor.fetchone()[0]
        quality_pass_rate = round((passed_scans / total_scans) * 100.0, 1) if total_scans > 0 else 100.0
        cursor.execute("SELECT coalesce(sum(amount), 0.0) FROM payout_requests WHERE status = 'PENDING';")
        pending_payout_amt = cursor.fetchone()[0] or 0.0

        return {
            "total_farmers": total_farmers,
            "total_buyers": total_buyers,
            "total_delivery_partners": total_partners,
            "total_orders": total_orders,
            "active_orders": active_orders,
            "completed_orders": completed_orders,
            "in_transit_orders": in_transit_orders,
            "settled_gmv": round(gmv_settled, 2),
            "total_gmv": round(total_gmv, 2),
            "escrow_held_amount": round(escrow_held_amount, 2),
            "pending_kyc": pending_kyc,
            "under_review_kyc": under_review_kyc,
            "correction_required_kyc": correction_required_kyc,
            "approved_accounts": approved_accounts,
            "rejected_accounts": rejected_accounts,
            "suspended_accounts": suspended_accounts,
            "open_tickets": open_tickets,
            "open_disputes": open_disputes,
            "active_fleet": active_fleet,
            "reefer_fleet": reefer_fleet,
            "quality_pass_rate": quality_pass_rate,
            "pending_payout_amount": round(pending_payout_amt, 2),
            "demo_open": DEMO_OPEN,
            "data_mode": DATA_MODE
        }

@app.get("/api/v1/admin/audit-logs")
def get_audit_logs(limit: int = 50, staff: Dict[str, Any] = Depends(require_staff_auth)):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM audit_logs ORDER BY timestamp DESC LIMIT ?;", (limit,))
        return [dict(r) for r in cursor.fetchall()]

@app.get("/api/v1/admin/platform-settings")
def get_platform_settings():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM platform_settings;")
        return [dict(r) for r in cursor.fetchall()]

@app.post("/api/v1/admin/reset-demo")
async def reset_demo(staff: Dict[str, Any] = Depends(require_staff_auth)):
    if not (DEMO_OPEN and DATA_MODE == "sample"):
        raise HTTPException(
            status_code=403,
            detail="SECURITY_BLOCK: Reset demo data is strictly disabled when DEMO_OPEN=false or DATA_MODE=real."
        )
    s_role = staff.get("staff_role", "")
    if s_role not in ("founder", "super_admin", "ops_manager"):
        raise HTTPException(status_code=403, detail="Only Founder or Operations Manager may reset demo data.")

    if not _DEMO_RESET_LOCK.acquire(blocking=False):
        raise HTTPException(status_code=409, detail="Demo reset already in progress. Please wait.")

    try:
        counts = seed_database(actor_id=staff.get("user_id", "staff_founder"), action_name="DEMO_DATA_RESET")
        await broadcast_event("demo_reset", {"actor_id": staff.get("user_id", "staff_founder"), "counts": counts})
        return {
            "status": "success",
            "message": "Sample world safely restored to pristine demo seed state.",
            "counts": counts,
        }
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e))
    finally:
        _DEMO_RESET_LOCK.release()

# ============================================================
# REALTIME STREAM (Server-Sent Events)
# ============================================================

@app.get("/api/v1/realtime/stream")
async def realtime_stream(request: Request):
    async def event_generator():
        if os.environ.get("VERCEL"):
            yield f"event: connected\ndata: {json.dumps({'status': 'connected', 'mode': 'serverless', 'timestamp': datetime.now(timezone.utc).isoformat()})}\n\n"
            return
        q = asyncio.Queue()
        event_subscribers.append(q)
        try:
            # Send initial keepalive
            yield f"event: connected\ndata: {json.dumps({'status': 'connected', 'timestamp': datetime.now(timezone.utc).isoformat()})}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield data
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            if q in event_subscribers:
                event_subscribers.remove(q)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
