import os
import json
import tempfile
import unittest
import uuid

from fastapi.testclient import TestClient

from kisan_backend import config as cfg_mod
from kisan_backend import database as db_mod
from kisan_backend import main as main_mod
from kisan_backend import auth as auth_mod
from kisan_backend.database import init_db, db_session
from kisan_backend.seed import seed_database
from kisan_backend.events import event_subscribers
import asyncio


def _unique_phone(prefix: str = "97") -> str:
    return f"+91{prefix}{str(uuid.uuid4().int % 100000000).zfill(8)}"


class TestAppAdminSynchronization(unittest.TestCase):
    def setUp(self):
        self._prev_env_db = os.environ.get("KISANAI_DB_PATH")
        self._prev_cfg_db = cfg_mod.DB_PATH
        self._prev_db_mod_db = db_mod.DB_PATH
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.test_db = os.path.join(self.tmp_dir.name, "test_sync.db")
        os.environ["KISANAI_DB_PATH"] = self.test_db
        cfg_mod.DB_PATH = self.test_db
        db_mod.DB_PATH = self.test_db
        init_db()
        seed_database()
        self.client = TestClient(main_mod.app)

    def tearDown(self):
        if self._prev_env_db is None:
            os.environ.pop("KISANAI_DB_PATH", None)
        else:
            os.environ["KISANAI_DB_PATH"] = self._prev_env_db
        cfg_mod.DB_PATH = self._prev_cfg_db
        db_mod.DB_PATH = self._prev_db_mod_db
        self.tmp_dir.cleanup()

    def _staff_headers(self, role: str = "super_admin"):
        r = self.client.get(f"/api/v1/auth/demo-session?role={role}")
        self.assertEqual(r.status_code, 200, r.text)
        return {"Authorization": f"Bearer {r.json()['token']}"}

    def test_01_three_role_registrations_appear_in_queue_users_and_emit_sse(self):
        q = asyncio.Queue()
        event_subscribers.append(q)
        try:
            # Farmer registration (matches Android FarmerRegisterScreen payload)
            f_res = self.client.post("/api/v1/auth/register", json={
                "name": "Sync Farmer Murugan",
                "phone": _unique_phone("96"),
                "password": "Password123",
                "role": "farmer",
                "district": "Coimbatore",
                "village": "Pollachi",
                "farm_name": "Pollachi Coconut & Vegetable Farm",
                "farm_size_acres": 4.2,
                "crops_grown": "Tomato, Banana",
                "id_type": "Aadhaar",
                "id_number_last4": "4821",
                "consent_given": True,
                "verification_stage": "PENDING_VERIFICATION",
            })
            self.assertEqual(f_res.status_code, 200, f_res.text)
            f_data = f_res.json()
            fid = f_data["user"]["id"]
            self.assertEqual(f_data["user"]["is_sample"], 1)

            # Buyer registration with Other buyer type
            b_res = self.client.post("/api/v1/auth/register", json={
                "name": "Sync Buyer Kavitha",
                "phone": _unique_phone("95"),
                "password": "Password123",
                "role": "buyer",
                "business_name": "Kovai Fresh Outlets",
                "buyer_type": "other",
                "buyer_type_other": "Organic Cooperative",
                "id_number_last4": "7712",
                "consent_given": True,
                "verification_stage": "PENDING_VERIFICATION",
            })
            self.assertEqual(b_res.status_code, 200, b_res.text)
            bid = b_res.json()["user"]["id"]

            # Delivery Partner registration with Other vehicle type
            d_res = self.client.post("/api/v1/auth/register", json={
                "name": "Sync Partner Karthik",
                "phone": _unique_phone("94"),
                "password": "Password123",
                "role": "delivery_partner",
                "vehicle_category": "other",
                "vehicle_type": "Other",
                "vehicle_type_other": "Insulated Farm Reefer 2.5T",
                "plate_number": f"TN38{uuid.uuid4().hex[:5].upper()}",
                "capacity_kg": 2500.0,
                "driving_licence": "TN38-2026-9911",
                "rc_number": "RC-998877",
                "id_number_last4": "3344",
                "consent_given": True,
                "verification_stage": "PENDING_VERIFICATION",
            })
            self.assertEqual(d_res.status_code, 200, d_res.text)
            did = d_res.json()["user"]["id"]

            # Verify SSE broadcast events queued
            emitted = []
            while not q.empty():
                emitted.append(q.get_nowait())
            self.assertEqual(len(emitted), 3)
            self.assertTrue(all("event: user_registered" in msg for msg in emitted))

            # Verify KYC queue returns all 3 with is_sample=1 cleanly
            hdrs = self._staff_headers("super_admin")
            kq = self.client.get("/api/v1/kyc/queue?status=ALL&limit=500", headers=hdrs)
            self.assertEqual(kq.status_code, 200, kq.text)
            q_map = {item["id"]: item for item in kq.json()}
            self.assertIn(fid, q_map)
            self.assertIn(bid, q_map)
            self.assertIn(did, q_map)
            self.assertEqual(q_map[fid]["is_sample"], 1)
            self.assertEqual(q_map[bid]["buyer_type_other"], "Organic Cooperative")
            self.assertEqual(q_map[did]["vehicle_type_other"], "Insulated Farm Reefer 2.5T")

            # Verify Admin users directory includes all 3 near the very top (never buried below slice(0, 25))
            au = self.client.get("/api/v1/admin/users?limit=500", headers=hdrs)
            self.assertEqual(au.status_code, 200, au.text)
            au_ids = [item["id"] for item in au.json()[:25]]
            self.assertIn(fid, au_ids)
            self.assertIn(bid, au_ids)
            self.assertIn(did, au_ids)

            # Admin requests correction -> Android GET /users/{id} receives parsed list + kyc_rejection_reason
            corr = self.client.post(f"/api/v1/kyc/{fid}/review", headers=hdrs, json={
                "action": "CORRECTION_REQUIRED",
                "reason": "Please re-upload clearer Patta boundary extract",
                "correction_fields": ["land_patta", "farm_size"],
            })
            self.assertEqual(corr.status_code, 200, corr.text)
            u_get = self.client.get(f"/api/v1/users/{fid}").json()
            self.assertEqual(u_get["kyc_status"], "CORRECTION_REQUIRED")
            self.assertEqual(u_get["kyc_rejection_reason"], "Please re-upload clearer Patta boundary extract")
            self.assertEqual(u_get["correction_fields"], ["land_patta", "farm_size"])

            # Admin approves farmer -> Android refresh observes APPROVED
            app_res = self.client.post(f"/api/v1/kyc/{fid}/review", headers=hdrs, json={
                "action": "APPROVE",
                "reason": "Land boundary verified",
            })
            self.assertEqual(app_res.status_code, 200, app_res.text)
            u_app = self.client.get(f"/api/v1/users/{fid}").json()
            self.assertEqual(u_app["kyc_status"], "APPROVED")
            self.assertEqual(u_app["is_verified"], 1)
        finally:
            if q in event_subscribers:
                event_subscribers.remove(q)

    def test_02_demo_reset_refuses_to_wipe_real_records(self):
        # Insert a real non-sample farmer (is_sample = 0) into DB
        with db_session() as conn:
            conn.execute("""
                INSERT INTO users (id, phone, name, email, role, kyc_status, is_verified, phone_verified, is_active, is_sample, created_at, updated_at)
                VALUES ('real_farmer_01', '+919900112233', 'Real Protected Farmer', 'real@kisanai.app', 'farmer', 'PENDING_VERIFICATION', 0, 1, 1, 0, '2026-12-12T00:00:00Z', '2026-12-12T00:00:00Z');
            """)
        hdrs = self._staff_headers("super_admin")
        r_reset = self.client.post("/api/v1/admin/reset-demo", headers=hdrs)
        self.assertEqual(r_reset.status_code, 409)
        self.assertIn("SECURITY_BLOCK", r_reset.text)
        # Confirm real record still exists untouched
        r_chk = self.client.get("/api/v1/users/real_farmer_01")
        self.assertEqual(r_chk.status_code, 200)
        self.assertEqual(r_chk.json()["name"], "Real Protected Farmer")


if __name__ == "__main__":
    unittest.main()
