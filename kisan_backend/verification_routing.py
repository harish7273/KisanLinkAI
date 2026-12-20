"""Explainable evidence routing. Recommendations never approve or reject KYC."""
OPEN = {"PENDING_VERIFICATION", "UNDER_REVIEW", "CORRECTION_REQUIRED", "NEEDS_INFO", "DOCS_SUBMITTED", "PHONE_VERIFIED", "OTP_PENDING", "DRAFT", "REGISTERED"}

def recommend_review(user):
    status = str(user.get("kyc_status") or "").upper()
    role = user.get("role")
    profile = user.get("profile") or user
    if status not in OPEN:
        return {"lane": "CLOSED", "checks": [], "field_visit_required": False, "method": "metadata_checks", "approval_required": True}
    if role == "farmer":
        for review in sorted(user.get("reviews") or [], key=lambda r: str(r.get("created_at", "")), reverse=True):
            action = review.get("action")
            if action == "FIELD_REFERRAL" and status == "UNDER_REVIEW":
                return {"lane": "FIELD_REFERRAL", "checks": [], "field_visit_required": True}
            if action in ("REMOTE_REVIEW", "CORRECTION_REQUIRED", "APPROVE", "REJECT"):
                break
    checks = []
    if not user.get("phone_verified"):
        checks.append("PHONE")
    docs = user.get("documents") or []
    # Masked identifiers and client filenames alone are not verified identity evidence.
    if not docs:
        checks.append("DOCUMENTS")
    expected = {
        "farmer": {"ID_PROOF", "FARM_PHOTO"},
        "buyer": {"ID_PROOF"},
        "delivery_partner": {"DRIVING_LICENCE", "VEHICLE_RC"},
    }.get(role, set())
    present = {str(d.get("doc_type") or "").upper() for d in docs if d.get("file_ref")}
    if expected and not expected.issubset(present):
        checks.append("REQUIRED_EVIDENCE")
    if any(d.get("status") in ("REJECTED","NEEDS_INFO") for d in docs):
        checks.append("EVIDENCE_REVIEW")
    if any(d.get("mime_type") not in ("image/jpeg","image/png","image/webp","application/pdf") for d in docs):
        checks.append("FILE_TYPE")
    # These hashes represent stored references, not byte-level document authenticity.
    refs = [d.get("file_ref") for d in docs if d.get("file_ref")]
    if len(refs) != len(set(refs)):
        checks.append("DUPLICATE_REFERENCE")
    if role == "farmer":
        if not profile.get("district") or not profile.get("village"):
            checks.append("LOCATION")
        lat, lng = profile.get("gps_latitude"), profile.get("gps_longitude")
        if lat is None or lng is None or not (-90 <= float(lat) <= 90 and -180 <= float(lng) <= 180) or (float(lat) == 0 and float(lng) == 0):
            checks.append("FARM_PIN")
    elif role == "delivery_partner" and profile.get("support_call_status") != "COMPLETED":
        checks.append("SUPPORT_CALL")
    lane = "CLARIFICATION" if checks or status in ("CORRECTION_REQUIRED", "NEEDS_INFO") else "REMOTE_REVIEW"
    return {"lane": lane, "checks": checks, "field_visit_required": False, "method": "metadata_checks", "approval_required": True}

