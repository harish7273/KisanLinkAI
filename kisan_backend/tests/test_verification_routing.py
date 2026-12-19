import unittest
from kisan_backend.verification_routing import recommend_review

class RoutingTests(unittest.TestCase):
    def test_remote_first(self):
        user = dict(role="farmer", kyc_status="PENDING_VERIFICATION", phone_verified=0, documents=[], district="Tiruppur", village="Udumalpet")
        route = recommend_review(user)
        self.assertEqual(route["lane"], "CLARIFICATION")
        self.assertFalse(route["field_visit_required"])
        user.update(phone_verified=1, documents=[{"id":"reference"}], gps_latitude=10.5, gps_longitude=77.2)
        self.assertEqual(recommend_review(user)["lane"], "REMOTE_REVIEW")
        user.update(kyc_status="UNDER_REVIEW", reviews=[{"action":"FIELD_REFERRAL", "created_at":"2026-12-19"}])
        self.assertEqual(recommend_review(user)["lane"], "FIELD_REFERRAL")
        user["reviews"].append({"action":"REMOTE_REVIEW", "created_at":"2026-12-20"})
        self.assertEqual(recommend_review(user)["lane"], "REMOTE_REVIEW")
        user["kyc_status"]="APPROVED"
        self.assertEqual(recommend_review(user)["lane"], "CLOSED")

if __name__ == "__main__":
    unittest.main()
