import os
import tempfile
import unittest
import uuid
from fastapi.testclient import TestClient

# Isolate E2E DB before importing app / seed helpers
_E2E_FD, _E2E_DB = tempfile.mkstemp(prefix="kisanai_e2e_", suffix=".db")
os.close(_E2E_FD)
os.environ["KISANAI_DB_PATH"] = _E2E_DB

from kisan_backend.database import db_session, init_db
from kisan_backend.seed import seed_database
from kisan_backend.main import app
from kisan_backend.integrity import check_integrity
from kisan_backend.integrity_engine import verify_audit_chain
from kisan_backend.auth import FAILED_LOGIN_ATTEMPTS


class TestUnifiedAppAndDashboardE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        FAILED_LOGIN_ATTEMPTS.clear()
        init_db()
        seed_database()
        cls.client = TestClient(app)

        # Obtain sample-mode staff JWTs via /api/v1/auth/demo-session
        cls.staff_tokens = {}
        for role in ("founder", "field_verification_officer", "ops_manager", "finance_officer", "support_agent", "quality_agronomist"):
            res = cls.client.get(f"/api/v1/auth/demo-session?role={role}")
            assert res.status_code == 200, res.text
            cls.staff_tokens[role] = res.json()["token"]

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(_E2E_DB):
                os.remove(_E2E_DB)
        except OSError:
            pass

    def _staff_headers(self, role: str) -> dict:
        return {"Authorization": f"Bearer {self.staff_tokens[role]}"}

    def test_01_mobile_blocks_staff_login_and_duplicate_phones(self):
        # Staff email/phone blocked on mobile app login & registration
        r_staff = self.client.post("/api/v1/auth/register", json={
            "name": "Fake Staff",
            "phone": "9999900001",
            "password": "Password123",
            "role": "staff",
        })
        self.assertEqual(r_staff.status_code, 400)

        r_staff_login = self.client.post("/api/v1/auth/login", json={
            "phone": "9443311001",  # ops_manager phone in seed
            "password": "any",
        })
        self.assertEqual(r_staff_login.status_code, 403)

    def test_02_full_cross_system_farm_to_buyer_to_settlement_flow(self):
        sfx = uuid.uuid4().hex[:4]
        farmer_phone = f"981110{sfx[:4] if sfx.isdigit() else '1234'}"
        buyer_phone = f"982220{sfx[:4] if sfx.isdigit() else '2345'}"
        partner_phone = f"983330{sfx[:4] if sfx.isdigit() else '3456'}"
        # Ensure unique numeric 10-digit phones
        farmer_phone = "981000" + str(abs(hash("f" + sfx)) % 9000 + 1000)
        buyer_phone = "982000" + str(abs(hash("b" + sfx)) % 9000 + 1000)
        partner_phone = "983000" + str(abs(hash("p" + sfx)) % 9000 + 1000)

        # 1. Farmer registers in App with KYC documents + Farm GPS
        r_f = self.client.post("/api/v1/auth/register", json={
            "name": "E2E Murugan Farmer",
            "phone": farmer_phone,
            "password": "FarmerPass@123",
            "role": "farmer",
            "district": "Coimbatore",
            "village": "Pollachi",
            "farm_name": "Murugan Organic Acres",
            "farm_size_acres": 4.2,
            "crops_grown": "Organic Tomato",
            "gps_latitude": 10.6580,
            "gps_longitude": 77.0080,
            "id_type": "Aadhaar",
            "id_number_last4": "4821",
            "documents": [
                {"doc_type": "AADHAAR", "masked_number": "XXXX-4821", "file_ref": "aadhaar_murugan.jpg"},
                {"doc_type": "LAND_PATTA", "masked_number": "Pollachi-12", "file_ref": "patta_murugan.jpg"},
            ],
        })
        self.assertEqual(r_f.status_code, 200, r_f.text)
        farmer_data = r_f.json()
        farmer_id = farmer_data["user"]["id"]
        self.assertEqual(farmer_data["user"]["kyc_status"], "UNDER_REVIEW")

        # Duplicate phone must return 409
        r_dup = self.client.post("/api/v1/auth/register", json={
            "name": "Duplicate Murugan",
            "phone": farmer_phone,
            "password": "FarmerPass@123",
            "role": "farmer",
        })
        self.assertEqual(r_dup.status_code, 409)

        # Unverified farmer blocked from publishing produce listing on backend!
        r_unverified_list = self.client.post("/api/v1/listings", json={
            "farmer_id": farmer_id,
            "crop_id": "crop_001",
            "quantity": 100.0,
            "price": 32.0,
            "location_id": "loc_udumalpet",
        })
        self.assertEqual(r_unverified_list.status_code, 403)

        # 2. Admin Web KYC Queue shows newly registered Farmer with documents
        r_q = self.client.get("/api/v1/kyc/queue", headers=self._staff_headers("field_verification_officer"))
        self.assertEqual(r_q.status_code, 200)
        q_ids = [item["id"] for item in r_q.json()]
        self.assertIn(farmer_id, q_ids)

        # Field Verification Officer approves Farmer KYC
        r_f_app = self.client.post(
            f"/api/v1/kyc/{farmer_id}/review",
            headers=self._staff_headers("field_verification_officer"),
            json={"action": "APPROVE", "reviewer_id": "staff_field", "notes": "GPS and Land Patta verified"},
        )
        self.assertEqual(r_f_app.status_code, 200, r_f_app.text)

        # 3. Verified Farmer creates listing -> visible in Buyer Marketplace API
        r_list = self.client.post("/api/v1/listings", json={
            "farmer_id": farmer_id,
            "crop_id": "crop_001",
            "quantity": 150.0,
            "price": 30.0,
            "location_id": "loc_udumalpet",
        })
        self.assertEqual(r_list.status_code, 200, r_list.text)
        listing_id = r_list.json()["id"]

        r_mkt = self.client.get("/api/v1/listings")
        self.assertEqual(r_mkt.status_code, 200)
        self.assertIn(listing_id, [l["id"] for l in r_mkt.json()])

        # 4. Buyer registers in App -> Ops Manager approves Buyer
        r_b = self.client.post("/api/v1/auth/register", json={
            "name": "E2E Kovai Mart",
            "phone": buyer_phone,
            "password": "BuyerPass@123",
            "role": "buyer",
            "buyer_type": "retailer",
            "business_name": "Kovai Fresh Mart",
            "address": "RS Puram, Coimbatore",
            "district": "Coimbatore",
            "id_type": "Aadhaar",
            "id_number_last4": "7712",
            "documents": [{"doc_type": "AADHAAR", "masked_number": "XXXX-7712", "file_ref": "buyer_id.jpg"}],
        })
        self.assertEqual(r_b.status_code, 200, r_b.text)
        buyer_id = r_b.json()["user"]["id"]

        r_b_app = self.client.post(
            f"/api/v1/kyc/{buyer_id}/review",
            headers=self._staff_headers("ops_manager"),
            json={"action": "APPROVE", "reviewer_id": "staff_ops", "notes": "Storefront & KYC verified"},
        )
        self.assertEqual(r_b_app.status_code, 200, r_b_app.text)

        # 5. Delivery Partner registers -> Support Agent logs verification call -> Ops Manager approves Partner
        r_p = self.client.post("/api/v1/auth/register", json={
            "name": "E2E Ravi Fleet",
            "phone": partner_phone,
            "password": "DriverPass@123",
            "role": "delivery_partner",
            "vehicle_type": "Mini-Truck",
            "plate_number": "TN-38-ZZ-9901",
            "capacity_kg": 1500.0,
            "has_cold_chain": True,
            "driving_licence": "TN38-DL-88123",
            "rc_number": "RC-TN38-9901",
            "documents": [
                {"doc_type": "DRIVING_LICENCE", "masked_number": "TN38-DL-88123", "file_ref": "dl.jpg"},
                {"doc_type": "VEHICLE_RC", "masked_number": "RC-TN38-9901", "file_ref": "rc.jpg"},
            ],
        })
        self.assertEqual(r_p.status_code, 200, r_p.text)
        partner_id = r_p.json()["user"]["id"]

        r_call = self.client.post(
            f"/api/v1/kyc/{partner_id}/support-call",
            headers=self._staff_headers("support_agent"),
            json={"call_outcome": "GOOD", "rating": 5, "agent_id": "staff_support", "notes": "Phone & DL check passed"},
        )
        self.assertEqual(r_call.status_code, 200, r_call.text)

        r_p_app = self.client.post(
            f"/api/v1/kyc/{partner_id}/review",
            headers=self._staff_headers("ops_manager"),
            json={"action": "APPROVE", "reviewer_id": "staff_ops", "notes": "Fleet approved"},
        )
        self.assertEqual(r_p_app.status_code, 200, r_p_app.text)

        # 6. Buyer posts Demand -> Visible in /api/v1/demands -> Farmer accepts/responds -> Assign Partner
        r_dem = self.client.post("/api/v1/orders/demand", json={
            "buyer_id": buyer_id,
            "crop_id": "Organic Tomato",
            "quantity": 60.0,
            "target_price": 32.0,
            "destination_location_id": "loc_cbe_central",
            "delivery_mode": "delivery_partner",
            "cold_chain_required": True,
        })
        self.assertEqual(r_dem.status_code, 200, r_dem.text)
        order_id = r_dem.json().get("order_id") or r_dem.json()["id"]

        r_dem_list = self.client.get("/api/v1/demands")
        self.assertEqual(r_dem_list.status_code, 200)
        self.assertIn(order_id, [d["id"] for d in r_dem_list.json()])

        r_resp = self.client.post(f"/api/v1/demands/{order_id}/respond", json={
            "farmer_id": farmer_id,
            "note": "Can deliver fresh harvest today",
        })
        self.assertEqual(r_resp.status_code, 200, r_resp.text)

        # Mutual partner assignment & status progression
        r_assign = self.client.post(f"/api/v1/orders/{order_id}/assign", json={"partner_id": partner_id})
        self.assertEqual(r_assign.status_code, 200, r_assign.text)

        # Partner is assigned; partner picks up and marks IN_TRANSIT -> Handover
        r_transit = self.client.post(f"/api/v1/orders/{order_id}/status", json={
            "status": "IN_TRANSIT", "actor_id": partner_id, "actor_role": "delivery_partner",
        })
        self.assertEqual(r_transit.status_code, 200, r_transit.text)

        # Fetch order delivery_otp from dossier & test wrong OTP rejection before correct handover
        r_dos = self.client.get(f"/api/v1/orders/{order_id}")
        self.assertEqual(r_dos.status_code, 200)
        correct_otp = r_dos.json()["order"]["delivery_otp"]

        r_bad_otp = self.client.post(f"/api/v1/orders/{order_id}/handover", json={
            "otp": "0000", "actor_id": partner_id, "actor_role": "delivery_partner",
        })
        self.assertEqual(r_bad_otp.status_code, 400)

        r_good_otp = self.client.post(f"/api/v1/orders/{order_id}/handover", json={
            "otp": correct_otp, "actor_id": partner_id, "actor_role": "delivery_partner",
        })
        self.assertEqual(r_good_otp.status_code, 200, r_good_otp.text)

        # Farmer wallet received produce payout!
        r_wal = self.client.get(f"/api/v1/wallets/{farmer_id}")
        self.assertEqual(r_wal.status_code, 200)
        self.assertGreater(float(r_wal.json()["balance"]), 0.0)

        # 7. Auctions (Ascending proxy + Dutch buy-now) & KisanPool & Offline Sync idempotency
        r_auc1 = self.client.post("/api/v1/auctions", json={
            "farmer_id": farmer_id, "crop_id": "crop_001", "mode": "ASCENDING",
            "quantity_kg": 100.0, "start_price": 25.0, "duration_minutes": 60,
        })
        self.assertEqual(r_auc1.status_code, 200, r_auc1.text)
        auc1_id = r_auc1.json()["id"]

        r_bid = self.client.post(f"/api/v1/auctions/{auc1_id}/bid", json={
            "bidder_id": buyer_id, "amount": 28.0, "max_proxy_amount": 35.0,
        })
        self.assertEqual(r_bid.status_code, 200, r_bid.text)

        r_auc2 = self.client.post("/api/v1/auctions", json={
            "farmer_id": farmer_id, "crop_id": "crop_001", "mode": "DUTCH",
            "quantity_kg": 80.0, "start_price": 40.0, "min_price": 25.0, "price_step": 2.0,
        })
        self.assertEqual(r_auc2.status_code, 200, r_auc2.text)
        auc2_id = r_auc2.json()["id"]

        r_dutch = self.client.post(f"/api/v1/auctions/{auc2_id}/buy-now", json={
            "buyer_id": buyer_id, "delivery_mode": "delivery_partner",
        })
        self.assertEqual(r_dutch.status_code, 200, r_dutch.text)

        # Offline batch sync idempotency
        cid = f"cli_e2e_{uuid.uuid4().hex[:6]}"
        sync_payload = [{
            "client_mutation_id": cid, "user_id": farmer_id, "action_type": "CREATE_LISTING",
            "payload": {"crop_id": "crop_001", "quantity": 25.0, "price": 29.0},
        }]
        s1 = self.client.post("/api/v1/sync/batch", json=sync_payload)
        s2 = self.client.post("/api/v1/sync/batch", json=sync_payload)
        self.assertEqual(s1.status_code, 200, s1.text)
        self.assertEqual(s1.json()["results"][0]["server_entity_id"], s2.json()["results"][0]["server_entity_id"])
        self.assertEqual(s2.json()["results"][0]["status"], "ALREADY_SYNCED")

        # 8. DB & Audit Hash Chain integrity check across all actions = 0 problems!
        problems = check_integrity()
        self.assertEqual(len(problems), 0, f"Integrity issues: {problems}")
        chain_res = verify_audit_chain()
        self.assertTrue(chain_res.get("is_chain_valid"), chain_res)


if __name__ == "__main__":
    unittest.main()
