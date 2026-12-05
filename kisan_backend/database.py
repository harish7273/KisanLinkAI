import os
import sqlite3
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager
from .config import DB_PATH
from .turso_db import TursoConnection


def is_turso_enabled() -> bool:
    if os.environ.get("KISANAI_DB_PATH"):
        return False
    return bool(
        (os.environ.get("TURSO_DATABASE_URL") or "").strip()
        and (os.environ.get("TURSO_AUTH_TOKEN") or "").strip()
    )


def _resolve_db_path():
    custom = os.environ.get("KISANAI_DB_PATH")
    if custom:
        return custom
    if os.environ.get("VERCEL"):
        mode = os.environ.get("DATA_MODE", "sample").lower()
        return str(Path("/tmp") / f"kisanai_{mode}.db")
    return DB_PATH


def get_connection():
    if is_turso_enabled():
        return TursoConnection(
            os.environ["TURSO_DATABASE_URL"],
            os.environ["TURSO_AUTH_TOKEN"],
        )
    conn = sqlite3.connect(_resolve_db_path(), timeout=20.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(force: bool = False):
    if not force and is_turso_enabled():
        with db_session() as chk_conn:
            r = chk_conn.cursor().execute(
                "SELECT count(*) AS cnt FROM sqlite_master WHERE type='table' AND name IN ('users','verification_reviews','orders','audit_logs');"
            ).fetchone()
            if r and r["cnt"] == 4:
                return
    with db_session() as conn:
        cursor = conn.cursor()
        
        # 1. Locations (Single source of geographic truth)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS locations (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            district TEXT NOT NULL,
            state TEXT NOT NULL DEFAULT 'Tamil Nadu',
            address TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

        # 2. Users & Staff Directory
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            phone TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            role TEXT NOT NULL, -- farmer | buyer | delivery_partner | staff
            kyc_status TEXT NOT NULL DEFAULT 'REGISTERED', -- REGISTERED | DOCS_SUBMITTED | UNDER_REVIEW | APPROVED | NEEDS_INFO | REJECTED | SUSPENDED
            is_verified INTEGER NOT NULL DEFAULT 0,
            password_hash TEXT,
            two_factor_secret TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """)

        # 3. Farmer Profiles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS farmer_profiles (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            farm_name TEXT,
            farm_size_acres REAL DEFAULT 2.5,
            district TEXT NOT NULL,
            village TEXT NOT NULL,
            location_id TEXT REFERENCES locations(id),
            gps_latitude REAL,
            gps_longitude REAL,
            bank_account TEXT,
            bank_ifsc TEXT,
            upi_id TEXT
        );
        """)

        # 4. Buyer Profiles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS buyer_profiles (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            business_name TEXT,
            gstin TEXT,
            delivery_location_id TEXT REFERENCES locations(id),
            address TEXT
        );
        """)

        # 5. Delivery Profiles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS delivery_profiles (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            vehicle_id TEXT,
            driving_licence TEXT,
            rc_number TEXT,
            insurance TEXT,
            is_online INTEGER NOT NULL DEFAULT 1,
            rating REAL NOT NULL DEFAULT 4.9,
            active_orders_count INTEGER NOT NULL DEFAULT 0
        );
        """)

        # 6. Staff Profiles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS staff_profiles (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            staff_role TEXT NOT NULL, -- founder | ops_manager | finance_officer | support_agent | quality_agronomist | field_verification_officer
            department TEXT NOT NULL,
            permissions TEXT NOT NULL -- JSON array
        );
        """)

        # 7. Vehicles
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id TEXT PRIMARY KEY,
            partner_id TEXT REFERENCES users(id) ON DELETE CASCADE,
            vehicle_type TEXT NOT NULL, -- bike | mini_truck | tata_ace | bolero | reefer
            plate_number TEXT NOT NULL UNIQUE,
            capacity_kg REAL NOT NULL,
            has_cold_chain INTEGER NOT NULL DEFAULT 0,
            is_active INTEGER NOT NULL DEFAULT 1
        );
        """)

        # 8. Crops Catalog (65 crops)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS crops (
            id TEXT PRIMARY KEY,
            canonical_code TEXT UNIQUE NOT NULL,
            name_en TEXT NOT NULL,
            name_ta TEXT NOT NULL,
            name_hi TEXT NOT NULL,
            category TEXT NOT NULL, -- Vegetables | Fruits | Grains | Plantation | Spices
            base_mandi_price REAL NOT NULL,
            direct_price REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            grade_rules_json TEXT NOT NULL
        );
        """)

        # 9. Listings (Farmer Supply)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS listings (
            id TEXT PRIMARY KEY,
            farmer_id TEXT NOT NULL REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            quantity REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            price REAL NOT NULL,
            quality_grade TEXT NOT NULL DEFAULT 'Grade A',
            location_id TEXT NOT NULL REFERENCES locations(id),
            is_available INTEGER NOT NULL DEFAULT 1,
            is_seed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)

        # 10. Demands (Buyer Requests)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS demands (
            id TEXT PRIMARY KEY,
            demand_number TEXT UNIQUE NOT NULL,
            buyer_id TEXT NOT NULL REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            quantity REAL NOT NULL,
            target_price REAL NOT NULL,
            destination_location_id TEXT NOT NULL REFERENCES locations(id),
            needed_by TEXT,
            delivery_mode TEXT NOT NULL DEFAULT 'delivery_partner', -- direct_pickup | delivery_partner
            cold_chain_required INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'DEMAND_POSTED',
            created_at TEXT NOT NULL
        );
        """)

        # 11. Orders (Authoritative Lifecycle)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            order_number TEXT UNIQUE NOT NULL,
            buyer_id TEXT NOT NULL REFERENCES users(id),
            farmer_id TEXT REFERENCES users(id),
            delivery_partner_id TEXT REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            agreed_price REAL NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            total_amount REAL NOT NULL,
            produce_total REAL NOT NULL,
            delivery_fee REAL NOT NULL DEFAULT 0.0,
            fulfillment_mode TEXT NOT NULL, -- branch_a_pickup | branch_b_partner
            status TEXT NOT NULL, -- DEMAND_POSTED | ACCEPTED | PARTNER_ASSIGNED | READY_FOR_PICKUP | IN_TRANSIT | DELIVERED | SETTLED | CANCELLED | DISPUTED
            payment_status TEXT NOT NULL DEFAULT 'ESCROW_RESERVED',
            pickup_location_id TEXT REFERENCES locations(id),
            drop_location_id TEXT NOT NULL REFERENCES locations(id),
            delivery_otp TEXT NOT NULL,
            pickup_otp TEXT NOT NULL,
            is_seed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """)

        # 12. Order Events (Audit history for every transition)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_events (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            previous_status TEXT,
            new_status TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            actor_role TEXT NOT NULL,
            note TEXT,
            timestamp TEXT NOT NULL
        );
        """)

        # 13. Deliveries & Telematics
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS deliveries (
            id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            partner_id TEXT NOT NULL REFERENCES users(id),
            vehicle_id TEXT REFERENCES vehicles(id),
            pickup_time TEXT,
            drop_time TEXT,
            distance_km REAL NOT NULL,
            eta_minutes INTEGER NOT NULL,
            route_geojson TEXT,
            status TEXT NOT NULL DEFAULT 'ASSIGNED'
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS tracking_points (
            id TEXT PRIMARY KEY,
            delivery_id TEXT NOT NULL REFERENCES deliveries(id) ON DELETE CASCADE,
            partner_id TEXT NOT NULL REFERENCES users(id),
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            speed_kmh REAL NOT NULL DEFAULT 35.0,
            heading REAL NOT NULL DEFAULT 0.0,
            temperature_celsius REAL,
            timestamp TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS delivery_alerts (
            id TEXT PRIMARY KEY,
            delivery_id TEXT NOT NULL REFERENCES deliveries(id) ON DELETE CASCADE,
            order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            alert_type TEXT NOT NULL, -- ROUTE_CORRIDOR_BREACH | REEFER_TEMPERATURE_EXCURSION | SOS
            severity TEXT NOT NULL DEFAULT 'HIGH', -- WARNING | HIGH | CRITICAL
            message TEXT NOT NULL,
            telematics_data TEXT,
            created_at TEXT NOT NULL
        );
        """)

        # 14. Quality Scans & Lots (Quality Passport & Traceability)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS quality_scans (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            grade TEXT NOT NULL, -- Grade A | Grade B | Grade C | Rejected
            rot_percentage REAL NOT NULL DEFAULT 0.0,
            defect_percentage REAL NOT NULL DEFAULT 1.5,
            uniformity_percentage REAL NOT NULL DEFAULT 92.0,
            ripeness_percentage REAL NOT NULL DEFAULT 88.0,
            ai_confidence REAL NOT NULL DEFAULT 0.94,
            image_url TEXT,
            photo_hash TEXT,
            flags TEXT,
            lot_id TEXT,
            status TEXT NOT NULL DEFAULT 'VERIFIED',
            created_at TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS lots (
            id TEXT PRIMARY KEY,
            lot_number TEXT UNIQUE NOT NULL,
            farmer_id TEXT NOT NULL REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            scan_id TEXT REFERENCES quality_scans(id),
            grade TEXT NOT NULL DEFAULT 'Grade A',
            quantity REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            harvest_date TEXT NOT NULL,
            photo_hash TEXT NOT NULL,
            qr_code_url TEXT NOT NULL,
            signature TEXT NOT NULL,
            is_verified INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        """)

        # 15. Wallets & Double-Entry Ledger Transactions
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS wallets (
            id TEXT PRIMARY KEY,
            user_id TEXT UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            balance REAL NOT NULL DEFAULT 0.0,
            pending_withdrawal REAL NOT NULL DEFAULT 0.0,
            updated_at TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS wallet_transactions (
            id TEXT PRIMARY KEY,
            wallet_id TEXT NOT NULL REFERENCES wallets(id) ON DELETE CASCADE,
            user_id TEXT NOT NULL REFERENCES users(id),
            order_id TEXT REFERENCES orders(id),
            transaction_type TEXT NOT NULL, -- CREDIT_SALE | CREDIT_DELIVERY | DEBIT_WITHDRAWAL | DEBIT_ESCROW | REFUND
            amount REAL NOT NULL,
            balance_after REAL NOT NULL,
            reference_note TEXT NOT NULL,
            timestamp TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS payout_requests (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id),
            amount REAL NOT NULL,
            payout_method TEXT NOT NULL, -- UPI | BANK
            upi_id TEXT,
            bank_account TEXT,
            bank_ifsc TEXT,
            status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING | APPROVED | REJECTED | PROCESSED
            requested_at TEXT NOT NULL,
            processed_at TEXT
        );
        """)

        # 16. Immutable SHA-256 Chained Audit Logs
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id TEXT PRIMARY KEY,
            action TEXT NOT NULL,
            actor_id TEXT NOT NULL,
            actor_role TEXT NOT NULL,
            target_entity TEXT NOT NULL,
            details TEXT NOT NULL,
            prev_hash TEXT NOT NULL,
            curr_hash TEXT NOT NULL,
            timestamp TEXT NOT NULL
        );
        """)

        # 17. Notifications
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id TEXT PRIMARY KEY,
            recipient_id TEXT NOT NULL,
            recipient_role TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            type TEXT NOT NULL,
            order_id TEXT,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)

        # 18. Support Tickets & Chat
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_tickets (
            id TEXT PRIMARY KEY,
            ticket_number TEXT UNIQUE NOT NULL,
            user_id TEXT NOT NULL REFERENCES users(id),
            user_role TEXT NOT NULL,
            category TEXT NOT NULL, -- VERIFICATION | PAYMENT | DELIVERY | QUALITY | APP_ISSUE | SOS
            priority TEXT NOT NULL DEFAULT 'MEDIUM', -- LOW | MEDIUM | HIGH | URGENT
            status TEXT NOT NULL DEFAULT 'OPEN', -- OPEN | IN_PROGRESS | RESOLVED | ESCALATED
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            assigned_agent_id TEXT REFERENCES users(id),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS support_messages (
            id TEXT PRIMARY KEY,
            ticket_id TEXT NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
            sender_id TEXT NOT NULL,
            sender_role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL
        );
        """)

        # 19. Disputes
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS disputes (
            id TEXT PRIMARY KEY,
            order_id TEXT UNIQUE NOT NULL REFERENCES orders(id),
            raised_by TEXT NOT NULL REFERENCES users(id),
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'OPEN', -- OPEN | INVESTIGATING | RESOLVED | REJECTED
            resolution_notes TEXT,
            resolution_amount REAL DEFAULT 0.0,
            resolved_by TEXT REFERENCES users(id),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """)

        # 20. Ratings & Feedback
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id TEXT PRIMARY KEY,
            order_id TEXT REFERENCES orders(id),
            reviewer_user_id TEXT NOT NULL REFERENCES users(id),
            target_user_id TEXT NOT NULL REFERENCES users(id),
            rating REAL NOT NULL DEFAULT 5.0,
            comment TEXT,
            created_at TEXT NOT NULL
        );
        """)

        # 21. Platform Settings
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS platform_settings (
            id TEXT PRIMARY KEY,
            setting_key TEXT UNIQUE NOT NULL,
            setting_value TEXT NOT NULL,
            description TEXT,
            updated_by TEXT,
            updated_at TEXT NOT NULL
        );
        """)

        # 22. Verification Documents (KYC, Business & Vehicle Documents)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS verification_documents (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            doc_type TEXT NOT NULL, -- ID_PROOF | LAND_PATTA | FARM_PHOTO | SELFIE | BUSINESS_LICENCE | SHOP_PHOTO | DRIVING_LICENCE | VEHICLE_RC | VEHICLE_INSURANCE | VEHICLE_PHOTO
            masked_number TEXT,
            file_ref TEXT NOT NULL,
            file_hash TEXT,
            mime_type TEXT NOT NULL DEFAULT 'image/jpeg',
            status TEXT NOT NULL DEFAULT 'SUBMITTED', -- SUBMITTED | APPROVED | REJECTED | NEEDS_INFO
            uploaded_at TEXT NOT NULL
        );
        """)

        # 23. Verification Reviews (Full Staff Review & Partner Call History)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS verification_reviews (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            user_role TEXT NOT NULL,
            action TEXT NOT NULL, -- APPROVE | REJECT | NEEDS_INFO | SUPPORT_CALL
            reviewer_id TEXT NOT NULL,
            reviewer_role TEXT NOT NULL,
            call_outcome TEXT, -- GOOD | NEEDS_FOLLOW_UP | NOT_SUITABLE
            rating INTEGER,
            reason_code TEXT,
            notes TEXT,
            created_at TEXT NOT NULL
        );
        """)

        # 24. Auctions (Ascending with anti-sniping & proxy bids + Dutch falling price)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS auctions (
            id TEXT PRIMARY KEY,
            auction_number TEXT UNIQUE NOT NULL,
            farmer_id TEXT NOT NULL REFERENCES users(id),
            crop_id TEXT NOT NULL REFERENCES crops(id),
            crop_name TEXT NOT NULL,
            variety TEXT DEFAULT 'Standard Grade',
            mode TEXT NOT NULL DEFAULT 'ASCENDING', -- ASCENDING | DUTCH
            quantity_kg REAL NOT NULL,
            unit TEXT NOT NULL DEFAULT 'kg',
            start_price REAL NOT NULL,
            current_price REAL NOT NULL,
            min_price REAL NOT NULL DEFAULT 0.0,
            price_step REAL NOT NULL DEFAULT 1.0,
            step_interval_sec INTEGER NOT NULL DEFAULT 300,
            anti_snipe_sec INTEGER NOT NULL DEFAULT 120,
            location_id TEXT REFERENCES locations(id),
            quality_grade TEXT NOT NULL DEFAULT 'Grade A',
            lot_id TEXT REFERENCES lots(id),
            highest_bidder_id TEXT REFERENCES users(id),
            highest_bidder_name TEXT,
            bid_count INTEGER NOT NULL DEFAULT 0,
            status TEXT NOT NULL DEFAULT 'LIVE', -- UPCOMING | LIVE | COMPLETED | CANCELLED
            is_seed INTEGER NOT NULL DEFAULT 0,
            starts_at TEXT NOT NULL,
            ends_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS auction_bids (
            id TEXT PRIMARY KEY,
            auction_id TEXT NOT NULL REFERENCES auctions(id) ON DELETE CASCADE,
            bidder_id TEXT NOT NULL REFERENCES users(id),
            bidder_name TEXT NOT NULL,
            amount REAL NOT NULL,
            max_proxy_amount REAL,
            is_proxy INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)

        # 25. KisanPool Shared Logistics Corridors & Bookings
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS kisan_pools (
            id TEXT PRIMARY KEY,
            corridor_name TEXT NOT NULL,
            highway TEXT NOT NULL,
            vehicle_type TEXT NOT NULL,
            vehicle_number TEXT NOT NULL,
            driver_id TEXT REFERENCES users(id),
            driver_name TEXT NOT NULL,
            max_capacity_kg REAL NOT NULL,
            current_load_kg REAL NOT NULL DEFAULT 0.0,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            departure_time TEXT NOT NULL,
            solo_cost_per_kg REAL NOT NULL DEFAULT 6.0,
            pooled_cost_per_kg REAL NOT NULL DEFAULT 1.8,
            status TEXT NOT NULL DEFAULT 'ACTIVE',
            is_seed INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS pool_bookings (
            id TEXT PRIMARY KEY,
            pool_id TEXT NOT NULL REFERENCES kisan_pools(id) ON DELETE CASCADE,
            farmer_id TEXT NOT NULL REFERENCES users(id),
            farmer_name TEXT NOT NULL,
            pickup_location TEXT NOT NULL,
            crop_name TEXT NOT NULL,
            quantity_kg REAL NOT NULL,
            estimated_savings REAL NOT NULL DEFAULT 0.0,
            status TEXT NOT NULL DEFAULT 'BOOKED',
            created_at TEXT NOT NULL
        );
        """)

        # 26. Quality Scanner Corrections (HITL Oversight Queue)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS quality_corrections (
            id TEXT PRIMARY KEY,
            scan_id TEXT,
            certificate_id TEXT,
            farmer_id TEXT REFERENCES users(id),
            crop_name TEXT NOT NULL,
            detected_crop TEXT NOT NULL,
            system_grade TEXT NOT NULL,
            system_defect_pct REAL NOT NULL DEFAULT 0.0,
            user_correction TEXT NOT NULL,
            reason TEXT NOT NULL,
            reviewer_id TEXT REFERENCES users(id),
            final_grade TEXT,
            status TEXT NOT NULL DEFAULT 'PENDING_REVIEW', -- PENDING_REVIEW | APPROVED | REJECTED
            created_at TEXT NOT NULL,
            reviewed_at TEXT
        );
        """)

        # 27. Demand Responses & Negotiations
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS demand_responses (
            id TEXT PRIMARY KEY,
            demand_id TEXT NOT NULL,
            order_id TEXT REFERENCES orders(id),
            farmer_id TEXT NOT NULL REFERENCES users(id),
            farmer_name TEXT NOT NULL,
            offered_price REAL NOT NULL,
            offered_qty REAL NOT NULL,
            note TEXT,
            status TEXT NOT NULL DEFAULT 'PENDING', -- PENDING | ACCEPTED | REJECTED | COUNTERED
            created_at TEXT NOT NULL
        );
        """)

        # 28. Server-Side OTP Records (Expiry, Attempt Cap, Provider Audit)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS otp_records (
            id TEXT PRIMARY KEY,
            phone TEXT NOT NULL,
            role TEXT NOT NULL,
            otp_hash TEXT NOT NULL,
            purpose TEXT NOT NULL DEFAULT 'LOGIN',
            attempts INTEGER NOT NULL DEFAULT 0,
            expires_at TEXT NOT NULL,
            consumed INTEGER NOT NULL DEFAULT 0,
            provider_status TEXT NOT NULL DEFAULT 'SAMPLE_MODE',
            created_at TEXT NOT NULL
        );
        """)

        # 29. Offline Sync Idempotency Receipts
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS offline_sync_receipts (
            client_mutation_id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            action_type TEXT NOT NULL,
            server_entity_id TEXT,
            synced_at TEXT NOT NULL
        );
        """)

        # Indices for high performance
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_buyer ON orders(buyer_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_farmer ON orders(farmer_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_orders_partner ON orders(delivery_partner_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_listings_crop ON listings(crop_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_recipient ON notifications(recipient_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_vdocs_user ON verification_documents(user_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_auctions_status ON auctions(status);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_otp_phone ON otp_records(phone);")

        # Safe migrations for columns (non-destructive)
        migrations = [
            "ALTER TABLE farmer_profiles ADD COLUMN bank_account TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN bank_ifsc TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN upi_id TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN irrigation_type TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN fpo_name TEXT;",
            "ALTER TABLE users ADD COLUMN preferred_language TEXT NOT NULL DEFAULT 'en';",
            "ALTER TABLE users ADD COLUMN selfie_ref TEXT;",
            "ALTER TABLE users ADD COLUMN emergency_contact TEXT;",
            "ALTER TABLE users ADD COLUMN is_sample INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE users ADD COLUMN rejection_reason TEXT;",
            "ALTER TABLE users ADD COLUMN phone_verified INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;",
            "ALTER TABLE users ADD COLUMN application_ref TEXT;",
            "ALTER TABLE users ADD COLUMN assigned_reviewer_id TEXT;",
            "ALTER TABLE users ADD COLUMN assigned_reviewer_role TEXT;",
            "ALTER TABLE users ADD COLUMN consent_given INTEGER NOT NULL DEFAULT 1;",
            "ALTER TABLE users ADD COLUMN correction_fields TEXT;",
            "ALTER TABLE users ADD COLUMN state TEXT DEFAULT 'Tamil Nadu';",
            "ALTER TABLE users ADD COLUMN block_taluk TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN state TEXT DEFAULT 'Tamil Nadu';",
            "ALTER TABLE farmer_profiles ADD COLUMN block_taluk TEXT;",
            "ALTER TABLE farmer_profiles ADD COLUMN land_unit TEXT DEFAULT 'acres';",
            "ALTER TABLE farmer_profiles ADD COLUMN crops_grown TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN buyer_type TEXT DEFAULT 'retailer';",
            "ALTER TABLE buyer_profiles ADD COLUMN state TEXT DEFAULT 'Tamil Nadu';",
            "ALTER TABLE buyer_profiles ADD COLUMN district TEXT DEFAULT 'Coimbatore';",
            "ALTER TABLE buyer_profiles ADD COLUMN buyer_type_other TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN business_reg_no TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN shop_photo_ref TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN fssai_number TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN usual_crops TEXT;",
            "ALTER TABLE buyer_profiles ADD COLUMN monthly_volume_kg REAL DEFAULT 500.0;",
            "ALTER TABLE buyer_profiles ADD COLUMN latitude REAL;",
            "ALTER TABLE buyer_profiles ADD COLUMN longitude REAL;",
            "ALTER TABLE delivery_profiles ADD COLUMN partner_type TEXT DEFAULT 'own_vehicle';",
            "ALTER TABLE delivery_profiles ADD COLUMN state TEXT DEFAULT 'Tamil Nadu';",
            "ALTER TABLE delivery_profiles ADD COLUMN district TEXT DEFAULT 'Coimbatore';",
            "ALTER TABLE delivery_profiles ADD COLUMN address TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN vehicle_category TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN vehicle_type_other TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN vehicle_specs TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN permit_number TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN availability_hours TEXT DEFAULT 'Flexible';",
            "ALTER TABLE delivery_profiles ADD COLUMN total_deliveries INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE delivery_profiles ADD COLUMN experience_years INTEGER DEFAULT 2;",
            "ALTER TABLE delivery_profiles ADD COLUMN districts_covered TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN languages_spoken TEXT DEFAULT 'Tamil, English';",
            "ALTER TABLE delivery_profiles ADD COLUMN support_call_status TEXT NOT NULL DEFAULT 'PENDING';",
            "ALTER TABLE delivery_profiles ADD COLUMN support_call_notes TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN support_agent_id TEXT;",
            "ALTER TABLE delivery_profiles ADD COLUMN support_call_rating INTEGER;",
            "ALTER TABLE delivery_profiles ADD COLUMN docs_verified_by TEXT;",
            "ALTER TABLE vehicles ADD COLUMN vehicle_category TEXT;",
            "ALTER TABLE vehicles ADD COLUMN vehicle_type_other TEXT;",
            "ALTER TABLE vehicles ADD COLUMN permit_number TEXT;",
            "ALTER TABLE vehicles ADD COLUMN insurance_number TEXT;",
            "ALTER TABLE vehicles ADD COLUMN specs TEXT;",
            "ALTER TABLE verification_reviews ADD COLUMN previous_status TEXT;",
            "ALTER TABLE verification_reviews ADD COLUMN new_status TEXT;",
            "ALTER TABLE verification_reviews ADD COLUMN is_internal_note INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE verification_reviews ADD COLUMN correction_fields TEXT;",
            "ALTER TABLE listings ADD COLUMN variety TEXT;",
            "ALTER TABLE listings ADD COLUMN title TEXT;",
            "ALTER TABLE listings ADD COLUMN description TEXT;",
            "ALTER TABLE listings ADD COLUMN harvest_date TEXT;",
            "ALTER TABLE listings ADD COLUMN image_url TEXT;",
            "ALTER TABLE listings ADD COLUMN lot_id TEXT;",
            "ALTER TABLE listings ADD COLUMN certificate_id TEXT;",
            "ALTER TABLE listings ADD COLUMN status TEXT NOT NULL DEFAULT 'AVAILABLE';",
            "ALTER TABLE listings ADD COLUMN updated_at TEXT;",
            "ALTER TABLE demands ADD COLUMN variety TEXT;",
            "ALTER TABLE demands ADD COLUMN buyer_name TEXT;",
            "ALTER TABLE demands ADD COLUMN buyer_type TEXT;",
            "ALTER TABLE demands ADD COLUMN notes TEXT;",
            "ALTER TABLE demands ADD COLUMN location_name TEXT;",
            "ALTER TABLE demands ADD COLUMN updated_at TEXT;",
            "ALTER TABLE quality_scans ADD COLUMN photo_hash TEXT;",
            "ALTER TABLE quality_scans ADD COLUMN flags TEXT;",
            "ALTER TABLE quality_scans ADD COLUMN lot_id TEXT;",
            "ALTER TABLE orders ADD COLUMN otp_attempts INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE orders ADD COLUMN otp_locked INTEGER NOT NULL DEFAULT 0;",
            "ALTER TABLE orders ADD COLUMN proof_photo_ref TEXT;",
            "ALTER TABLE orders ADD COLUMN handover_lat REAL;",
            "ALTER TABLE orders ADD COLUMN handover_lng REAL;",
            "ALTER TABLE orders ADD COLUMN cancel_reason TEXT;",
            "ALTER TABLE orders ADD COLUMN cancelled_by TEXT;",
            "ALTER TABLE tracking_points ADD COLUMN temperature_celsius REAL;",
        ]
        # Commit base tables/indices before running idempotent column/trigger DDL
        conn.commit()
        if hasattr(conn, "execute_ddl_ignore_errors"):
            conn.execute_ddl_ignore_errors(migrations)
        else:
            for sql in migrations:
                try:
                    cursor.execute(sql)
                except Exception:
                    pass

        trigger_ddls = [
            """
            CREATE TRIGGER IF NOT EXISTS trg_prevent_audit_update
            BEFORE UPDATE ON audit_logs
            BEGIN
                SELECT RAISE(ABORT, 'IMMUTABLE_LOG: Audit logs cannot be modified');
            END;
            """,
            """
            CREATE TRIGGER IF NOT EXISTS trg_prevent_audit_delete
            BEFORE DELETE ON audit_logs
            BEGIN
                SELECT RAISE(ABORT, 'IMMUTABLE_LOG: Audit logs cannot be deleted');
            END;
            """,
        ]
        if hasattr(conn, "execute_ddl_ignore_errors"):
            conn.execute_ddl_ignore_errors(trigger_ddls)
        else:
            for t_sql in trigger_ddls:
                try:
                    cursor.execute(t_sql)
                except Exception:
                    pass

    print("[Database] Schema initialized successfully.")
