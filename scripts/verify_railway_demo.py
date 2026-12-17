"""Verify the deployed sample backend with synthetic records only."""
import json
import os
import secrets
import time
import urllib.request
import urllib.error

BASE = os.environ.get("KISANAI_API_URL", "https://kisanai-backend-demo.up.railway.app").rstrip("/")


def request(path, body=None, token=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode() if body is not None else None, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f"{path}: HTTP {error.code}") from error


def verify():
    # A push may trigger a Railway deployment; wait until it responds.
    for attempt in range(12):
        try:
            health = request("/health")
            break
        except (OSError, RuntimeError):
            if attempt == 11:
                raise
            time.sleep(10)
    assert health["brand"] == "KisanAI" and health["status"] == "healthy" and health["db_ready"] is True
    assert health["data_mode"] == "sample" and health["demo_open"] is True
    assert health["sms_configured"] is False, "Live smoke checks require SMS disabled"
    print("PASS: HTTPS backend and database ready in demo mode")
    with urllib.request.urlopen(BASE + "/admin/", timeout=30) as response:
        html = response.read().decode()
        assert response.status == 200 and "KisanAI" in html and "data-store.js" in html
    with urllib.request.urlopen(BASE + "/admin/js/data-store.js", timeout=30) as response:
        assert response.status == 200
    print("PASS: Admin site and JavaScript load")
    staff = request("/api/v1/auth/demo-session?role=super_admin")["token"]
    cases = {
        "farmer": {"farm_size_acres": 2, "district": "Coimbatore", "village": "Pollachi", "farm_name": "SYNTHETIC CI FARM"},
        "buyer": {"buyer_type": "other", "buyer_type_other": "Synthetic test co-op", "business_name": "SYNTHETIC CI BUYER"},
        "delivery_partner": {"vehicle_category": "other", "vehicle_type": "Other", "vehicle_type_other": "Synthetic goods vehicle", "plate_number": "CI" + secrets.token_hex(4).upper(), "capacity_kg": 750}
    }
    registered = []
    for role, fields in cases.items():
        data = {"name": "DEMO CI " + role, "phone": "+91000" + str(secrets.randbelow(10000000)).zfill(7),
                "password": secrets.token_urlsafe(16), "role": role, "consent_given": True,
                "verification_stage": "PENDING_VERIFICATION", "id_number_last4": "0000", **fields}
        result = request("/api/v1/auth/register", data)
        user = result["user"]
        assert user["is_sample"] == 1 and user["kyc_status"] == "PENDING_VERIFICATION"
        registered.append((user["id"], result["token"], role))
    queue = request("/api/v1/kyc/queue?status=ALL&limit=500", token=staff)
    assert all(uid in {x["id"] for x in queue} for uid, _, _ in registered)
    print("PASS: Three app registration payloads visible in admin verification queue")
    for uid, token, role in registered:
        request(f"/api/v1/kyc/{uid}/review", {"action": "APPROVE", "reason": "Synthetic CI verification"}, staff)
        user = request(f"/api/v1/users/{uid}", token=token)
        assert user["kyc_status"] == "APPROVED" and user["is_verified"] == 1
        print("PASS: " + role + " manual founder approval reflected in app status")
    print("PASS: Live demo registration/approval API workflow; synthetic records retained for inspection")


if __name__ == "__main__":
    verify()
