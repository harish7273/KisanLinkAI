import os
import tempfile
import unittest
import uuid
from fastapi.testclient import TestClient

_OTP_FD, _OTP_DB = tempfile.mkstemp(prefix="kisanai_otp_", suffix=".db")
os.close(_OTP_FD)
os.environ["KISANAI_DB_PATH"] = _OTP_DB

from kisan_backend.database import db_session, init_db
from kisan_backend.seed import seed_database
from kisan_backend.main import app
import kisan_backend.main as main_mod
import kisan_backend.auth as auth_mod
import kisan_backend.config as cfg_mod


def _rand_phone(prefix="97"):
    return prefix + str(uuid.uuid4().int % 100000000).zfill(8)


class TestRootAndOtpSeparation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        seed_database()
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(_OTP_DB):
                os.remove(_OTP_DB)
        except OSError:
            pass

    def test_01_root_and_health_endpoints(self):
        r_root = self.client.get("/")
        self.assertEqual(r_root.status_code, 200, r_root.text)
        j_root = r_root.json()
        self.assertEqual(j_root["brand"], "KisanAI")
        self.assertEqual(j_root["status"], "healthy")

        r_health = self.client.get("/health")
        self.assertEqual(r_health.status_code, 200, r_health.text)
        j_h = r_health.json()
        self.assertEqual(j_h["status"], "healthy")
        self.assertTrue(j_h["db_ready"])
        self.assertEqual(j_h["brand"], "KisanAI")
        self.assertIn("sms_configured", j_h)

    def test_02_sample_mode_honest_unverified_vs_checked_demo_otp(self):
        # Register without OTP in sample mode -> phone_verified MUST remain 0
        p1 = _rand_phone("91")
        r1 = self.client.post("/api/v1/auth/register", json={
            "name": "No Otp Farmer",
            "phone": p1,
            "password": "Password123",
            "role": "farmer",
            "id_number_last4": "1122",
        })
        self.assertEqual(r1.status_code, 200, r1.text)
        j1 = r1.json()
        self.assertFalse(j1["phone_verified"])
        self.assertEqual(j1["phone_verification_method"], "unverified")
        self.assertEqual(j1["user"]["phone_verified"], 0)

        # Inline OTP check verifies OTP without creating a duplicate user row
        p2 = _rand_phone("92")
        r_send = self.client.post("/api/v1/auth/otp/send", json={"phone": p2, "role": "buyer"})
        self.assertEqual(r_send.status_code, 200, r_send.text)
        dev_otp = r_send.json()["dev_otp"]
        self.assertTrue(dev_otp)

        r_chk = self.client.post("/api/v1/auth/otp/check", json={
            "phone": p2,
            "otp": dev_otp,
            "role": "buyer",
        })
        self.assertEqual(r_chk.status_code, 200, r_chk.text)
        chk_data = r_chk.json()
        self.assertTrue(chk_data["verified"])
        self.assertEqual(chk_data["verification_method"], "demo_otp")
        tok = chk_data["otp_verification_token"]

        # Confirm user was NOT created prematurely by /otp/check
        with db_session() as conn:
            row = conn.execute("SELECT id FROM users WHERE phone = ?;", (f"+91{p2}",)).fetchone()
            self.assertIsNone(row)

        # Complete registration with otp_verification_token -> succeeds cleanly without 409
        r_reg = self.client.post("/api/v1/auth/register", json={
            "name": "OTP Verified Buyer",
            "phone": p2,
            "password": "Password123",
            "role": "buyer",
            "business_name": "Pollachi Agro Mart",
            "buyer_type": "retailer",
            "id_number_last4": "4455",
            "otp_verification_token": tok,
        })
        self.assertEqual(r_reg.status_code, 200, r_reg.text)
        j2 = r_reg.json()
        self.assertTrue(j2["phone_verified"])
        self.assertEqual(j2["phone_verification_method"], "demo_otp")
        self.assertEqual(j2["user"]["phone_verified"], 1)
        self.assertIn("APP-BUY-", j2["application_ref"])

    def test_03_real_mode_strict_mandatory_sms_otp_enforcement(self):
        orig_main_mode = main_mod.DATA_MODE
        orig_auth_mode = auth_mod.DATA_MODE
        orig_cfg_mode = cfg_mod.DATA_MODE
        try:
            main_mod.DATA_MODE = "real"
            auth_mod.DATA_MODE = "real"
            cfg_mod.DATA_MODE = "real"

            p3 = _rand_phone("93")
            # Send OTP without SMS provider MUST fail cleanly 503
            r_send = self.client.post("/api/v1/auth/otp/send", json={"phone": p3, "role": "farmer"})
            self.assertEqual(r_send.status_code, 503, r_send.text)
            self.assertIn("SMS_PROVIDER_UNCONFIGURED", r_send.text)

            # Demo OTP check blocked 400 in real mode
            r_demo_chk = self.client.post("/api/v1/auth/otp/check", json={
                "phone": p3,
                "otp": "123456",
                "role": "farmer",
            })
            self.assertEqual(r_demo_chk.status_code, 400)

            # Registration without SMS OTP blocked 400 PHONE_OTP_REQUIRED in real mode
            r_no_otp = self.client.post("/api/v1/auth/register", json={
                "name": "Real Unverified Farmer",
                "phone": p3,
                "password": "Password123",
                "role": "farmer",
                "id_number_last4": "9988",
            })
            self.assertEqual(r_no_otp.status_code, 400, r_no_otp.text)
            self.assertIn("PHONE_OTP_REQUIRED", r_no_otp.text)

            # Registration using demo OTP code blocked 400 in real mode
            r_demo_reg = self.client.post("/api/v1/auth/register", json={
                "name": "Real DemoOtp Farmer",
                "phone": p3,
                "password": "Password123",
                "role": "farmer",
                "otp_code": "123456",
                "id_number_last4": "9988",
            })
            self.assertEqual(r_demo_reg.status_code, 400, r_demo_reg.text)
        finally:
            main_mod.DATA_MODE = orig_main_mode
            auth_mod.DATA_MODE = orig_auth_mode
            cfg_mod.DATA_MODE = orig_cfg_mode


if __name__ == "__main__":
    unittest.main()
