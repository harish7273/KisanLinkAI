# KISANAI IMPLEMENTATION PROGRESS & SYSTEM VERIFICATION REPORT

**Project:** KisanAI (Official Project Name — zero Vidhai / FarmDirect branding)
**Baseline Git Commit:** `14eaccc` (`main` branch)
**Pre-Change Backups:** `d:\Kisan AI app\Backups\kisanai_git_checkpoint_20261205_1345.bundle`, `d:\Kisan AI app\Backups\kisanai_workspace_checkpoint_20261205.zip`
**Updated:** 2026-12-05

---

## 1. ARCHITECTURE & UNIFIED BACKEND / DATABASE DESIGN

KisanAI runs as one connected multi-client system backed by FastAPI (`kisan_backend/`) and shared SQLite/PostgreSQL (`kisan_backend/database.py`):

- **Schema & Migrations (`kisan_backend/database.py`):**
  - Core user/profile/logistics tables extended cleanly via non-destructive `ALTER TABLE` migrations:
    - `users`: `phone_verified`, `is_active`, `application_ref`, `assigned_reviewer_id`, `assigned_reviewer_role`, `consent_given`, `correction_fields`, `state`, `block_taluk`.
    - `buyer_profiles`: `buyer_type_other`, `business_reg_no`, `state`, `district`.
    - `delivery_profiles`: `vehicle_category`, `vehicle_type_other`, `vehicle_specs`, `permit_number`, `availability_hours`, `total_deliveries`, `state`, `district`, `address`.
    - `verification_reviews`: `previous_status`, `new_status`, `is_internal_note`, `correction_fields`.
  - Append-only SHA-256 hash-chained `audit_logs` protected by SQLite immutability triggers (`trg_prevent_audit_update`, `trg_prevent_audit_delete`).
- **Role-Based Onboarding & Access Enforcement (`kisan_backend/auth.py`, `main.py`, `marketplace.py`, `logistics_auctions.py`):**
  - Separate registration workflows for **Farmer**, **Buyer**, and **Delivery Partner**.
  - Configurable 12-option Vehicle Master Catalogue (`VEHICLE_OPTIONS`) served at `GET /api/v1/config/vehicle-options` with English, Tamil, and Hindi labels and dynamic field flags (`requires_dl`, `requires_rc`, `requires_insurance`, `requires_permit`, `cold_chain_supported`, `requires_custom_description`), mandating a custom description (`vehicle_type_other`) when `"other"` is chosen.
  - Marketplace/logistics mutations (`PUT /listings/{id}`, `POST /orders/demand`, `POST /orders/checkout`, `POST /orders/{id}/assign`, `POST /auctions/{id}/bid`, `POST /auctions/{id}/buy-now`, `POST /pools/{id}/join`) strictly require `kyc_status == 'APPROVED'` and `is_active == 1`, returning HTTP `403` otherwise.

---

## 2. VERIFICATION LIFECYCLE WORKFLOW

```
[Mobile Registration] ──► OTP_PENDING (real mode) / PHONE_VERIFIED (with OTP) / PENDING_VERIFICATION
                                      │
                                      ▼ (Staff Inspection via Verification Centre)
                             ┌───► UNDER_REVIEW ◄───────────────────┐
                             │        │                              │
                             │        ├──► CORRECTION_REQUIRED ──────┘ (Applicant edits via /api/v1/auth/resubmit-verification)
                             │        │
                             │        ├──► REJECTED (Declined with required reason)
                             │        │
                             │        └──► APPROVED (Full marketplace/dispatch unlocked) ◄──► SUSPENDED (Admin toggle)
```

- **Phone OTP vs. Admin Approval Separation:** `/api/v1/auth/otp/verify` sets `phone_verified = 1` and transitions only to `PHONE_VERIFIED`, never auto-approving KYC.
- **Mobile Pending Hub (`lib/screens/verification_status_screen.dart`):** Unapproved, correction-required, rejected, and suspended users can log in cleanly to inspect `application_ref`, phone verification badge, reviewer notes, review timeline, verify OTP, or submit corrections (`resubmitVerification`), while restricted trading/listing/accepting UI actions are gated via `VerificationStatusScreen.guardVerifiedAction` + `PendingVerificationBanner`.

