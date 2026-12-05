import uuid
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from .database import db_session
from .config import DATA_MODE
from .state_machine import (
    record_audit_log, record_notification, STATE_ACCEPTED, STATE_PARTNER_ASSIGNED, STATE_READY_FOR_PICKUP
)

router = APIRouter(prefix="/api/v1", tags=["Auctions & KisanPool"])


def _compute_dutch_price(row: Dict[str, Any]) -> float:
    if row["mode"] != "DUTCH" or row["status"] != "LIVE":
        return float(row["current_price"])
    try:
        starts = datetime.fromisoformat(row["starts_at"].replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        elapsed_sec = max(0.0, (now - starts).total_seconds())
        interval = max(1, int(row["step_interval_sec"] or 300))
        steps = int(elapsed_sec // interval)
        dropped = float(row["start_price"]) - steps * float(row["price_step"] or 1.0)
        floor_price = float(row["min_price"] or 0.0)
        return round(max(floor_price, dropped), 2)
    except Exception:
        return float(row["current_price"])


class AuctionCreateRequest(BaseModel):
    farmer_id: str
    crop_id: str
    variety: Optional[str] = "Standard Grade"
    mode: str = "ASCENDING"  # ASCENDING | DUTCH
    quantity_kg: float
    unit: str = "kg"
    start_price: float
    min_price: float = 0.0
    price_step: float = 1.0
    step_interval_sec: int = 300
    duration_minutes: int = 120
    anti_snipe_sec: int = 120
    location_id: str = "loc_udumalpet"
    quality_grade: str = "Grade A"
    lot_id: Optional[str] = None


@router.get("/auctions")
def list_auctions(status: Optional[str] = None, mode: Optional[str] = None, farmer_id: Optional[str] = None):
    with db_session() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT a.*, u.name AS farmer_name, c.name_en, c.name_ta, c.name_hi, loc.name AS location_name
            FROM auctions a
            JOIN users u ON a.farmer_id = u.id
            JOIN crops c ON a.crop_id = c.id
            LEFT JOIN locations loc ON a.location_id = loc.id
            WHERE 1=1
        """
        params = []
        if status:
            sql += " AND a.status = ?"
            params.append(status.upper())
        if mode:
            sql += " AND a.mode = ?"
            params.append(mode.upper())
        if farmer_id:
            sql += " AND a.farmer_id = ?"
            params.append(farmer_id)
        sql += " ORDER BY a.created_at DESC;"
        cursor.execute(sql, params)
        rows = [dict(r) for r in cursor.fetchall()]

        now = datetime.now(timezone.utc)
        for r in rows:
            if r["mode"] == "DUTCH" and r["status"] == "LIVE":
                r["current_price"] = _compute_dutch_price(r)
            try:
                ends = datetime.fromisoformat(r["ends_at"].replace("Z", "+00:00"))
                if r["status"] == "LIVE" and now >= ends:
                    r["status"] = "COMPLETED"
            except Exception:
                pass
        return rows


@router.post("/auctions")
def create_auction(req: AuctionCreateRequest):
    mode = req.mode.upper()
    if mode not in ("ASCENDING", "DUTCH"):
        raise HTTPException(status_code=400, detail="Auction mode must be ASCENDING or DUTCH.")
    if req.quantity_kg <= 0 or req.start_price <= 0:
        raise HTTPException(status_code=400, detail="Quantity and starting price must be positive.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, kyc_status FROM users WHERE id = ?;", (req.farmer_id,))
        farmer = cursor.fetchone()
        if not farmer:
            raise HTTPException(status_code=404, detail="Farmer account not found.")
        if farmer["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="VERIFICATION_REQUIRED: Only verified farmers can launch auctions.")

        cursor.execute("SELECT id, name_en FROM crops WHERE id = ? OR lower(name_en) = lower(?);", (req.crop_id, req.crop_id))
        crop = cursor.fetchone()
        if not crop:
            cursor.execute("SELECT id, name_en FROM crops WHERE lower(?) LIKE '%' || lower(name_en) || '%' LIMIT 1;", (req.crop_id,))
            crop = cursor.fetchone()
        if not crop:
            cursor.execute("SELECT id, name_en FROM crops LIMIT 1;")
            crop = cursor.fetchone()
        if not crop:
            raise HTTPException(status_code=404, detail="Crop not found.")

        now_dt = datetime.now(timezone.utc)
        ends_dt = now_dt + timedelta(minutes=max(10, req.duration_minutes))
        aid = f"auc_{uuid.uuid4().hex[:8]}"
        anum = f"AUC-{uuid.uuid4().hex[:5].upper()}"

        cursor.execute("""
            INSERT INTO auctions (
                id, auction_number, farmer_id, crop_id, crop_name, variety, mode,
                quantity_kg, unit, start_price, current_price, min_price, price_step,
                step_interval_sec, anti_snipe_sec, location_id, quality_grade, lot_id,
                status, is_seed, starts_at, ends_at, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'LIVE', ?, ?, ?, ?);
        """, (
            aid, anum, req.farmer_id, crop["id"], crop["name_en"], req.variety or "Standard Grade", mode,
            req.quantity_kg, req.unit, req.start_price, req.start_price, req.min_price, req.price_step,
            req.step_interval_sec, req.anti_snipe_sec, req.location_id, req.quality_grade, req.lot_id,
            1 if DATA_MODE == "sample" else 0, now_dt.isoformat(), ends_dt.isoformat(), now_dt.isoformat()
        ))

        record_audit_log(
            cursor, "AUCTION_CREATED", req.farmer_id, "farmer", f"auctions/{aid}",
            f"Started {mode} auction {anum} for {req.quantity_kg}{req.unit} {crop['name_en']} at Rs {req.start_price}"
        )
        cursor.execute("SELECT * FROM auctions WHERE id = ?;", (aid,))
        return dict(cursor.fetchone())


@router.get("/auctions/{auction_id}")
def get_auction_detail(auction_id: str):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.*, u.name AS farmer_name, c.name_en, c.name_ta, c.name_hi, loc.name AS location_name
            FROM auctions a
            JOIN users u ON a.farmer_id = u.id
            JOIN crops c ON a.crop_id = c.id
            LEFT JOIN locations loc ON a.location_id = loc.id
            WHERE a.id = ? OR a.auction_number = ?;
        """, (auction_id, auction_id))
        auc = cursor.fetchone()
        if not auc:
            raise HTTPException(status_code=404, detail="Auction not found.")
        auc_dict = dict(auc)
        if auc_dict["mode"] == "DUTCH" and auc_dict["status"] == "LIVE":
            auc_dict["current_price"] = _compute_dutch_price(auc_dict)

        cursor.execute("SELECT * FROM auction_bids WHERE auction_id = ? ORDER BY created_at DESC;", (auc_dict["id"],))
        bids = [dict(b) for b in cursor.fetchall()]
        auc_dict["bids"] = bids
        return auc_dict


class AuctionBidRequest(BaseModel):
    bidder_id: str
    amount: float
    max_proxy_amount: Optional[float] = None


@router.post("/auctions/{auction_id}/bid")
def place_auction_bid(auction_id: str, req: AuctionBidRequest):
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM auctions WHERE id = ? OR auction_number = ?;", (auction_id, auction_id))
        auc = cursor.fetchone()
        if not auc:
            raise HTTPException(status_code=404, detail="Auction not found.")
        if auc["status"] != "LIVE":
            raise HTTPException(status_code=400, detail="This auction is no longer live.")
        if auc["mode"] != "ASCENDING":
            raise HTTPException(status_code=400, detail="Dutch auctions use direct buy-now acceptance, not ascending bids.")

        cursor.execute("SELECT id, name, role, kyc_status, is_active FROM users WHERE id = ?;", (req.bidder_id,))
        bidder = cursor.fetchone()
        if not bidder:
            raise HTTPException(status_code=404, detail="Bidder account not found.")
        if bidder["is_active"] == 0 or bidder["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if bidder["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified buyers can bid on auctions.")
        if bidder["id"] == auc["farmer_id"]:
            raise HTTPException(status_code=400, detail="Farmer cannot bid on their own auction.")

        min_required = float(auc["current_price"]) + (float(auc["price_step"]) if auc["bid_count"] > 0 else 0.0)
        if req.amount < min_required:
            raise HTTPException(status_code=400, detail=f"Bid must be at least Rs {min_required:.2f}/{auc['unit']}.")

        now_dt = datetime.now(timezone.utc)
        now = now_dt.isoformat()

        # Check highest existing proxy bid
        cursor.execute("""
            SELECT * FROM auction_bids
            WHERE auction_id = ? AND max_proxy_amount IS NOT NULL AND bidder_id != ?
            ORDER BY max_proxy_amount DESC LIMIT 1;
        """, (auc["id"], req.bidder_id))
        existing_proxy = cursor.fetchone()

        bid_id = f"bid_{uuid.uuid4().hex[:10]}"
        cursor.execute("""
            INSERT INTO auction_bids (id, auction_id, bidder_id, bidder_name, amount, max_proxy_amount, is_proxy, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?);
        """, (bid_id, auc["id"], req.bidder_id, bidder["name"], req.amount, req.max_proxy_amount, now))

        final_price = req.amount
        winner_id = req.bidder_id
        winner_name = bidder["name"]
        bid_inc = 1

        # Proxy bidding resolution
        if existing_proxy and float(existing_proxy["max_proxy_amount"]) >= req.amount + float(auc["price_step"]):
            auto_bid = min(
                float(existing_proxy["max_proxy_amount"]),
                req.amount + float(auc["price_step"])
            )
            if not req.max_proxy_amount or auto_bid > req.max_proxy_amount:
                proxy_bid_id = f"bid_{uuid.uuid4().hex[:10]}"
                cursor.execute("""
                    INSERT INTO auction_bids (id, auction_id, bidder_id, bidder_name, amount, max_proxy_amount, is_proxy, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?);
                """, (proxy_bid_id, auc["id"], existing_proxy["bidder_id"], existing_proxy["bidder_name"], auto_bid, existing_proxy["max_proxy_amount"], now))
                final_price = auto_bid
                winner_id = existing_proxy["bidder_id"]
                winner_name = existing_proxy["bidder_name"]
                bid_inc = 2

        # Anti-sniping extension
        new_ends_at = auc["ends_at"]
        snipe_extended = False
        try:
            ends_dt = datetime.fromisoformat(auc["ends_at"].replace("Z", "+00:00"))
            anti_sec = int(auc["anti_snipe_sec"] or 120)
            if (ends_dt - now_dt).total_seconds() <= anti_sec:
                ends_dt = now_dt + timedelta(seconds=anti_sec)
                new_ends_at = ends_dt.isoformat()
                snipe_extended = True
        except Exception:
            pass

        cursor.execute("""
            UPDATE auctions
            SET current_price = ?, highest_bidder_id = ?, highest_bidder_name = ?,
                bid_count = bid_count + ?, ends_at = ?
            WHERE id = ?;
        """, (final_price, winner_id, winner_name, bid_inc, new_ends_at, auc["id"]))

        record_audit_log(
            cursor, "AUCTION_BID_PLACED", req.bidder_id, bidder["role"], f"auctions/{auc['id']}",
            f"Bid Rs {req.amount} on {auc['auction_number']} (current leader: {winner_name} at Rs {final_price})"
        )
        record_notification(
            cursor, auc["farmer_id"], "farmer",
            f"New Bid on {auc['crop_name']}",
            f"{winner_name} bid Rs {final_price:.2f}/{auc['unit']} on auction {auc['auction_number']}.",
            "auction_bid"
        )

        return {
            "status": "success",
            "current_price": final_price,
            "highest_bidder_id": winner_id,
            "highest_bidder_name": winner_name,
            "anti_snipe_extended": snipe_extended,
            "ends_at": new_ends_at,
        }


class DutchAcceptRequest(BaseModel):
    buyer_id: str
    delivery_mode: str = "delivery_partner"
    destination_location_id: str = "loc_cbe_central"


@router.post("/auctions/{auction_id}/buy-now")
def accept_dutch_auction(auction_id: str, req: DutchAcceptRequest):
    import secrets
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM auctions WHERE id = ? OR auction_number = ?;", (auction_id, auction_id))
        auc = cursor.fetchone()
        if not auc:
            raise HTTPException(status_code=404, detail="Auction not found.")
        if auc["status"] != "LIVE":
            raise HTTPException(status_code=400, detail="Auction already closed.")

        live_price = _compute_dutch_price(dict(auc))
        cursor.execute("SELECT id, name, kyc_status, is_active FROM users WHERE id = ?;", (req.buyer_id,))
        buyer = cursor.fetchone()
        if not buyer:
            raise HTTPException(status_code=404, detail="Buyer not found.")
        if buyer["is_active"] == 0 or buyer["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if buyer["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified buyers can buy Dutch auctions.")

        now = datetime.now(timezone.utc).isoformat()
        oid = f"ORD-{uuid.uuid4().hex[:6].upper()}"
        produce_tot = round(float(auc["quantity_kg"]) * live_price, 2)
        deliv_fee = 450.0 if req.delivery_mode == "delivery_partner" else 0.0
        tot_amt = produce_tot + deliv_fee
        mode = "branch_b_partner" if deliv_fee > 0 else "branch_a_pickup"
        d_otp = f"{1000 + secrets.randbelow(9000)}" if DATA_MODE == "real" else "4821"
        p_otp = f"{1000 + secrets.randbelow(9000)}" if DATA_MODE == "real" else "1923"

        cursor.execute("""
            UPDATE auctions
            SET status = 'COMPLETED', current_price = ?, highest_bidder_id = ?, highest_bidder_name = ?, bid_count = bid_count + 1
            WHERE id = ?;
        """, (live_price, req.buyer_id, buyer["name"], auc["id"]))

        cursor.execute("""
            INSERT INTO orders (
                id, order_number, buyer_id, farmer_id, crop_id, agreed_price, quantity, unit,
                total_amount, produce_total, delivery_fee, fulfillment_mode, status, payment_status,
                pickup_location_id, drop_location_id, delivery_otp, pickup_otp, is_seed, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ACCEPTED', 'ESCROW_RESERVED', ?, ?, ?, ?, ?, ?, ?);
        """, (
            oid, oid, req.buyer_id, auc["farmer_id"], auc["crop_id"], live_price, auc["quantity_kg"], auc["unit"],
            tot_amt, produce_tot, deliv_fee, mode, auc["location_id"] or "loc_udumalpet",
            req.destination_location_id, d_otp, p_otp, 1 if DATA_MODE == "sample" else 0, now, now
        ))

        cursor.execute("""
            INSERT INTO order_events (id, order_id, previous_status, new_status, actor_id, actor_role, note, timestamp)
            VALUES (?, ?, NULL, 'ACCEPTED', ?, 'buyer', ?, ?);
        """, (f"evt_{oid}_01", oid, req.buyer_id, f"Won Dutch auction {auc['auction_number']} at Rs {live_price}/{auc['unit']}", now))

        record_audit_log(
            cursor, "AUCTION_WON", req.buyer_id, "buyer", f"auctions/{auc['id']}",
            f"Buyer {buyer['name']} closed auction {auc['auction_number']} -> Order {oid}"
        )
        record_notification(
            cursor, auc["farmer_id"], "farmer",
            "Auction Sold!",
            f"Your {auc['crop_name']} auction {auc['auction_number']} sold to {buyer['name']} at Rs {live_price}/{auc['unit']}.",
            "auction_won", oid
        )
        return {"status": "success", "order_id": oid, "final_price": live_price, "total_amount": tot_amt}


# ============================================================
# KISANPOOL SHARED LOGISTICS
# ============================================================

@router.get("/pools")
def list_kisan_pools():
    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM kisan_pools WHERE status = 'ACTIVE' ORDER BY created_at DESC;")
        pools = [dict(p) for p in cursor.fetchall()]
        for p in pools:
            cursor.execute("SELECT * FROM pool_bookings WHERE pool_id = ? ORDER BY created_at ASC;", (p["id"],))
            p["stops"] = [dict(s) for s in cursor.fetchall()]
            cap = float(p["max_capacity_kg"] or 1.0)
            p["utilization_percentage"] = round(min(100.0, (float(p["current_load_kg"]) / cap) * 100.0), 1)
        return pools


class PoolJoinRequest(BaseModel):
    farmer_id: str
    crop_name: str
    quantity_kg: float
    pickup_location: str


@router.post("/pools/{pool_id}/join")
def join_kisan_pool(pool_id: str, req: PoolJoinRequest):
    if req.quantity_kg <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be greater than zero.")

    with db_session() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM kisan_pools WHERE id = ?;", (pool_id,))
        pool = cursor.fetchone()
        if not pool:
            raise HTTPException(status_code=404, detail="Shared logistics corridor not found.")

        remaining = float(pool["max_capacity_kg"]) - float(pool["current_load_kg"])
        if req.quantity_kg > remaining:
            raise HTTPException(status_code=400, detail=f"Only {remaining:.0f} kg capacity remaining on this vehicle.")

        cursor.execute("SELECT id, name, kyc_status, is_active FROM users WHERE id = ?;", (req.farmer_id,))
        farmer = cursor.fetchone()
        if not farmer:
            raise HTTPException(status_code=404, detail="Farmer not found.")
        if farmer["is_active"] == 0 or farmer["kyc_status"] == "SUSPENDED":
            raise HTTPException(status_code=403, detail="ACCOUNT_SUSPENDED: Account is suspended.")
        if farmer["kyc_status"] != "APPROVED":
            raise HTTPException(status_code=403, detail="HTTP 403 VERIFICATION_REQUIRED: Only verified farmers can join KisanPool logistics.")

        now = datetime.now(timezone.utc).isoformat()
        bk_id = f"pbk_{uuid.uuid4().hex[:8]}"
        savings = round(req.quantity_kg * (float(pool["solo_cost_per_kg"]) - float(pool["pooled_cost_per_kg"])), 2)
        new_load = round(float(pool["current_load_kg"]) + req.quantity_kg, 2)

        cursor.execute("""
            INSERT INTO pool_bookings (id, pool_id, farmer_id, farmer_name, pickup_location, crop_name, quantity_kg, estimated_savings, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'BOOKED', ?);
        """, (bk_id, pool_id, req.farmer_id, farmer["name"], req.pickup_location, req.crop_name, req.quantity_kg, savings, now))

        cursor.execute("UPDATE kisan_pools SET current_load_kg = ? WHERE id = ?;", (new_load, pool_id))
        record_audit_log(cursor, "KISANPOOL_JOINED", req.farmer_id, "farmer", f"kisan_pools/{pool_id}", f"Booked {req.quantity_kg}kg for {req.crop_name}")
        return {
            "status": "success",
            "booking_id": bk_id,
            "estimated_savings": savings,
            "new_load_kg": new_load
        }
