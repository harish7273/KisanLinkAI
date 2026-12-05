import os
import tempfile
import unittest
import uuid
from fastapi.testclient import TestClient

_WF_FD, _WF_DB = tempfile.mkstemp(prefix="kisanai_wf_", suffix=".db")
os.close(_WF_FD)
os.environ["KISANAI_DB_PATH"] = _WF_DB

from kisan_backend.database import db_session, init_db
from kisan_backend.seed import seed_database
from kisan_backend.main import app
from kisan_backend.integrity import check_integrity
from kisan_backend.integrity_engine import verify_audit_chain


def _unique_phone(prefix="96"):
    return prefix + str(uuid.uuid4().int % 100000000).zfill(8)


class TestWorkflowsRBACAndDemoReset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        seed_database()
        cls.client = TestClient(app)
        cls.tokens = {}
        for role in (
            "founder",
            "field_verification_officer",
            "ops_manager",
            "support_agent",
            "finance_officer",
            "quality_agronomist",
        ):
            r = cls.client.get(f"/api/v1/auth/demo-session?role={role}")
            assert r.status_code == 200, r.text
            cls.tokens[role] = r.json()["token"]

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(_WF_DB):
                os.remove(_WF_DB)
        except OSError:
            pass

    def _hdr(self, role: str):
        return {"Authorization": f"Bearer {self.tokens[role]}"}

    def test_01_vehicle_options_and_role_registrations(self):
        r_cfg = self.client.get("/api/v1/config/vehicle-options")
        self.assertEqual(r_cfg.status_code, 200)
        opts = r_cfg.json()["options"]
        opt_ids = [o["id"] for o in opts]
        self.assertGreaterEqual(len(opts), 12)
        self.assertIn("motorcycle_two_wheeler", opt_ids)
        self.assertIn("refrigerated_reefer_vehicle", opt_ids)
        self.assertIn("electric_cargo_vehicle", opt_ids)
        self.assertIn("other", opt_ids)

        # Delivery partner 'other' without description MUST fail 400
        r_bad_other = self.client.post("/api/v1/auth/register", json={
            "name": "No Desc Driver",
            "phone": _unique_phone("97"),
            "password": "Password123",
            "role": "delivery_partner",
            "vehicle_category": "other",
            "vehicle_type": "Other",
            "vehicle_type_other": "",
        })
        self.assertEqual(r_bad_other.status_code, 400)

        # Every single vehicle option (including 'other' with description) succeeds
        for opt_id in opt_ids:
            r_ok = self.client.post("/api/v1/auth/register", json={
                "name": f"Driver {opt_id[:8]}",
                "phone": _unique_phone("95"),
                "password": "Password123",
                "role": "delivery_partner",
                "vehicle_category": opt_id,
                "vehicle_type": "Other" if opt_id == "other" else opt_id,
                "vehicle_type_other": "Custom Bullock Insulated Cart" if opt_id == "other" else "",
                "plate_number": f"TN38{uuid.uuid4().hex[:5].upper()}",
                "capacity_kg": 1200.0,
                "driving_licence": "TN38-DL-9910",
                "rc_number": "RC-TN38-9910",
                "verification_stage": "PENDING_VERIFICATION",
            })
            self.assertEqual(r_ok.status_code, 200, r_ok.text)
            self.assertEqual(r_ok.json()["user"]["kyc_status"], "PENDING_VERIFICATION")
            self.assertIn("APP-DEL-", r_ok.json()["application_ref"])

        # Buyer 'other' validation
        r_bad_buyer = self.client.post("/api/v1/auth/register", json={
            "name": "Buyer Other Test",
            "phone": _unique_phone("94"),
            "password": "Password123",
            "role": "buyer",
            "buyer_type": "other",
            "buyer_type_other": "",
        })
        self.assertEqual(r_bad_buyer.status_code, 400)

        # List delivery partners works cleanly (SQL bug regression check)
        r_dp = self.client.get("/api/v1/deliveries/partners")
        self.assertEqual(r_dp.status_code, 200, r_dp.text)
        self.assertTrue(isinstance(r_dp.json(), list))

    def test_02_pending_restrictions_rbac_correction_and_suspend_workflow(self):
        # 1. Register Farmer in PENDING_VERIFICATION
        f_phone = _unique_phone("93")
        r_reg = self.client.post("/api/v1/auth/register", json={
            "name": "Workflow Pending Farmer",
            "phone": f_phone,
            "password": "Password123",
            "role": "farmer",
            "district": "Tiruppur",
            "village": "Udumalpet",
            "farm_size_acres": 3.5,
            "verification_stage": "PENDING_VERIFICATION",
            "id_number_last4": "4512",
            "documents": [{"doc_type": "LAND_PATTA", "masked_number": "Patta-12", "file_ref": "patta.jpg"}],
        })
        self.assertEqual(r_reg.status_code, 200, r_reg.text)
        fid = r_reg.json()["user"]["id"]
        f_token = r_reg.json()["token"]

        # Pending user CAN log in and view own profile
        r_login = self.client.post("/api/v1/auth/login", json={"phone": f_phone, "password": "Password123", "role": "farmer"})
        self.assertEqual(r_login.status_code, 200)
        self.assertEqual(r_login.json()["user"]["kyc_status"], "PENDING_VERIFICATION")

        # Pending user CANNOT post listing, join pool, or start auction
        self.assertEqual(self.client.post("/api/v1/listings", json={
            "farmer_id": fid, "crop_id": "crop_001", "quantity": 50.0, "price": 30.0, "location_id": "loc_udumalpet"
        }).status_code, 403)
        self.assertEqual(self.client.post("/api/v1/pools/POOL-NH83-01/join", json={
            "farmer_id": fid, "crop_name": "Tomato", "quantity_kg": 10.0, "pickup_location": "Udumalpet"
        }).status_code, 403)

        # Wrong staff roles CANNOT approve farmer (Finance/Ops blocked 403)
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("ops_manager"),
            json={"action": "APPROVE", "reason": "Wrong officer"},
        ).status_code, 403)
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("finance_officer"),
            json={"action": "APPROVE", "reason": "Wrong officer"},
        ).status_code, 403)

        # Field officer requests correction (missing reason rejected 400, valid reason passes 200)
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("field_verification_officer"),
            json={"action": "CORRECTION_REQUIRED", "reason": ""},
        ).status_code, 400)
        r_corr = self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("field_verification_officer"),
            json={"action": "CORRECTION_REQUIRED", "reason": "Re-upload clearer Land Patta", "correction_fields": ["land_patta"]},
        )
        self.assertEqual(r_corr.status_code, 200, r_corr.text)
        self.assertEqual(r_corr.json()["new_status"], "CORRECTION_REQUIRED")

        # Farmer resubmits correction
        r_resub = self.client.post(
            "/api/v1/auth/resubmit-verification",
            headers={"Authorization": f"Bearer {f_token}"},
            json={"user_id": fid, "farm_name": "Corrected Organic Farm", "note": "Uploaded clearer Patta"},
        )
        self.assertEqual(r_resub.status_code, 200, r_resub.text)
        self.assertEqual(r_resub.json()["kyc_status"], "PENDING_VERIFICATION")

        # Field officer approves farmer -> listing now succeeds!
        r_appr = self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("field_verification_officer"),
            json={"action": "APPROVE", "reason": "All land docs verified"},
        )
        self.assertEqual(r_appr.status_code, 200)
        self.assertEqual(self.client.post("/api/v1/listings", json={
            "farmer_id": fid, "crop_id": "crop_001", "quantity": 50.0, "price": 30.0, "location_id": "loc_udumalpet"
        }).status_code, 200)

        # Suspend blocks approved farmer -> Activate restores
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("field_verification_officer"),
            json={"action": "SUSPEND", "reason": "Policy violation check"},
        ).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/listings", json={
            "farmer_id": fid, "crop_id": "crop_001", "quantity": 25.0, "price": 30.0, "location_id": "loc_udumalpet"
        }).status_code, 403)
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{fid}/review",
            headers=self._hdr("field_verification_officer"),
            json={"action": "ACTIVATE", "reason": "Resolved"},
        ).status_code, 200)
        self.assertEqual(self.client.post("/api/v1/listings", json={
            "farmer_id": fid, "crop_id": "crop_001", "quantity": 25.0, "price": 30.0, "location_id": "loc_udumalpet"
        }).status_code, 200)

    def test_03_delivery_partner_sequence_and_demo_reset(self):
        # Register delivery partner -> Support agent CANNOT approve; Ops CANNOT approve before Support Call
        r_p = self.client.post("/api/v1/auth/register", json={
            "name": "Sequence Partner",
            "phone": _unique_phone("92"),
            "password": "Password123",
            "role": "delivery_partner",
            "vehicle_category": "pickup_truck",
            "vehicle_type": "Pickup Truck",
            "plate_number": f"TN38SP{uuid.uuid4().hex[:3].upper()}",
            "capacity_kg": 1500.0,
            "driving_licence": "TN38-DL-7711",
            "rc_number": "RC-7711",
            "verification_stage": "PENDING_VERIFICATION",
        })
        self.assertEqual(r_p.status_code, 200, r_p.text)
        pid = r_p.json()["user"]["id"]

        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{pid}/review",
            headers=self._hdr("support_agent"),
            json={"action": "APPROVE", "reason": "Trying direct approve"},
        ).status_code, 403)

        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{pid}/review",
            headers=self._hdr("ops_manager"),
            json={"action": "APPROVE", "reason": "Before support call"},
        ).status_code, 400)

        # Support agent logs GOOD call -> Ops manager now approves!
        self.assertEqual(self.client.post(
            f"/api/v1/kyc/{pid}/support-call",
            headers=self._hdr("support_agent"),
            json={"call_outcome": "GOOD", "rating": 5, "notes": "Verified driver & RC."},
        ).status_code, 200)
        r_ok = self.client.post(
            f"/api/v1/kyc/{pid}/review",
            headers=self._hdr("ops_manager"),
            json={"action": "APPROVE", "reason": "Vehicle & call approved"},
        )
        self.assertEqual(r_ok.status_code, 200)

        # Reset demo data: blocked for non-authorized role (support_agent), succeeds for founder
        self.assertEqual(self.client.post("/api/v1/admin/reset-demo", headers=self._hdr("support_agent")).status_code, 403)
        r_reset = self.client.post("/api/v1/admin/reset-demo", headers=self._hdr("founder"))
        self.assertEqual(r_reset.status_code, 200, r_reset.text)
        self.assertEqual(r_reset.json()["counts"]["farmers"], 85)

        # Custom partner 'pid' created before reset is cleanly wiped back to seed state!
        self.assertEqual(self.client.get(f"/api/v1/users/{pid}").status_code, 404)

        # Audit log recorded DEMO_DATA_RESET and hash chain + integrity triggers remain intact
        logs = self.client.get("/api/v1/admin/audit-logs?limit=5", headers=self._hdr("founder")).json()
        self.assertEqual(logs[0]["action"], "DEMO_DATA_RESET")
        self.assertEqual(len(check_integrity()), 0)
        self.assertTrue(verify_audit_chain().get("is_chain_valid"))


if __name__ == "__main__":
    unittest.main()