---

## 3. STAFF ROLE & PERMISSION MATRIX

| Staff Role | Role Key | Verification Authority | Dashboard Modules & Restrictions |
| :--- | :--- | :--- | :--- |
| **Head / Super Admin** | `super_admin` (`founder`) | Approve/Reject/Correct/Suspend/Assign/Notes for Farmers, Buyers & Delivery Partners (cannot self-approve) | Full access across Overview, Verification Centre, Fleet, Users, Orders, Disputes, Support, Finance, Quality, Audit, Settings, Demo Reset (demo mode only) |
| **Operations Manager** | `ops_manager` | Approve/Reject/Correct/Suspend/Assign/Notes for **Buyers** and **Delivery Partners** (Delivery requires completed Support Call log) | Operations Dispatch, Orders, Disputes, Verification Centre (Buyer/Partner), Users, Demo Reset (demo mode only) |
| **Field Officer** | `field_officer` | Approve/Reject/Correct/Under-Review/Notes for **Farmers** (cannot approve Buyers/Partners or manage Finance) | Verification Centre (Farmer dossier + Patta/GPS), Farm & Vehicle Map |
| **Support Agent** | `support_agent` | Log Delivery Partner phone call verification (`/kyc/{id}/support-call`) + internal notes (cannot finalize KYC approval) | Support Inbox & SLA, Partner Call Verification, Orders Lookup, Disputes Queue |
| **Quality / Agronomist** | `quality_officer` | None on KYC | Scanner Oversight (HITL), AGMARK Crop & Grading Rules |
| **Finance Officer** | `finance_officer` | None on KYC | Wallet & Payouts Ledger, Daily GST & Bank Reconciliation |

- **Production Security Lock:** When backend reports `data_mode === 'real'` or `demo_open === false`, `ROLE_SWITCHER_CONFIG.MODE` automatically locks to `'off'`, hides quick demo login & demo reset controls, and backend rejects `/api/v1/admin/reset-demo` with HTTP `403`.

---

## 4. KEY API ENDPOINTS UPGRADED / ADDED

- `GET /api/v1/config/vehicle-options` — Returns the 12 localized vehicle options and dynamic validation metadata.
- `GET /api/v1/staff/role-matrix` — Returns authoritative RBAC capability matrix for the authenticated staff role.
- `POST /api/v1/auth/register` — Role-specific registration returning JWT, `application_ref`, `kyc_status`, `phone_verified`, `is_active`, and `assigned_reviewer_role`.
- `POST /api/v1/auth/resubmit-verification` — Updates applicant fields/documents and returns `CORRECTION_REQUIRED` dossiers to `PENDING_VERIFICATION`.
- `GET /api/v1/kyc/queue` — Staff-authenticated filtered queue (`role`, `status`, `district`, `assigned_reviewer_id`, `date_from`, `date_to`, `q`) with full profile specs, documents, and `reviews` history.
- `POST /api/v1/kyc/{user_id}/review` — Staff RBAC-enforced decision endpoint (`APPROVE`, `REJECT`, `CORRECTION_REQUIRED`, `UNDER_REVIEW`, `SUSPEND`, `ACTIVATE`, `ASSIGN_REVIEWER`, `ADD_NOTE`).
- `POST /api/v1/admin/reset-demo` — Staff-authenticated (`founder`/`ops_manager`), demo-mode-only transactional sample DB reset with concurrency lock (`409` on duplicate calls) and immutable `DEMO_DATA_RESET` audit logging.

---

## 5. MULTILINGUAL AUDIT REPORT (EN / TA / HI)

