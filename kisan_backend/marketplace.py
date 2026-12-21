import json
import uuid
import hashlib
import secrets
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel

from .database import db_session
from .config import DATA_MODE
from .auth import require_staff_auth, get_optional_principal, enrich_user_dict
from .events import broadcast_event
from .state_machine import (
    transition_order, record_audit_log, record_notification,
    STATE_DEMAND_POSTED, STATE_ACCEPTED, STATE_PARTNER_ASSIGNED,
    STATE_READY_FOR_PICKUP, STATE_IN_TRANSIT, STATE_DELIVERED, STATE_SETTLED, STATE_CANCELLED
)

router = APIRouter(prefix="/api/v1", tags=["Unified Marketplace & Admin"])


def _gen_otp(default_demo: str) -> str:
    if DATA_MODE == "real":
        return f"{1000 + secrets.randbelow(9000)}"
    return f"{1000 + secrets.randbelow(9000)}" if default_demo == "random" else default_demo


# ============================================================
# USER PROFILES, DOCUMENTS & DEPARTMENT VERIFICATION ROUTING
# ============================================================

@router.get("/users/{user_id}")
def get_user_full_profile(user_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        u = cursor.fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")
        user = enrich_user_dict(dict(u))

        if user["role"] == "farmer":
            cursor.execute("SELECT * FROM farmer_profiles WHERE user_id = ?;", (user_id,))
            fp = cursor.fetchone()
            user["profile"] = dict(fp) if fp else {}
        elif user["role"] == "buyer":
            cursor.execute("SELECT * FROM buyer_profiles WHERE user_id = ?;", (user_id,))
            bp = cursor.fetchone()
            user["profile"] = dict(bp) if bp else {}
        elif user["role"] == "delivery_partner":
            cursor.execute("SELECT * FROM delivery_profiles WHERE user_id = ?;", (user_id,))
            dp = cursor.fetchone()
            cursor.execute("SELECT * FROM vehicles WHERE partner_id = ?;", (user_id,))
            veh = cursor.fetchone()
            user["profile"] = dict(dp) if dp else {}
            user["vehicle"] = dict(veh) if veh else {}

        cursor.execute("SELECT * FROM verification_documents WHERE user_id = ? ORDER BY uploaded_at DESC;", (user_id,))
        user["documents"] = [dict(d) for d in cursor.fetchall()]

        cursor.execute("SELECT * FROM verification_reviews WHERE user_id = ? ORDER BY created_at DESC LIMIT 10;", (user_id,))
        user["reviews"] = [dict(r) for r in cursor.fetchall()]
        from .verification_routing import recommend_review
        user["verification_route"] = recommend_review(user)
        user["reviews"] = [r for r in user["reviews"] if not r["is_internal_note"]]
        for review in user["reviews"]:
            if review.get("action") in ("FIELD_REFERRAL", "REMOTE_REVIEW"):
                review["notes"] = "Additional field check requested." if review["action"] == "FIELD_REFERRAL" else "Returned to central remote review."
        return user


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    preferred_language: Optional[str] = None
    emergency_contact: Optional[str] = None
    farm_name: Optional[str] = None
    farm_size_acres: Optional[float] = None
    district: Optional[str] = None
    village: Optional[str] = None
    address: Optional[str] = None
    business_name: Optional[str] = None
    buyer_type: Optional[str] = None
    gstin: Optional[str] = None
    vehicle_type: Optional[str] = None
    plate_number: Optional[str] = None
    is_online: Optional[bool] = None


@router.put("/users/{user_id}/profile")
def update_user_profile(user_id: str, req: ProfileUpdateRequest, principal: Optional[Dict[str, Any]] = Depends(get_optional_principal)):
    if principal and principal.get("role") != "staff" and principal.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Cannot edit another user's profile.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?;", (user_id,))
        u = cursor.fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")

        now = datetime.now(timezone.utc).isoformat()
        if req.name or req.preferred_language or req.emergency_contact:
            cursor.execute("""
                UPDATE users
                SET name = COALESCE(?, name),
                    preferred_language = COALESCE(?, preferred_language),
                    emergency_contact = COALESCE(?, emergency_contact),
                    updated_at = ?
                WHERE id = ?;
            """, (req.name, req.preferred_language, req.emergency_contact, now, user_id))

        if u["role"] == "farmer":
            cursor.execute("""
                UPDATE farmer_profiles
                SET farm_name = COALESCE(?, farm_name),
                    farm_size_acres = COALESCE(?, farm_size_acres),
                    district = COALESCE(?, district),
                    village = COALESCE(?, village)
                WHERE user_id = ?;
            """, (req.farm_name, req.farm_size_acres, req.district, req.village, user_id))
        elif u["role"] == "buyer":
            cursor.execute("""
                UPDATE buyer_profiles
                SET business_name = COALESCE(?, business_name),
                    buyer_type = COALESCE(?, buyer_type),
                    gstin = COALESCE(?, gstin),
                    address = COALESCE(?, address)
                WHERE user_id = ?;
            """, (req.business_name, req.buyer_type, req.gstin, req.address, user_id))
        elif u["role"] == "delivery_partner":
            if req.is_online is not None:
                cursor.execute("UPDATE delivery_profiles SET is_online = ? WHERE user_id = ?;", (1 if req.is_online else 0, user_id))
            if req.vehicle_type or req.plate_number:
                cursor.execute("""
                    UPDATE vehicles
                    SET vehicle_type = COALESCE(?, vehicle_type),
                        plate_number = COALESCE(?, plate_number)
                    WHERE partner_id = ?;
                """, (req.vehicle_type, req.plate_number, user_id))

        record_audit_log(cursor, "PROFILE_UPDATED", user_id, u["role"], f"users/{user_id}", "Updated account profile details")
        return {"status": "success", "user_id": user_id}


class DocumentUploadRequest(BaseModel):
    doc_type: str
    masked_number: Optional[str] = ""
    file_ref: str
    mime_type: str = "image/jpeg"


@router.post("/users/{user_id}/documents")
def upload_verification_document(user_id: str, req: DocumentUploadRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, role FROM users WHERE id = ?;", (user_id,))
        u = cursor.fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found.")

        doc_id = f"doc_{uuid.uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        f_hash = hashlib.sha256(req.file_ref.encode("utf-8")).hexdigest()[:24]
        cursor.execute("""
            INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, file_hash, mime_type, status, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'SUBMITTED', ?);
        """, (doc_id, user_id, req.doc_type.upper(), req.masked_number, req.file_ref, f_hash, req.mime_type, now))

        cursor.execute("UPDATE users SET kyc_status = 'UNDER_REVIEW', updated_at = ? WHERE id = ? AND kyc_status IN ('REGISTERED', 'NEEDS_INFO');", (now, user_id))
        record_audit_log(cursor, "DOCUMENT_UPLOADED", user_id, u["role"], f"verification_documents/{doc_id}", f"Uploaded {req.doc_type}")
        return {"status": "success", "document_id": doc_id, "kyc_status": "UNDER_REVIEW"}


class PartnerCallRequest(BaseModel):
    call_outcome: str  # GOOD | NEEDS_FOLLOW_UP | NOT_SUITABLE
    rating: int = 5
    notes: str
    agent_id: str = "staff_support"


@router.post("/kyc/{user_id}/support-call")
async def log_partner_support_call(user_id: str, req: PartnerCallRequest, staff: Dict[str, Any] = Depends(require_staff_auth)):
    s_role = staff.get("staff_role", "")
    if s_role not in ("founder", "support_agent", "ops_manager", "ai_review"):
        raise HTTPException(status_code=403, detail="Only Support Agents, Ops Manager, or Founder can log partner verification calls.")

    outcome = req.call_outcome.upper()
    if outcome not in ("GOOD", "NEEDS_FOLLOW_UP", "NOT_SUITABLE"):
        raise HTTPException(status_code=400, detail="call_outcome must be GOOD, NEEDS_FOLLOW_UP, or NOT_SUITABLE.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, role FROM users WHERE id = ?;", (user_id,))
        u = cursor.fetchone()
        if not u or u["role"] != "delivery_partner":
            raise HTTPException(status_code=404, detail="Delivery partner not found.")

        now = datetime.now(timezone.utc).isoformat()
        call_status = "COMPLETED" if outcome == "GOOD" else outcome
        cursor.execute("""
            UPDATE delivery_profiles
            SET support_call_status = ?, support_call_notes = ?, support_agent_id = ?, support_call_rating = ?
            WHERE user_id = ?;
        """, (call_status, req.notes, staff.get("user_id", req.agent_id), req.rating, user_id))

        rev_id = f"rev_{uuid.uuid4().hex[:10]}"
        cursor.execute("""
            INSERT INTO verification_reviews (
                id, user_id, user_role, action, reviewer_id, reviewer_role, call_outcome, rating, notes, created_at
            ) VALUES (?, ?, 'delivery_partner', 'SUPPORT_CALL', ?, ?, ?, ?, ?, ?);
        """, (rev_id, user_id, staff.get("user_id", req.agent_id), s_role, outcome, req.rating, req.notes, now))

        if outcome == "NOT_SUITABLE":
            cursor.execute("UPDATE users SET kyc_status = 'REJECTED', is_verified = 0, rejection_reason = ?, updated_at = ? WHERE id = ?;", (req.notes, now, user_id))

        record_audit_log(
            cursor, "PARTNER_SUPPORT_CALL", staff.get("user_id", req.agent_id), "staff",
            f"users/{user_id}", f"Support call outcome: {outcome} (Rating: {req.rating}/5). {req.notes}"
        )
    await broadcast_event("kyc_updated", {"user_id": user_id, "support_call_status": call_status})
    return {"status": "success", "support_call_status": call_status, "call_outcome": outcome}


# ============================================================
# ADMIN UNIFIED USERS DIRECTORY & FINANCE / DISPUTES
# ============================================================

@router.get("/admin/users")
def admin_list_all_users(
    role: Optional[str] = None,
    kyc_status: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = 500,
    staff: Dict[str, Any] = Depends(require_staff_auth)
):
    with db_session() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT u.id, u.phone, u.name, u.email, u.role, u.kyc_status, u.is_verified,
                   u.phone_verified, u.is_active, u.application_ref, u.assigned_reviewer_id,
                   u.assigned_reviewer_role, u.rejection_reason, u.correction_fields,
                   u.preferred_language, u.is_sample, u.created_at, u.updated_at,
                   fp.farm_name, fp.farm_size_acres, fp.district AS farm_district, fp.village AS farm_village,
                   fp.gps_latitude AS farm_lat, fp.gps_longitude AS farm_lng, fp.crops_grown,
                   bp.business_name, bp.buyer_type, bp.buyer_type_other, bp.gstin, bp.address AS buyer_address, bp.district AS buyer_district,
                   dp.vehicle_id, dp.driving_licence, dp.rc_number, dp.insurance, dp.permit_number,
                   dp.vehicle_category, dp.vehicle_type_other, dp.vehicle_specs, dp.availability_hours,
                   dp.support_call_status, dp.support_call_rating, dp.rating AS partner_rating,
                   v.vehicle_type, v.plate_number, v.capacity_kg, v.has_cold_chain,
                   sp.staff_role, sp.department,
                   COALESCE(w.balance, 0.0) AS wallet_balance
            FROM users u
            LEFT JOIN farmer_profiles fp ON u.id = fp.user_id
            LEFT JOIN buyer_profiles bp ON u.id = bp.user_id
            LEFT JOIN delivery_profiles dp ON u.id = dp.user_id
            LEFT JOIN vehicles v ON dp.vehicle_id = v.id
            LEFT JOIN staff_profiles sp ON u.id = sp.user_id
            LEFT JOIN wallets w ON u.id = w.user_id
            WHERE 1=1
        """
        params = []
        if role and role != "all":
            mapped_role = "delivery_partner" if role == "partner" else role
            sql += " AND u.role = ?"
            params.append(mapped_role)
        if kyc_status and kyc_status != "all":
            sql += " AND u.kyc_status = ?"
            params.append(kyc_status.upper())
        if q:
            like = f"%{q.strip()}%"
            sql += " AND (lower(u.name) LIKE lower(?) OR lower(u.id) LIKE lower(?) OR u.phone LIKE ?)"
            params.extend([like, like, like])
        sql += """
            ORDER BY u.is_sample ASC, CASE
                WHEN u.kyc_status IN ('PENDING_VERIFICATION', 'UNDER_REVIEW', 'CORRECTION_REQUIRED', 'NEEDS_INFO', 'PHONE_VERIFIED', 'OTP_PENDING', 'DRAFT', 'REGISTERED') THEN 0
                ELSE 1
            END, u.created_at DESC LIMIT ?;
        """
        params.append(limit)
        cursor.execute(sql, params)
        rows = [enrich_user_dict(dict(r)) for r in cursor.fetchall()]

        for r in rows:
            cursor.execute("SELECT id, doc_type, masked_number, file_ref, status FROM verification_documents WHERE user_id = ?;", (r["id"],))
            r["documents"] = [dict(d) for d in cursor.fetchall()]
        return rows


@router.get("/admin/payouts")
def list_admin_payouts(staff: Dict[str, Any] = Depends(require_staff_auth)):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT pr.*, u.name AS user_name, u.phone AS user_phone, u.role AS user_role
            FROM payout_requests pr
            JOIN users u ON pr.user_id = u.id
            ORDER BY CASE WHEN pr.status = 'PENDING' THEN 0 ELSE 1 END, pr.requested_at DESC LIMIT 100;
        """)
        return [dict(r) for r in cursor.fetchall()]


class PayoutReleaseRequest(BaseModel):
    utr: str
    reviewer_id: Optional[str] = "staff_finance"


@router.post("/admin/payouts/{payout_id}/release")
def release_admin_payout(payout_id: str, req: PayoutReleaseRequest, staff: Dict[str, Any] = Depends(require_staff_auth)):
    s_role = staff.get("staff_role", "")
    if s_role not in ("founder", "finance_officer"):
        raise HTTPException(status_code=403, detail="Only Finance Officer or Founder can release payouts.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM payout_requests WHERE id = ?;", (payout_id,))
        pr = cursor.fetchone()
        if not pr:
            raise HTTPException(status_code=404, detail="Payout request not found.")
        if pr["status"] in ("APPROVED", "PROCESSED"):
            return {"status": "success", "message": "Payout already processed.", "payout_id": payout_id}

        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("UPDATE payout_requests SET status = 'PROCESSED', processed_at = ? WHERE id = ?;", (now, payout_id))
        cursor.execute("""
            UPDATE wallets
            SET pending_withdrawal = MAX(0.0, pending_withdrawal - ?), updated_at = ?
            WHERE user_id = ?;
        """, (pr["amount"], now, pr["user_id"]))
        record_audit_log(
            cursor, "RELEASE_PAYOUT", staff.get("user_id", req.reviewer_id), "staff",
            f"payout_requests/{payout_id}", f"Released Rs {pr['amount']} via {pr['payout_method']} UTR: {req.utr}"
        )
        record_notification(
            cursor, pr["user_id"], "farmer",
            "Payout Settled to Bank/UPI",
            f"Rs {pr['amount']:.2f} payout processed. Reference UTR: {req.utr}.",
            "payout_processed"
        )
        return {"status": "success", "payout_id": payout_id, "utr": req.utr, "new_status": "PROCESSED"}


@router.get("/admin/reconciliation")
def get_gst_reconciliation(limit: int = 50, staff: Dict[str, Any] = Depends(require_staff_auth)):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT o.id AS order_id, o.order_number, u_b.name AS buyer_name,
                   o.total_amount, o.produce_total, o.delivery_fee, o.payment_status, o.status, o.updated_at,
                   c.name_en AS crop_name
            FROM orders o
            JOIN users u_b ON o.buyer_id = u_b.id
            JOIN crops c ON o.crop_id = c.id
            WHERE o.status IN ('DELIVERED', 'SETTLED')
            ORDER BY o.updated_at DESC LIMIT ?;
        """, (limit,))
        rows = []
        for r in cursor.fetchall():
            deliv = float(r["delivery_fee"] or 0.0)
            taxable_logistics = round(deliv / 1.18, 2) if deliv > 0 else 0.0
            cgst = round(taxable_logistics * 0.09, 2)
            sgst = round(taxable_logistics * 0.09, 2)
            rows.append({
                "orderId": r["order_number"],
                "buyerName": r["buyer_name"],
                "cropName": r["crop_name"],
                "grossAmount": float(r["total_amount"]),
                "farmerShare": float(r["produce_total"]),
                "logisticsShare": deliv,
                "platformCommission": 0.0,
                "cgstLogistics": cgst,
                "sgstLogistics": sgst,
                "produceGst": 0.0,
                "status": "Matched & Balanced" if r["payment_status"] == "SETTLED" else "Escrow Settled Pending",
                "date": (r["updated_at"] or "")[:10],
            })
        return rows


# ============================================================
# LISTINGS CRUD & DEMAND RESPONSES / NEGOTIATION
# ============================================================

class ListingUpdateRequest(BaseModel):
    quantity: Optional[float] = None
    price: Optional[float] = None
    quality_grade: Optional[str] = None
    status: Optional[str] = None  # AVAILABLE | PAUSED | REMOVED
    variety: Optional[str] = None
    description: Optional[str] = None


@router.put("/listings/{listing_id}")
def update_listing(listing_id: str, req: ListingUpdateRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM listings WHERE id = ?;", (listing_id,))
        lst = cursor.fetchone()
        if not lst:
            raise HTTPException(status_code=404, detail="Listing not found.")

        cursor.execute("SELECT id, kyc_status, is_active FROM users WHERE id = ?;", (lst["farmer_id"],))
        f_user = cursor.fetchone()
        if not f_user or f_user["is_active"] == 0 or f_user["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if f_user["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified farmers can modify listings.")

        now = datetime.now(timezone.utc).isoformat()
        new_status = req.status.upper() if req.status else lst["status"]
        is_avail = 1 if new_status == "AVAILABLE" and (req.quantity if req.quantity is not None else lst["quantity"]) > 0 else 0

        cursor.execute("""
            UPDATE listings
            SET quantity = COALESCE(?, quantity),
                price = COALESCE(?, price),
                quality_grade = COALESCE(?, quality_grade),
                variety = COALESCE(?, variety),
                description = COALESCE(?, description),
                status = ?,
                is_available = ?,
                updated_at = ?
            WHERE id = ?;
        """, (req.quantity, req.price, req.quality_grade, req.variety, req.description, new_status, is_avail, now, listing_id))

        record_audit_log(cursor, "LISTING_UPDATED", lst["farmer_id"], "farmer", f"listings/{listing_id}", f"Updated listing status={new_status}")
        cursor.execute("SELECT * FROM listings WHERE id = ?;", (listing_id,))
        return dict(cursor.fetchone())


@router.delete("/listings/{listing_id}")
def delete_listing(listing_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM listings WHERE id = ?;", (listing_id,))
        lst = cursor.fetchone()
        if not lst:
            raise HTTPException(status_code=404, detail="Listing not found.")
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("UPDATE listings SET status = 'REMOVED', is_available = 0, updated_at = ? WHERE id = ?;", (now, listing_id))
        record_audit_log(cursor, "LISTING_REMOVED", lst["farmer_id"], "farmer", f"listings/{listing_id}", "Farmer removed crop listing")
        return {"status": "success", "listing_id": listing_id}


@router.get("/demands")
def list_open_demands(crop_id: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT o.*, c.name_en AS crop_name, c.name_ta AS crop_name_ta, c.name_hi AS crop_name_hi,
                   u_b.name AS buyer_name, u_b.phone AS buyer_phone,
                   loc_d.name AS drop_location_name, loc_d.latitude AS drop_lat, loc_d.longitude AS drop_lng
            FROM orders o
            JOIN crops c ON o.crop_id = c.id
            JOIN users u_b ON o.buyer_id = u_b.id
            LEFT JOIN locations loc_d ON o.drop_location_id = loc_d.id
            WHERE o.status = 'DEMAND_POSTED'
        """
        params = []
        if crop_id:
            sql += " AND o.crop_id = ?"
            params.append(crop_id)
        sql += " ORDER BY o.created_at DESC LIMIT 100;"
        cursor.execute(sql, params)
        return [dict(r) for r in cursor.fetchall()]


class DemandRespondRequest(BaseModel):
    farmer_id: str
    offered_price: Optional[float] = None
    offered_qty: Optional[float] = None
    action: str = "ACCEPT"  # ACCEPT | COUNTER
    note: Optional[str] = ""


@router.post("/demands/{order_id}/respond")
def respond_to_demand(order_id: str, req: DemandRespondRequest):
    from .state_machine import transition_order, STATE_ACCEPTED
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?;", (order_id,))
        order = cursor.fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Demand/Order not found.")
        cursor.execute("SELECT id, name, kyc_status FROM users WHERE id = ?;", (req.farmer_id,))
        farmer = cursor.fetchone()
        if not farmer or farmer["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="VERIFICATION_REQUIRED: Verified farmer status required to respond to demands.")

        eff_price = float(req.offered_price) if req.offered_price is not None else float(order["agreed_price"] or 0.0)
        eff_qty = float(req.offered_qty) if req.offered_qty is not None else float(order["quantity"] or 1.0)
        act = req.action.upper()

        now = datetime.now(timezone.utc).isoformat()
        rid = f"rsp_{uuid.uuid4().hex[:8]}"
        cursor.execute("""
            INSERT INTO demand_responses (id, demand_id, order_id, farmer_id, farmer_name, offered_price, offered_qty, note, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (rid, order_id, order_id, req.farmer_id, farmer["name"], eff_price, eff_qty, req.note, act, now))

        if act == "ACCEPT" and order["status"] == "DEMAND_POSTED":
            cursor.execute("UPDATE orders SET farmer_id = ?, updated_at = ? WHERE id = ?;", (req.farmer_id, now, order_id))

        record_notification(
            cursor, order["buyer_id"], "buyer",
            f"Farmer Response on {order['order_number']}",
            f"{farmer['name']} {'accepted' if act == 'ACCEPT' else 'offered'} {eff_qty}kg at Rs {eff_price}/kg. {req.note or ''}",
            "demand_response", order_id
        )

    if act == "ACCEPT":
        ok, msg, _ = transition_order(order_id, STATE_ACCEPTED, req.farmer_id, "farmer", note=req.note or "Farmer accepted demand")
        if not ok:
            raise HTTPException(status_code=400, detail=msg)
    return {"status": "success", "response_id": rid, "order_status": "ACCEPTED" if act == "ACCEPT" else order["status"]}


# ============================================================
# CART CHECKOUT & ORDER DELIVERY DISPATCH / STATUS LIFECYCLE
# ============================================================

class CheckoutItem(BaseModel):
    listing_id: Optional[str] = None
    farmer_id: str
    crop_id: str
    quantity: float
    unit_price: float
    unit: str = "kg"


class CheckoutRequest(BaseModel):
    buyer_id: str
    items: List[CheckoutItem]
    fulfillment_mode: str = "branch_b_partner"  # branch_a_pickup | branch_b_partner
    drop_location_id: str = "loc_cbe_central"
    delivery_address: Optional[str] = ""
    payment_method: str = "KisanAI Sandbox Escrow"


@router.post("/orders/checkout")
def checkout_orders(req: CheckoutRequest):
    if not req.items:
        raise HTTPException(status_code=400, detail="Cart is empty.")

    created_orders = []
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, kyc_status, is_active FROM users WHERE id = ?;", (req.buyer_id,))
        buyer = cursor.fetchone()
        if not buyer:
            raise HTTPException(status_code=404, detail="Buyer account not found.")
        if buyer["is_active"] == 0 or buyer["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if buyer["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified buyers can place produce orders.")

        now = datetime.now(timezone.utc).isoformat()
        for item in req.items:
            if item.quantity <= 0 or item.unit_price <= 0:
                raise HTTPException(status_code=400, detail="Item quantity and price must be positive.")

            # Resolve crop
            cursor.execute("SELECT id, name_en FROM crops WHERE id = ? OR lower(name_en) = lower(?);", (item.crop_id, item.crop_id))
            crop = cursor.fetchone()
            crop_id = crop["id"] if crop else "crop_001"

            # Check and decrement listing stock atomically if listing_id provided
            pickup_loc = "loc_udumalpet"
            if item.listing_id:
                cursor.execute("SELECT * FROM listings WHERE id = ?;", (item.listing_id,))
                lst = cursor.fetchone()
                if lst:
                    if float(lst["quantity"]) < item.quantity:
                        raise HTTPException(status_code=400, detail=f"Insufficient stock in listing {item.listing_id}.")
                    new_qty = round(float(lst["quantity"]) - item.quantity, 2)
                    cursor.execute("""
                        UPDATE listings
                        SET quantity = ?, is_available = ?, status = ?, updated_at = ?
                        WHERE id = ?;
                    """, (new_qty, 1 if new_qty > 0 else 0, "AVAILABLE" if new_qty > 0 else "SOLD_OUT", now, item.listing_id))
                    pickup_loc = lst["location_id"]

            oid = f"ORD-{uuid.uuid4().hex[:6].upper()}"
            produce_tot = round(item.quantity * item.unit_price, 2)
            deliv_fee = 450.0 if req.fulfillment_mode == "branch_b_partner" else 0.0
            tot_amt = produce_tot + deliv_fee
            init_status = "ACCEPTED"
            d_otp = _gen_otp("random")
            p_otp = _gen_otp("random")

            cursor.execute("""
                INSERT INTO orders (
                    id, order_number, buyer_id, farmer_id, crop_id, agreed_price, quantity, unit,
                    total_amount, produce_total, delivery_fee, fulfillment_mode, status, payment_status,
                    pickup_location_id, drop_location_id, delivery_otp, pickup_otp, is_seed, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ESCROW_RESERVED (SANDBOX)', ?, ?, ?, ?, ?, ?, ?);
            """, (
                oid, oid, req.buyer_id, item.farmer_id, crop_id, item.unit_price, item.quantity, item.unit,
                tot_amt, produce_tot, deliv_fee, req.fulfillment_mode, init_status,
                pickup_loc, req.drop_location_id, d_otp, p_otp, 1 if DATA_MODE == "sample" else 0, now, now
            ))

            cursor.execute("""
                INSERT INTO order_events (id, order_id, previous_status, new_status, actor_id, actor_role, note, timestamp)
                VALUES (?, ?, NULL, ?, ?, 'buyer', ?, ?);
            """, (f"evt_{oid}_01", oid, init_status, req.buyer_id, f"Buyer checked out via {req.payment_method}", now))

            record_audit_log(
                cursor, "ORDER_CHECKOUT", req.buyer_id, "buyer", f"orders/{oid}",
                f"Placed order {oid} for {item.quantity}{item.unit} (Escrow Rs {tot_amt})"
            )
            record_notification(
                cursor, item.farmer_id, "farmer",
                f"New Order {oid}",
                f"{buyer['name']} ordered {item.quantity}{item.unit} via {req.fulfillment_mode}.",
                "new_order", oid
            )
            created_orders.append({
                "order_id": oid,
                "total_amount": tot_amt,
                "status": init_status,
                "payment_status": "ESCROW_RESERVED (SANDBOX)"
            })

    return {"status": "success", "orders": created_orders}


class AssignPartnerRequest(BaseModel):
    partner_id: str
    actor_id: str = "staff_ops"
    actor_role: str = "staff"


@router.post("/orders/{order_id}/assign")
def assign_delivery_partner(order_id: str, req: AssignPartnerRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE id = ?;", (order_id,))
        order = cursor.fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found.")
        cursor.execute("SELECT id, name, kyc_status, is_active FROM users WHERE id = ? AND role = 'delivery_partner';", (req.partner_id,))
        partner = cursor.fetchone()
        if not partner:
            raise HTTPException(status_code=404, detail="Delivery partner not found.")
        if partner["is_active"] == 0 or partner["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Delivery partner account is suspended.")
        if partner["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified delivery partners can accept or be assigned deliveries.")

        now = datetime.now(timezone.utc).isoformat()
        target_st = STATE_PARTNER_ASSIGNED if order["status"] in ("DEMAND_POSTED", "ACCEPTED") else order["status"]
        cursor.execute("""
            UPDATE orders SET delivery_partner_id = ?, status = ?, updated_at = ? WHERE id = ?;
        """, (req.partner_id, target_st, now, order_id))

        cursor.execute("SELECT id FROM vehicles WHERE partner_id = ? LIMIT 1;", (req.partner_id,))
        v = cursor.fetchone()
        veh_id = v["id"] if v else None

        cursor.execute("SELECT id FROM deliveries WHERE order_id = ?;", (order_id,))
        if cursor.fetchone():
            cursor.execute("UPDATE deliveries SET partner_id = ?, vehicle_id = ?, status = 'ASSIGNED' WHERE order_id = ?;", (req.partner_id, veh_id, order_id))
        else:
            cursor.execute("""
                INSERT INTO deliveries (id, order_id, partner_id, vehicle_id, distance_km, eta_minutes, status)
                VALUES (?, ?, ?, ?, 42.5, 55, 'ASSIGNED');
            """, (f"del_{order_id}", order_id, req.partner_id, veh_id))

        cursor.execute("""
            INSERT INTO order_events (id, order_id, previous_status, new_status, actor_id, actor_role, note, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (f"evt_{uuid.uuid4().hex[:10]}", order_id, order["status"], target_st, req.actor_id, req.actor_role, f"Assigned to {partner['name']}", now))

        record_audit_log(cursor, "PARTNER_ASSIGNED", req.actor_id, req.actor_role, f"orders/{order_id}", f"Assigned partner {partner['name']}")
        record_notification(cursor, req.partner_id, "delivery_partner", "New Delivery Assigned", f"Order {order['order_number']} assigned to you.", "delivery_assigned", order_id)
        return {"status": "success", "order_id": order_id, "partner_id": req.partner_id, "partner_name": partner["name"], "order_status": target_st}


class OrderStatusStepRequest(BaseModel):
    status: str  # READY_FOR_PICKUP | IN_TRANSIT | CANCELLED
    actor_id: str
    actor_role: str = "delivery_partner"
    otp: Optional[str] = None
    note: Optional[str] = ""
    proof_photo_ref: Optional[str] = None


@router.post("/orders/{order_id}/status")
def update_order_status_step(order_id: str, req: OrderStatusStepRequest):
    ok, msg, data = transition_order(
        order_id=order_id,
        target_status=req.status.upper(),
        actor_id=req.actor_id,
        actor_role=req.actor_role,
        note=req.note or "",
        otp=req.otp
    )
    if not ok:
        raise HTTPException(status_code=400, detail=msg)
    if req.proof_photo_ref:
        with db_session() as conn:
            conn.execute("UPDATE orders SET proof_photo_ref = ? WHERE id = ?;", (req.proof_photo_ref, order_id))
    return {"status": "success", "message": msg, "order": data}


@router.get("/deliveries/available")
def list_available_deliveries():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT o.*, c.name_en AS crop_name, u_f.name AS farmer_name, u_b.name AS buyer_name,
                   loc_p.name AS pickup_location_name, loc_d.name AS drop_location_name
            FROM orders o
            JOIN crops c ON o.crop_id = c.id
            LEFT JOIN users u_f ON o.farmer_id = u_f.id
            JOIN users u_b ON o.buyer_id = u_b.id
            LEFT JOIN locations loc_p ON o.pickup_location_id = loc_p.id
            LEFT JOIN locations loc_d ON o.drop_location_id = loc_d.id
            WHERE o.fulfillment_mode = 'branch_b_partner'
              AND o.delivery_partner_id IS NULL
              AND o.status IN ('ACCEPTED', 'READY_FOR_PICKUP')
            ORDER BY o.created_at DESC LIMIT 50;
        """)
        return [dict(r) for r in cursor.fetchall()]


@router.get("/deliveries/partners")
def list_delivery_partners():
    """Returns verified/active delivery partners and their vehicles for mutual assignment."""
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.id, u.name, u.phone, u.kyc_status, u.is_active,
                   COALESCE(v.vehicle_type, dp.vehicle_category, 'Mini Goods Carrier') AS vehicle_type,
                   COALESCE(v.plate_number, '') AS vehicle_number,
                   COALESCE(v.capacity_kg, 1000.0) AS capacity_kg,
                   dp.vehicle_category, dp.vehicle_type_other,
                   dp.rating, dp.total_deliveries, dp.is_online AS is_available,
                   COALESCE(v.has_cold_chain, 0) AS has_cold_chain
            FROM users u
            JOIN delivery_profiles dp ON u.id = dp.user_id
            LEFT JOIN vehicles v ON v.partner_id = u.id
            WHERE u.role = 'delivery_partner' AND u.is_active = 1
            ORDER BY (CASE WHEN u.kyc_status = 'APPROVED' THEN 0 ELSE 1 END), dp.rating DESC
            LIMIT 50;
        """)
        return [dict(r) for r in cursor.fetchall()]


# ============================================================
# DISPUTES, QUALITY HITL, NOTIFICATIONS, SUPPORT LIST, OFFLINE SYNC
# ============================================================

@router.get("/disputes")
def list_disputes():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT d.*, o.order_number, o.total_amount, u_r.name AS raised_by_name, u_r.role AS raised_by_role,
                   u_f.name AS farmer_name, u_b.name AS buyer_name, u_p.name AS partner_name
            FROM disputes d
            JOIN orders o ON d.order_id = o.id
            JOIN users u_r ON d.raised_by = u_r.id
            LEFT JOIN users u_f ON o.farmer_id = u_f.id
            JOIN users u_b ON o.buyer_id = u_b.id
            LEFT JOIN users u_p ON o.delivery_partner_id = u_p.id
            ORDER BY CASE WHEN d.status = 'OPEN' THEN 0 ELSE 1 END, d.created_at DESC;
        """)
        return [dict(r) for r in cursor.fetchall()]


class DisputeCreateRequest(BaseModel):
    order_id: str
    raised_by: str
    reason: str


@router.post("/disputes")
def create_dispute(req: DisputeCreateRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM orders WHERE id = ?;", (req.order_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Order not found.")
        did = f"DSP-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("""
            INSERT INTO disputes (id, order_id, raised_by, reason, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'OPEN', ?, ?);
        """, (did, req.order_id, req.raised_by, req.reason, now, now))
        cursor.execute("UPDATE orders SET status = 'DISPUTED', updated_at = ? WHERE id = ?;", (now, req.order_id))
        record_audit_log(cursor, "DISPUTE_CREATED", req.raised_by, "user", f"disputes/{did}", req.reason)
        return {"status": "success", "dispute_id": did}


class DisputeResolveRequest(BaseModel):
    action_type: str
    notes: str
    resolution_amount: float = 0.0
    resolved_by: str = "staff_ops"


@router.post("/disputes/{dispute_id}/resolve")
def resolve_dispute(dispute_id: str, req: DisputeResolveRequest, staff: Dict[str, Any] = Depends(require_staff_auth)):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM disputes WHERE id = ?;", (dispute_id,))
        d = cursor.fetchone()
        if not d:
            raise HTTPException(status_code=404, detail="Dispute not found.")
        now = datetime.now(timezone.utc).isoformat()
        resolver = staff.get("user_id", req.resolved_by)
        cursor.execute("""
            UPDATE disputes
            SET status = 'RESOLVED', resolution_notes = ?, resolution_amount = ?, resolved_by = ?, updated_at = ?
            WHERE id = ?;
        """, (f"{req.action_type}: {req.notes}", req.resolution_amount, resolver, now, dispute_id))
        record_audit_log(cursor, "RESOLVE_DISPUTE", resolver, "staff", f"disputes/{dispute_id}", f"{req.action_type}: {req.notes}")
        return {"status": "success", "dispute_id": dispute_id}


@router.get("/quality/scans")
def list_quality_scans(limit: int = 50):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT q.*, u.name AS farmer_name, c.name_en AS crop_name
            FROM quality_scans q
            JOIN users u ON q.user_id = u.id
            JOIN crops c ON q.crop_id = c.id
            ORDER BY q.created_at DESC LIMIT ?;
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]


@router.get("/quality/corrections")
def list_quality_corrections():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quality_corrections ORDER BY CASE WHEN status = 'PENDING_REVIEW' THEN 0 ELSE 1 END, created_at DESC;")
        return [dict(r) for r in cursor.fetchall()]


class QualityCorrectionCreate(BaseModel):
    scan_id: Optional[str] = None
    certificate_id: Optional[str] = None
    farmer_id: Optional[str] = None
    crop_name: str
    detected_crop: str
    system_grade: str
    system_defect_pct: float = 0.0
    user_correction: str
    reason: str


@router.post("/quality/corrections")
def submit_quality_correction(req: QualityCorrectionCreate):
    with db_session() as conn:
        cursor = conn.cursor()
        cid = f"QCR-{uuid.uuid4().hex[:6].upper()}"
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("""
            INSERT INTO quality_corrections (
                id, scan_id, certificate_id, farmer_id, crop_name, detected_crop,
                system_grade, system_defect_pct, user_correction, reason, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_REVIEW', ?);
        """, (cid, req.scan_id, req.certificate_id, req.farmer_id, req.crop_name, req.detected_crop, req.system_grade, req.system_defect_pct, req.user_correction, req.reason, now))
        record_audit_log(cursor, "QUALITY_CORRECTION_SUBMITTED", req.farmer_id or "mobile_user", "farmer", f"quality_corrections/{cid}", req.reason)
        return {"status": "success", "id": cid}


class QualityReviewRequest(BaseModel):
    final_grade: str
    status: str = "APPROVED"


@router.post("/quality/corrections/{corr_id}/review")
def review_quality_correction(corr_id: str, req: QualityReviewRequest, staff: Dict[str, Any] = Depends(require_staff_auth)):
    s_role = staff.get("staff_role", "")
    if s_role not in ("founder", "quality_agronomist"):
        raise HTTPException(status_code=403, detail="Only Quality Agronomist or Founder can override grades.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM quality_corrections WHERE id = ?;", (corr_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Correction record not found.")
        now = datetime.now(timezone.utc).isoformat()
        cursor.execute("""
            UPDATE quality_corrections
            SET final_grade = ?, status = ?, reviewer_id = ?, reviewed_at = ?
            WHERE id = ?;
        """, (req.final_grade, req.status.upper(), staff.get("user_id", "staff_quality"), now, corr_id))
        record_audit_log(cursor, "HITL_GRADE_OVERRIDE", staff.get("user_id", "staff_quality"), "staff", f"quality_corrections/{corr_id}", f"Locked grade as {req.final_grade}")
        return {"status": "success", "id": corr_id, "final_grade": req.final_grade}


@router.get("/support/tickets")
def list_all_support_tickets(user_id: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        if user_id:
            cursor.execute("""
                SELECT t.*, u.name AS user_name, u.phone AS user_phone
                FROM support_tickets t JOIN users u ON t.user_id = u.id
                WHERE t.user_id = ? ORDER BY t.updated_at DESC;
            """, (user_id,))
        else:
            cursor.execute("""
                SELECT t.*, u.name AS user_name, u.phone AS user_phone
                FROM support_tickets t JOIN users u ON t.user_id = u.id
                ORDER BY CASE WHEN t.status = 'OPEN' THEN 0 ELSE 1 END, t.updated_at DESC LIMIT 100;
            """)
        tickets = [dict(t) for t in cursor.fetchall()]
        for t in tickets:
            cursor.execute("SELECT * FROM support_messages WHERE ticket_id = ? ORDER BY timestamp ASC;", (t["id"],))
            t["messages"] = [dict(m) for m in cursor.fetchall()]
        return tickets


@router.get("/notifications/{user_id}")
def get_user_notifications(user_id: str, limit: int = 50):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT * FROM notifications
            WHERE recipient_id = ? OR recipient_id = 'all'
            ORDER BY created_at DESC LIMIT ?;
        """, (user_id, limit))
        return [dict(r) for r in cursor.fetchall()]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str):
    with db_session() as conn:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ?;", (notif_id,))
        return {"status": "success"}


class OfflineMutationItem(BaseModel):
    client_mutation_id: str
    user_id: str
    action_type: str  # CREATE_LISTING | CREATE_DEMAND | ORDER_STATUS
    payload: Dict[str, Any]


@router.post("/sync/batch")
def process_offline_sync_batch(items: List[OfflineMutationItem]):
    results = []
    with db_session() as conn:
        cursor = conn.cursor()
        now = datetime.now(timezone.utc).isoformat()
        for item in items:
            # Idempotency check prevents duplicate submissions on retry
            cursor.execute("SELECT server_entity_id FROM offline_sync_receipts WHERE client_mutation_id = ?;", (item.client_mutation_id,))
            existing = cursor.fetchone()
            if existing:
                results.append({
                    "client_mutation_id": item.client_mutation_id,
                    "status": "ALREADY_SYNCED",
                    "server_entity_id": existing["server_entity_id"]
                })
                continue

            server_id = None
            try:
                p = item.payload
                if item.action_type == "CREATE_LISTING":
                    cursor.execute("SELECT kyc_status FROM users WHERE id = ?;", (item.user_id,))
                    u = cursor.fetchone()
                    if not u or u["kyc_status"] != "APPROVED":
                        results.append({"client_mutation_id": item.client_mutation_id, "status": "FAILED", "error": "VERIFICATION_REQUIRED"})
                        continue
                    server_id = f"LST-{uuid.uuid4().hex[:6].upper()}"
                    cursor.execute("""
                        INSERT INTO listings (id, farmer_id, crop_id, quantity, unit, price, quality_grade, location_id, is_available, is_seed, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 0, ?);
                    """, (server_id, item.user_id, p.get("crop_id", "crop_001"), float(p.get("quantity", 50)), p.get("unit", "kg"), float(p.get("price", 30)), p.get("quality_grade", "Grade A"), p.get("location_id", "loc_udumalpet"), now))
                elif item.action_type == "CREATE_DEMAND":
                    server_id = f"ORD-{uuid.uuid4().hex[:6].upper()}"
                    qty = float(p.get("quantity", 50))
                    price = float(p.get("target_price", 30))
                    prod_tot = round(qty * price, 2)
                    deliv_fee = 450.0 if p.get("delivery_mode", "delivery_partner") == "delivery_partner" else 0.0
                    cursor.execute("""
                        INSERT INTO orders (
                            id, order_number, buyer_id, crop_id, agreed_price, quantity, unit,
                            total_amount, produce_total, delivery_fee, fulfillment_mode, status, payment_status,
                            drop_location_id, delivery_otp, pickup_otp, is_seed, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 'kg', ?, ?, ?, ?, 'DEMAND_POSTED', 'ESCROW_RESERVED', ?, ?, ?, 0, ?, ?);
                    """, (server_id, server_id, item.user_id, p.get("crop_id", "crop_001"), price, qty, prod_tot + deliv_fee, prod_tot, deliv_fee, p.get("delivery_mode", "delivery_partner"), p.get("destination_location_id", "loc_cbe_central"), _gen_otp("random"), _gen_otp("random"), now, now))

                cursor.execute("""
                    INSERT INTO offline_sync_receipts (client_mutation_id, user_id, action_type, server_entity_id, synced_at)
                    VALUES (?, ?, ?, ?, ?);
                """, (item.client_mutation_id, item.user_id, item.action_type, server_id, now))
                results.append({"client_mutation_id": item.client_mutation_id, "status": "SYNCED", "server_entity_id": server_id})
            except Exception as e:
                results.append({"client_mutation_id": item.client_mutation_id, "status": "FAILED", "error": str(e)})

    return {"status": "completed", "results": results}
