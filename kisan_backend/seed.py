import json
import uuid
import random
import hashlib
from datetime import datetime, timezone, timedelta
from .database import db_session, init_db
from .config import BASE_DIR, FOUNDER_NAME, FOUNDER_PHONE, DATA_MODE
from .auth import hash_password

random.seed(42)

def seed_database(actor_id: str = "staff_founder", action_name: str = "SYSTEM_INIT"):
    if DATA_MODE != "sample":
        raise RuntimeError("SECURITY_BLOCK: seed_database() is strictly disabled when DATA_MODE != 'sample'.")
    init_db()
    with db_session() as conn:
        cursor = conn.cursor()

        # Critical safeguard: never wipe a database that holds real non-sample accounts outside sample DB
        cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE is_sample = 0 AND role != 'staff' AND id NOT LIKE 'frm_%' AND id NOT LIKE 'byr_%' AND id NOT LIKE 'del_%';")
        real_row = cursor.fetchone()
        if real_row and real_row["cnt"] > 0:
            raise RuntimeError("SECURITY_BLOCK: Real user accounts detected. Aborting demo reset to protect non-demo records.")

        # Clear existing sample records safely
        cursor.execute("SELECT count(*) as cnt FROM locations;")
        row = cursor.fetchone()
        if row and row["cnt"] > 0:
            print("[Seed] Existing records detected. Resetting seed data...")
            for tbl in [
                "offline_sync_receipts", "otp_records", "demand_responses", "quality_corrections",
                "pool_bookings", "kisan_pools", "auction_bids", "auctions",
                "verification_reviews", "verification_documents",
                "order_events", "tracking_points", "deliveries", "delivery_alerts",
                "wallet_transactions", "payout_requests", "wallets", "ratings", "disputes",
                "support_messages", "support_tickets", "notifications", "lots", "quality_scans",
                "orders", "demands", "listings", "vehicles",
                "staff_profiles", "delivery_profiles", "buyer_profiles", "farmer_profiles",
                "users", "crops", "locations", "platform_settings"
            ]:
                cursor.execute(f"DELETE FROM {tbl};")
            cursor.execute("DROP TRIGGER IF EXISTS trg_prevent_audit_update;")
            cursor.execute("DROP TRIGGER IF EXISTS trg_prevent_audit_delete;")
            cursor.execute("DELETE FROM audit_logs;")

        now = datetime.now(timezone.utc).isoformat()
        
        # 1. Shared Locations
        locations_data = [
            ("loc_udumalpet", "Udumalpet Central", "Tiruppur", "Tamil Nadu", "Agri Market Road, Udumalpet", 10.5844, 77.2476),
            ("loc_pollachi", "Pollachi Coconut Hub", "Coimbatore", "Tamil Nadu", "Coimbatore Main Road, Pollachi", 10.6609, 77.0048),
            ("loc_ukkadam", "Ukkadam Central Market", "Coimbatore", "Tamil Nadu", "Ukkadam Bus Stand Road, Coimbatore", 10.9930, 76.9600),
            ("loc_cbe_central", "Coimbatore Wholesale Mandi", "Coimbatore", "Tamil Nadu", "Mettupalayam Road, Coimbatore", 11.0168, 76.9558),
            ("loc_kinathukadavu", "Kinathukadavu Farm Depot", "Coimbatore", "Tamil Nadu", "NH 209, Kinathukadavu", 10.8173, 77.0197),
            ("loc_tiruppur", "Tiruppur Agri Logistics Hub", "Tiruppur", "Tamil Nadu", "Palladam Road, Tiruppur", 11.1085, 77.3411),
            ("loc_kangeyam", "Kangeyam Grain Center", "Tiruppur", "Tamil Nadu", "Erode Road, Kangeyam", 11.0047, 77.5617),
            ("loc_dharapuram", "Dharapuram Farmers Hub", "Tiruppur", "Tamil Nadu", "Oddanchatram Road, Dharapuram", 10.7289, 77.5255),
            ("loc_perundurai", "Perundurai Agro Park", "Erode", "Tamil Nadu", "SIPCOT Industrial Complex, Perundurai", 11.2774, 77.5852),
            ("loc_gobi", "Gobichettipalayam Terminal", "Erode", "Tamil Nadu", "Sathy Road, Gobichettipalayam", 11.4552, 77.4374),
            ("loc_salem", "Salem Mango & Agri Mandi", "Salem", "Tamil Nadu", "Attur By-Pass Road, Salem", 11.6643, 78.1460),
            ("loc_madurai", "Madurai Mattuthavani Market", "Madurai", "Tamil Nadu", "Mattuthavani Terminal, Madurai", 9.9252, 78.1198),
            ("loc_theni", "Theni Banana & Cardamom Hub", "Theni", "Tamil Nadu", "Chinnamanur Main Road, Theni", 10.0104, 77.4768),
            ("loc_oddanchatram", "Oddanchatram Vegetable Market", "Dindigul", "Tamil Nadu", "National Highway 83, Oddanchatram", 10.4855, 77.7472),
            ("loc_karur", "Karur Agri Hub", "Karur", "Tamil Nadu", "Aravakurichi Road, Karur", 10.9601, 78.0766),
        ]
        
        for loc_id, name, dist, st, addr, lat, lng in locations_data:
            cursor.execute("""
                INSERT INTO locations (id, name, district, state, address, latitude, longitude, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (loc_id, name, dist, st, addr, lat, lng, now))
            
        print(f"[Seed] Inserted {len(locations_data)} shared location records.")

        # 2. Crops (65 Crops)
        seed_json_path = BASE_DIR / "data" / "production_seed_data.json"
        with open(seed_json_path, "r", encoding="utf-8") as f:
            raw_seed = json.load(f)
            
        crops_list = raw_seed.get("crops", [])
        for idx, c in enumerate(crops_list):
            cid = f"crop_{idx+1:03d}"
            code = c["name"].lower().replace(" ", "_").replace("(", "").replace(")", "").replace("-", "_")
            grade_rules = json.dumps({
                "Grade A": {"maxRot": 0.0, "maxDefect": 2.0, "minUniformity": 90, "minRipeness": 85},
                "Grade B": {"maxRot": 0.0, "maxDefect": 6.0, "minUniformity": 75, "minRipeness": 70},
                "Grade C": {"maxRot": 0.0, "maxDefect": 12.0, "minUniformity": 60, "minRipeness": 60},
                "standard": "AGMARK-TN-SPEC-2026"
            })
            cursor.execute("""
                INSERT INTO crops (id, canonical_code, name_en, name_ta, name_hi, category, base_mandi_price, direct_price, unit, grade_rules_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (cid, code, c["name"], c["ta"], c["hi"], c["cat"], c["mandi"], c["direct"], c["unit"], grade_rules))
            
        print(f"[Seed] Inserted {len(crops_list)} crops into canonical catalog.")

        # 3. Staff Accounts (6 Enterprise Roles)
        staff_data = [
            ("staff_founder", FOUNDER_PHONE, FOUNDER_NAME, "founder@kisanai.com", "staff", "founder", "Executive Board", json.dumps(["ALL_ACCESS", "SUPER_ADMIN", "PLATFORM_CONTROLS"])),
            ("staff_ops", "+919443311001", "V. Raghavan", "raghavan.ops@kisanai.com", "staff", "ops_manager", "Logistics & Fleet", json.dumps(["DISPATCH_MANAGE", "FLEET_TRACK", "DISPUTE_INVESTIGATE"])),
            ("staff_finance", "+919443311002", "K. Meenakshi", "meenakshi.fin@kisanai.com", "staff", "finance_officer", "Treasury & Reconciliation", json.dumps(["PAYOUT_APPROVE", "LEDGER_AUDIT", "ESCROW_MANAGE"])),
            ("staff_support", "+919443311003", "S. Priya", "priya.sup@kisanai.com", "staff", "support_agent", "Customer Operations", json.dumps(["TICKET_RESOLVE", "CHAT_RESPOND", "SOS_MONITOR"])),
            ("staff_quality", "+919443311004", "Dr. A. Swaminathan", "swaminathan.agr@kisanai.com", "staff", "quality_agronomist", "Agronomy & Grading", json.dumps(["SCAN_VERIFY", "AGMARK_OVERRIDE", "FARM_AUDIT"])),
            ("staff_field", "+919443311005", "M. Senthil", "senthil.fvo@kisanai.com", "staff", "field_verification_officer", "Field Verification", json.dumps(["KYC_VERIFY", "GPS_AUDIT", "FARM_VISIT_SCHEDULE"])),
        ]
        
        # Secure salted PBKDF2 hash for sample staff accounts
        mock_staff_hash = hash_password("KisanAI@Office2026!", salt="kisanai_staff_2026")
        
        for uid, phone, name, email, role, s_role, dept, perms in staff_data:
            cursor.execute("""
                INSERT INTO users (id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active, password_hash, is_sample, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 'APPROVED', 1, 1, 1, ?, 1, ?, ?);
            """, (uid, phone, name, email, role, mock_staff_hash, now, now))
            
            cursor.execute("""
                INSERT INTO staff_profiles (user_id, staff_role, department, permissions)
                VALUES (?, ?, ?, ?);
            """, (uid, s_role, dept, perms))
            
        print("[Seed] Inserted 6 Staff accounts.")

        # 4. Farmers (85 producers: sample coverage across all workflow states)
        raw_farmers = raw_seed.get("farmers", [])
        loc_keys = [l[0] for l in locations_data]
        
        for idx, f in enumerate(raw_farmers):
            f_uid = f["uid"]
            loc_id = loc_keys[idx % len(loc_keys)]
            is_ver = 1 if idx >= 6 else 0
            if idx < 2:
                kyc_st = "PENDING_VERIFICATION"
            elif idx < 4:
                kyc_st = "UNDER_REVIEW"
            elif idx == 4:
                kyc_st = "CORRECTION_REQUIRED"
            elif idx == 5:
                kyc_st = "REJECTED"
            else:
                kyc_st = "APPROVED"
            app_ref = f"APP-FRM-2026-{1001 + idx}"
            rej_reason = (
                "Survey number mismatch on Land Patta copy. Please upload clearer Patta extract."
                if idx == 4 else ("Submitted ID document could not be validated." if idx == 5 else None)
            )
            corr_fields = json.dumps(["land_patta", "farm_name"]) if idx == 4 else None
            
            cursor.execute("""
                INSERT INTO users (
                    id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active,
                    application_ref, assigned_reviewer_id, assigned_reviewer_role, rejection_reason, correction_fields,
                    is_sample, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'farmer', ?, ?, 1, 1, ?, 'staff_field', 'field_verification_officer', ?, ?, 1, ?, ?);
            """, (f_uid, f["phone"], f["name"], f"{f_uid}@kisanai.app", kyc_st, is_ver, app_ref, rej_reason, corr_fields, f["createdAt"], now))
            
            cursor.execute("""
                INSERT INTO farmer_profiles (user_id, farm_name, farm_size_acres, district, village, location_id, gps_latitude, gps_longitude, state, block_taluk, crops_grown)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Tamil Nadu', ?, 'Tomato, Onion');
            """, (f_uid, f"{f['name']}'s Farm", f["farmSizeAcres"], f["district"], f["location"].split(",")[0], loc_id, f["lat"], f["lng"], f["district"]))

            for dt, mn in [("ID_PROOF", f"Aadhaar ****{1000+idx}"), ("LAND_PATTA", f"Patta #TN-{7400+idx}")]:
                doc_id = f"doc_{f_uid}_{dt.lower()}"
                cursor.execute("""
                    INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (doc_id, f_uid, dt, mn, f"/api/v1/kyc/documents/{doc_id}", kyc_st, now))

            if idx in (4, 5):
                cursor.execute("""
                    INSERT INTO verification_reviews (id, user_id, user_role, action, reviewer_id, reviewer_role, previous_status, new_status, notes, correction_fields, created_at)
                    VALUES (?, ?, 'farmer', ?, 'staff_field', 'field_verification_officer', 'UNDER_REVIEW', ?, ?, ?, ?);
                """, (f"rev_seed_f_{idx}", f_uid, "CORRECTION_REQUIRED" if idx == 4 else "REJECT", kyc_st, rej_reason, corr_fields, now))
            
            # Initialize wallet
            w_id = f"wal_{f_uid}"
            cursor.execute("""
                INSERT INTO wallets (id, user_id, balance, pending_withdrawal, updated_at)
                VALUES (?, ?, 0.0, 0.0, ?);
            """, (w_id, f_uid, now))
            
        print(f"[Seed] Inserted {len(raw_farmers)} Farmers.")

        # 5. Buyers (85 buyers: first 2 PENDING_VERIFICATION/UNDER_REVIEW for Ops Manager review)
        raw_buyers = raw_seed.get("buyers", [])
        for idx, b in enumerate(raw_buyers):
            b_uid = b["uid"]
            loc_id = loc_keys[(idx + 2) % len(loc_keys)]
            b_ver = 1 if idx >= 2 else 0
            b_kyc = "APPROVED" if b_ver else ("PENDING_VERIFICATION" if idx == 0 else "UNDER_REVIEW")
            
            cursor.execute("""
                INSERT INTO users (
                    id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active,
                    application_ref, assigned_reviewer_id, assigned_reviewer_role, is_sample, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'buyer', ?, ?, 1, 1, ?, 'staff_ops', 'ops_manager', 1, ?, ?);
            """, (b_uid, b["phone"], b["name"], f"{b_uid}@kisanai.app", b_kyc, b_ver, f"APP-BUY-2026-{2001+idx}", b["createdAt"], now))
            
            cursor.execute("""
                INSERT INTO buyer_profiles (user_id, business_name, gstin, delivery_location_id, address, buyer_type, district, usual_crops)
                VALUES (?, ?, ?, ?, ?, 'wholesaler', ?, 'Tomato, Onion, Banana');
            """, (b_uid, b["name"], f"33AAACL{random.randint(1000,9999)}A1Z{random.randint(1,9)}", loc_id, b["location"], b.get("district", "Coimbatore")))

            doc_id = f"doc_{b_uid}_biz"
            cursor.execute("""
                INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                VALUES (?, ?, 'BUSINESS_LICENCE', ?, ?, ?, ?);
            """, (doc_id, b_uid, f"GSTIN-TN-{2000+idx}", f"/api/v1/kyc/documents/{doc_id}", b_kyc, now))
            
            w_id = f"wal_{b_uid}"
            cursor.execute("""
                INSERT INTO wallets (id, user_id, balance, pending_withdrawal, updated_at)
                VALUES (?, ?, 500000.0, 0.0, ?);
            """, (w_id, b_uid, now))
            
        print(f"[Seed] Inserted {len(raw_buyers)} Buyers.")

        # 6. Delivery Partners (45 partners: first 2 PENDING_VERIFICATION/UNDER_REVIEW with pending Support Call)
        raw_partners = raw_seed.get("delivery_partners", [])
        for idx, d in enumerate(raw_partners):
            d_uid = d["uid"]
            veh_id = f"veh_{d_uid}"
            has_cold = 1 if "reefer" in d["vehicleCategory"].lower() or "cold" in d["vehicleType"].lower() else 0
            d_ver = 1 if idx >= 2 else 0
            d_kyc = "APPROVED" if d_ver else ("PENDING_VERIFICATION" if idx == 0 else "UNDER_REVIEW")
            call_st = "COMPLETED" if d_ver else "PENDING"
            
            cursor.execute("""
                INSERT INTO users (
                    id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active,
                    application_ref, assigned_reviewer_id, assigned_reviewer_role, is_sample, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'delivery_partner', ?, ?, 1, 1, ?, 'staff_ops', 'ops_manager', 1, ?, ?);
            """, (d_uid, d["phone"], d["name"], f"{d_uid}@kisanai.app", d_kyc, d_ver, f"APP-DLV-2026-{3001+idx}", d["createdAt"], now))
            
            cursor.execute("""
                INSERT INTO vehicles (id, partner_id, vehicle_type, vehicle_category, plate_number, capacity_kg, has_cold_chain, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1);
            """, (veh_id, d_uid, d["vehicleType"], d.get("vehicleCategory", "Mini Goods Carrier"), d["vehiclePlate"], d["capacityKg"], has_cold))
            
            cursor.execute("""
                INSERT INTO delivery_profiles (user_id, vehicle_id, vehicle_category, driving_licence, rc_number, insurance, is_online, rating, active_orders_count, total_deliveries, support_call_status, district)
                VALUES (?, ?, ?, ?, ?, 'INS-TN-2026-VAL', ?, ?, 0, ?, ?, ?);
            """, (d_uid, veh_id, d.get("vehicleCategory", "Mini Goods Carrier"), f"DL-TN-{random.randint(10000000, 99999999)}", f"RC-{d['vehiclePlate']}", 1 if d["isOnline"] else 0, d["rating"], 12 + (idx % 35), call_st, d.get("district", "Coimbatore")))

            for dt, mn in [("DRIVING_LICENCE", f"DL-TN-****{1000+idx}"), ("VEHICLE_RC", d["vehiclePlate"])]:
                doc_id = f"doc_{d_uid}_{dt.lower()}"
                cursor.execute("""
                    INSERT INTO verification_documents (id, user_id, doc_type, masked_number, file_ref, status, uploaded_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (doc_id, d_uid, dt, mn, f"/api/v1/kyc/documents/{doc_id}", d_kyc, now))
            
            w_id = f"wal_{d_uid}"
            cursor.execute("""
                INSERT INTO wallets (id, user_id, balance, pending_withdrawal, updated_at)
                VALUES (?, ?, 0.0, 0.0, ?);
            """, (w_id, d_uid, now))
            
        print(f"[Seed] Inserted {len(raw_partners)} Delivery Partners with Vehicles.")

        # 7. Listings
        raw_listings = raw_seed.get("listings", [])
        for l in raw_listings:
            lid = l["listingId"]
            cursor.execute("SELECT id FROM crops WHERE name_en = ?;", (l["cropName"],))
            c_row = cursor.fetchone()
            crop_id = c_row["id"] if c_row else "crop_001"
            loc_id = loc_keys[random.randint(0, len(loc_keys)-1)]
            
            cursor.execute("""
                INSERT INTO listings (id, farmer_id, crop_id, quantity, unit, price, quality_grade, location_id, is_available, is_seed, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?);
            """, (lid, l["farmerId"], crop_id, l["quantity"], l["unit"], l["pricePerUnit"], l["qualityGrade"], loc_id, 1 if l["status"] == "active" else 0, l["createdAt"]))

        print(f"[Seed] Inserted {len(raw_listings)} Farmer Listings.")

        # 8. Orders & Authoritative Ledger Transactions
        raw_orders = raw_seed.get("orders", [])
        
        status_map = {
            "posted": "DEMAND_POSTED",
            "accepted": "ACCEPTED",
            "assigned": "PARTNER_ASSIGNED",
            "in_transit": "IN_TRANSIT",
            "delivered": "DELIVERED",
            "cancelled": "CANCELLED",
            "disputed": "DISPUTED"
        }
        
        for idx, o in enumerate(raw_orders):
            oid = o["orderId"]
            mapped_status = status_map.get(o["orderStatus"], "DELIVERED")
            
            crop_name = o["items"][0]["cropName"] if o.get("items") else "Tomato"
            cursor.execute("SELECT id FROM crops WHERE name_en = ?;", (crop_name,))
            c_row = cursor.fetchone()
            crop_id = c_row["id"] if c_row else "crop_001"
            
            item = o["items"][0] if o.get("items") else {"quantity": 100, "pricePerUnit": 30, "unit": "kg"}
            qty = float(item.get("quantity", 100))
            agreed_price = float(item.get("pricePerUnit", 30))
            produce_tot = float(o.get("subtotal", qty * agreed_price))
            deliv_fee = float(o.get("deliveryFee", 450.0))
            tot_amt = produce_tot + deliv_fee
            
            pickup_loc = loc_keys[idx % len(loc_keys)]
            drop_loc = loc_keys[(idx + 3) % len(loc_keys)]
            
            partner_id = o.get("deliveryPartnerId")
            mode = "branch_a_pickup" if deliv_fee == 0 else "branch_b_partner"
            
            cursor.execute("""
                INSERT INTO orders (
                    id, order_number, buyer_id, farmer_id, delivery_partner_id, crop_id, agreed_price, quantity, unit,
                    total_amount, produce_total, delivery_fee, fulfillment_mode, status, payment_status,
                    pickup_location_id, drop_location_id, delivery_otp, pickup_otp, is_seed, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
            """, (
                oid, oid, o["buyerId"], o["farmerId"], partner_id, crop_id, agreed_price, qty, item.get("unit", "kg"),
                tot_amt, produce_tot, deliv_fee, mode, mapped_status,
                "SETTLED" if mapped_status == "DELIVERED" else "ESCROW_RESERVED",
                pickup_loc, drop_loc, o.get("deliveryOtp", "4821"), o.get("pickupOtp", "1923"),
                o["createdAt"], o["updatedAt"]
            ))
            
            # Insert Order Event
            cursor.execute("""
                INSERT INTO order_events (id, order_id, previous_status, new_status, actor_id, actor_role, note, timestamp)
                VALUES (?, ?, NULL, ?, ?, 'system', 'Seeded lifecycle state', ?);
            """, (f"evt_{oid}_01", oid, mapped_status, o["farmerId"], o["createdAt"]))
            
            # If partner assigned, insert delivery record
            if partner_id:
                dist_km = float(o.get("distanceKm", 45.0))
                eta_mins = int(o.get("etaMinutes", 65))
                cursor.execute("""
                    INSERT INTO deliveries (id, order_id, partner_id, vehicle_id, distance_km, eta_minutes, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                """, (f"del_{oid}", oid, partner_id, f"veh_{partner_id}", dist_km, eta_mins, mapped_status))
                
            # If DELIVERED -> Record ledger transactions and update wallet balances
            if mapped_status == "DELIVERED":
                # Farmer Ledger Credit
                cursor.execute("SELECT id, balance FROM wallets WHERE user_id = ?;", (o["farmerId"],))
                f_wal = cursor.fetchone()
                if f_wal:
                    new_f_bal = round(f_wal["balance"] + produce_tot, 2)
                    cursor.execute("UPDATE wallets SET balance = ?, updated_at = ? WHERE id = ?;", (new_f_bal, o["updatedAt"], f_wal["id"]))
                    cursor.execute("""
                        INSERT INTO wallet_transactions (id, wallet_id, user_id, order_id, transaction_type, amount, balance_after, reference_note, timestamp)
                        VALUES (?, ?, ?, ?, 'CREDIT_SALE', ?, ?, ?, ?);
                    """, (f"tx_{oid}_farm", f_wal["id"], o["farmerId"], oid, produce_tot, new_f_bal, f"Sale payment for {oid}", o["updatedAt"]))
                    
                # Delivery Partner Ledger Credit
                if partner_id and deliv_fee > 0:
                    cursor.execute("SELECT id, balance FROM wallets WHERE user_id = ?;", (partner_id,))
                    d_wal = cursor.fetchone()
                    if d_wal:
                        new_d_bal = round(d_wal["balance"] + deliv_fee, 2)
                        cursor.execute("UPDATE wallets SET balance = ?, updated_at = ? WHERE id = ?;", (new_d_bal, o["updatedAt"], d_wal["id"]))
                        cursor.execute("""
                            INSERT INTO wallet_transactions (id, wallet_id, user_id, order_id, transaction_type, amount, balance_after, reference_note, timestamp)
                            VALUES (?, ?, ?, ?, 'CREDIT_DELIVERY', ?, ?, ?, ?);
                        """, (f"tx_{oid}_drv", d_wal["id"], partner_id, oid, deliv_fee, new_d_bal, f"Delivery fee for {oid}", o["updatedAt"]))

        print(f"[Seed] Inserted {len(raw_orders)} Orders and reconciled ledger balances.")

        # 8B. Support Tickets, Disputes, Payouts, Auctions, KisanPools & Quality Corrections (Unified Sample World)
        first_farmer_id = raw_farmers[6]["uid"] if len(raw_farmers) > 6 else raw_farmers[0]["uid"]
        first_buyer_id = raw_buyers[2]["uid"] if len(raw_buyers) > 2 else raw_buyers[0]["uid"]
        first_partner_id = raw_partners[2]["uid"] if len(raw_partners) > 2 else raw_partners[0]["uid"]
        disputed_order = next((o for o in raw_orders if o["orderStatus"] == "disputed"), raw_orders[0])
        sample_order = raw_orders[0]

        cursor.execute("""
            INSERT INTO support_tickets (id, ticket_number, user_id, user_role, category, priority, status, subject, description, created_at, updated_at)
            VALUES ('tkt_seed_501', 'TCK-2026-501', ?, 'farmer', 'QUALITY', 'URGENT', 'OPEN',
                    'Early Blight spray advisory required before monsoon shower',
                    'Need verified agronomy advice on Mancozeb application window for 4.5 acre tomato harvest.', ?, ?);
        """, (first_farmer_id, now, now))
        cursor.execute("""
            INSERT INTO support_messages (id, ticket_id, sender_id, sender_role, message, timestamp)
            VALUES ('msg_seed_01', 'tkt_seed_501', ?, 'farmer', 'Weather alert shows rain in 48 hours. When should I spray?', ?);
        """, (first_farmer_id, now))
        cursor.execute("""
            INSERT INTO support_tickets (id, ticket_number, user_id, user_role, category, priority, status, subject, description, created_at, updated_at)
            VALUES ('tkt_seed_502', 'TCK-2026-502', ?, 'delivery_partner', 'DELIVERY', 'HIGH', 'OPEN',
                    'Delivery OTP confirmation timeout at buyer basement dock',
                    'Poor cellular signal at unloading bay; need verification assistance.', ?, ?);
        """, (first_partner_id, now, now))

        cursor.execute("""
            INSERT INTO disputes (id, order_id, raised_by, reason, status, resolution_amount, created_at, updated_at)
            VALUES ('DSP-2026-104', ?, ?, 'Reefer temperature spiked to 7.8C for 20 minutes near Pollachi bypass.', 'OPEN', 1200.0, ?, ?);
        """, (disputed_order["orderId"], disputed_order["buyerId"], now, now))

        # Balanced payout request linked to existing credited farmer wallet
        cursor.execute("SELECT w.id, w.user_id, w.balance FROM wallets w JOIN users u ON w.user_id = u.id WHERE u.role = 'farmer' AND w.balance >= 2000 LIMIT 1;")
        fw_row = cursor.fetchone()
        if fw_row:
            new_bal = round(fw_row["balance"] - 1500.0, 2)
            cursor.execute("UPDATE wallets SET balance = ?, pending_withdrawal = 1500.0, updated_at = ? WHERE id = ?;", (new_bal, now, fw_row["id"]))
            cursor.execute("""
                INSERT INTO payout_requests (id, user_id, amount, payout_method, upi_id, status, requested_at)
                VALUES ('PO-8901', ?, 1500.0, 'UPI', 'farmer@oksbi', 'PENDING', ?);
            """, (fw_row["user_id"], now))
            cursor.execute("""
                INSERT INTO wallet_transactions (id, wallet_id, user_id, transaction_type, amount, balance_after, reference_note, timestamp)
                VALUES ('tx_seed_po8901', ?, ?, 'DEBIT_WITHDRAWAL', 1500.0, ?, 'Pending payout request PO-8901', ?);
            """, (fw_row["id"], fw_row["user_id"], new_bal, now))

        # Auctions (1 Ascending + 1 Dutch)
        ends_future = (datetime.now(timezone.utc) + timedelta(hours=4)).isoformat()
        cursor.execute("""
            INSERT INTO auctions (
                id, auction_number, farmer_id, crop_id, crop_name, variety, mode, quantity_kg, unit,
                start_price, current_price, min_price, price_step, step_interval_sec, anti_snipe_sec,
                location_id, quality_grade, bid_count, status, is_seed, starts_at, ends_at, created_at
            ) VALUES (
                'auc_seed_01', 'AUC-2026-101', ?, 'crop_001', 'Tomato', 'Bangalore Hybrid', 'ASCENDING', 600.0, 'kg',
                28.0, 31.0, 26.0, 1.0, 300, 120, 'loc_udumalpet', 'Grade A', 2, 'LIVE', 1, ?, ?, ?
            );
        """, (first_farmer_id, now, ends_future, now))
        cursor.execute("""
            INSERT INTO auctions (
                id, auction_number, farmer_id, crop_id, crop_name, variety, mode, quantity_kg, unit,
                start_price, current_price, min_price, price_step, step_interval_sec, anti_snipe_sec,
                location_id, quality_grade, bid_count, status, is_seed, starts_at, ends_at, created_at
            ) VALUES (
                'auc_seed_02', 'AUC-2026-102', ?, 'crop_002', 'Onion', 'Bellary Big', 'DUTCH', 900.0, 'kg',
                42.0, 42.0, 28.0, 2.0, 300, 120, 'loc_pollachi', 'Grade A', 0, 'LIVE', 1, ?, ?, ?
            );
        """, (first_farmer_id, now, ends_future, now))

        # KisanPool Shared Logistics Corridors
        cursor.execute("""
            INSERT INTO kisan_pools (
                id, corridor_name, highway, vehicle_type, vehicle_number, driver_id, driver_name,
                max_capacity_kg, current_load_kg, origin, destination, departure_time,
                solo_cost_per_kg, pooled_cost_per_kg, status, is_seed, created_at
            ) VALUES (
                'POOL-NH83-01', 'Pollachi - Coimbatore Central Hub', 'NH-83 Corridor',
                'Tata Ace Reefer (2.2T)', 'TN-38-BZ-4412', ?, 'Manikandan S.',
                2200.0, 950.0, 'Pollachi Market', 'Coimbatore Wholesale Terminal', 'Today 04:30 PM',
                6.0, 1.8, 'ACTIVE', 1, ?
            );
        """, (first_partner_id, now))
        cursor.execute("""
            INSERT INTO kisan_pools (
                id, corridor_name, highway, vehicle_type, vehicle_number, driver_id, driver_name,
                max_capacity_kg, current_load_kg, origin, destination, departure_time,
                solo_cost_per_kg, pooled_cost_per_kg, status, is_seed, created_at
            ) VALUES (
                'POOL-NH544-02', 'Udumalpet - Tiruppur Agri Corridor', 'NH-544 Express',
                'Mahindra Bolero Maxi Truck', 'TN-39-AP-8812', ?, 'Karthik R.',
                1800.0, 600.0, 'Udumalpet Central', 'Tiruppur Logistics Hub', 'Today 06:00 PM',
                5.5, 1.6, 'ACTIVE', 1, ?
            );
        """, (first_partner_id, now))

        # Quality Scans, Verified Lot & HITL Correction
        cursor.execute("""
            INSERT INTO quality_scans (
                id, user_id, crop_id, grade, rot_percentage, defect_percentage, uniformity_percentage,
                ripeness_percentage, ai_confidence, photo_hash, lot_id, status, created_at
            ) VALUES (
                'scn_seed_01', ?, 'crop_001', 'Grade A', 0.0, 1.4, 94.5, 91.0, 0.96,
                'a1b2c3d4e5f60001', 'lot_seed_01', 'VERIFIED', ?
            );
        """, (first_farmer_id, now))
        cursor.execute("""
            INSERT INTO quality_corrections (
                id, scan_id, certificate_id, farmer_id, crop_name, detected_crop,
                system_grade, system_defect_pct, user_correction, reason, status, created_at
            ) VALUES (
                'QCR-9402', 'scn_seed_01', 'CERT-9402', ?, 'Tomato', 'Tomato',
                'Grade C', 11.4, 'Grade B', 'Farmer requested agronomist second-look on superficial skin marks', 'PENDING_REVIEW', ?
            );
        """, (first_farmer_id, now))

        # 9. Platform Controls / Settings
        settings = [
            ("SUPPORT_PHONE_NUMBER", "+91 94433 00000", "Central KisanAI Customer Support Helpline"),
            ("SUPPORT_WHATSAPP_NUMBER", "+91 94433 00001", "WhatsApp Farmer & Buyer Assistant Desk"),
            ("OPERATING_HOURS", "06:00 AM - 09:00 PM IST", "Live support desk operating window"),
            ("PLATFORM_COMMISSION_PERCENT", "0.0", "Zero commission direct farmer-to-buyer guarantee"),
            ("KYC_REVIEW_SLA_HOURS", "4", "Standard SLA target for verification reviews"),
            ("MAX_UNVERIFIED_LISTING_KG", "0", "Strict 0 kg listing limit for unverified farmers"),
            ("EMERGENCY_SOS_NUMBER", "112", "National Emergency SOS Dispatch link"),
        ]
        for skey, sval, sdesc in settings:
            cursor.execute("""
                INSERT INTO platform_settings (id, setting_key, setting_value, description, updated_by, updated_at)
                VALUES (?, ?, ?, ?, 'staff_founder', ?);
            """, (f"set_{skey.lower()}", skey, sval, sdesc, now))
            
        print("[Seed] Inserted Platform Settings.")

        # 10. Chained Audit Log Genesis Block
        prev_h = "00000000000000000000000000000000"
        action = action_name or "SYSTEM_INIT"
        actor = actor_id or "staff_founder"
        target = "system"
        det = "Demo dataset reset to clean seed state" if action == "DEMO_DATA_RESET" else "KisanAI Master Dataset Initialized"
        gen_raw = f"{prev_h}|{action}|{actor}|{target}|{now}|{det}"
        gen_hash = hashlib.sha256(gen_raw.encode("utf-8")).hexdigest()
        cursor.execute("""
            INSERT INTO audit_logs (id, action, actor_id, actor_role, target_entity, details, prev_hash, curr_hash, timestamp)
            VALUES (?, ?, ?, 'founder', ?, ?, ?, ?, ?);
        """, (f"aud_{uuid.uuid4().hex[:12]}", action, actor, target, det, prev_h, gen_hash, now))

        # Re-enable tamper prevention triggers
        cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_prevent_audit_update
        BEFORE UPDATE ON audit_logs
        BEGIN
            SELECT RAISE(ABORT, 'IMMUTABLE_LOG: Audit logs cannot be modified');
        END;
        """)
        cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS trg_prevent_audit_delete
        BEFORE DELETE ON audit_logs
        BEGIN
            SELECT RAISE(ABORT, 'IMMUTABLE_LOG: Audit logs cannot be deleted');
        END;
        """)

    print("[Seed] Database seeding completed successfully.")
    return {
        "farmers": len(raw_farmers),
        "buyers": len(raw_buyers),
        "partners": len(raw_partners),
        "listings": len(raw_listings),
        "orders": len(raw_orders),
        "crops": len(crops_list),
    }

if __name__ == "__main__":
    seed_database()