- **Admin Website (`admin-web/js/i18n.js`):** **168 keys** verified via Node VM `auditMissing()`: **0 missing Tamil (`ta`) keys, 0 missing Hindi (`hi`) keys**. Applies `html[lang="ta"]` / `html[lang="hi"]` typography and line-height rules in `admin-web/css/components.css` to prevent glyph clipping.
- **Flutter Mobile App (`lib/services/language_service.dart`):** **594 keys** in `'en'`, `'ta'`, and `'hi'`. Audited all **331** `tr()` call sites across `lib/` using `audit_i18n.py`: **0 missing EN keys, 0 missing TA keys, 0 missing HI keys**.

---

## 6. ADMIN DASHBOARD REDESIGN, VERIFICATION CENTRE & DEMO RESET REPORT

- **SaaS Operations Overview (`admin-web/index.html` + `css/components.css`):**
  - Replaced hardcoded sample notification cards with real pending Verification/Support queues and live Audit Trail timeline.
  - Added two **Chart.js** charts (`#execOrderChart` order lifecycle bar chart and `#execKycChart` verification pipeline doughnut) computed exclusively from live backend arrays.
  - Added Light/Dark theme switcher with persisted `localStorage` preference.
- **Verification Centre (`#/admin/field-kyc`):**
  - 7 status tabs (`All Applications`, `Pending`, `Under Review`, `Correction Required`, `Approved`, `Rejected`, `Suspended`), multi-field filters (Role, District, Assigned Reviewer, Date range, Search), rich `openKycDrawer` showing `application_ref`, watermarked SVG documents preview, review timeline, role-gated action bar, and `#kycActionModal` replacing native browser `prompt()`.
- **Demo Reset Repair & Verification:**
  - Replaced `window.confirm()` with styled `#resetDemoModal` requiring explicit confirmation checkbox, disabling duplicate clicks (`_demoResetInFlight` lock), displaying progress feedback, restoring canonical dataset counts, and logging `DEMO_DATA_RESET`.
  - **Chrome Headless CDP E2E Verification (`scratch/run_admin_e2e_harness.py`):** Connected to isolated FastAPI + static `admin-web`, verified 85 farmers / 215 queued KYC entries, verified both Chart.js canvases, verified live EN -> TA -> HI -> EN switching on Verification Centre, verified filter tabs + drawer `Application Ref`, and executed Demo Reset Modal end-to-end with **0 console JavaScript exceptions**.

---

## 7. VERIFIED POST-EDIT TEST & BUILD RESULTS

- **Backend Isolated Test Suites (`scratch/run_all_backend_isolated.py`):**
  - `test_phase*.py`: **62/62 passed**
  - `kisan_backend.tests.test_unified_e2e`: **2/2 passed**
  - `kisan_backend.tests.test_workflows_and_reset`: **3/3 passed**
  - `scripts/phase12_master_attack_suite.py`: **6/6 attacks blocked**
- **Flutter Tests (`flutter test --no-pub`):**
  - `offline_explore_test.dart`, `registration_verification_i18n_test.dart`, `location_and_workflow_test.dart`, `verify_input_driven_features.dart`, `test_voice.dart`, `test_voice_nlu.dart`: **52/52 passed**
  - `test_scanner_truth.dart`: **5/5 passed**
- **Flutter Static Analysis (`flutter analyze --no-fatal-warnings --no-fatal-infos lib test`):** Exited with **code 0** (zero errors).
- **CI Security & Hygiene Checks:**
  - `python -m kisan_backend.integrity`: **Total Problems Found: 0**
  - `python admin-web/scan_emojis.py`: **PASSED: 0 violations**
  - `python admin-web/build_index.py`: **admin-web/index.html validated successfully (185763 bytes)**
  - `python scripts/secret_scan.py`: **0 findings**
- **Signed Release APK (`KisanAI.apk`):**
  - Built via `flutter build apk --release --target-platform android-arm64` (`98,649,557` bytes / ~94.1 MB, SHA-256 `A263EEB898E5DC35BDF2D97D93D2232C064A7C423465D99150C873CC568FCF0C`).

---

## 8. KNOWN NOTES & DEPLOYMENT BOUNDARY

- All verification servers and test runs executed strictly locally in isolated temporary SQLite databases; production cloud deployment (`render.yaml` / GitHub Pages) and external `git push` are intentionally held pending explicit founder approval.
