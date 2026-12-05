# KISANAI ENTERPRISE MASTER SYSTEM ARCHITECTURE & KNOWLEDGE TRANSFER MANUAL

**Canonical Project Name:** KisanAI  
**Target Transfer Recipient:** ChatGPT (AI Successor Architecture & Engineering Team)  
**Lead Auditor:** Senior Software Architect & Full-Stack Systems Engineer  
**System Version:** Release 2.5.0 Enterprise Architecture  
**Canonical Git Baseline:** Branch `main` | Commit `14eaccc` | Working Tree Clean  
**Master PDF Document:** [KisanAI_Master_Project_Handover_Documentation.pdf](file:///d:/Kisan%20AI%20app/APP/KisanAI_Master_Project_Handover_Documentation.pdf)  

---

## EXECUTIVE SUMMARY & SYSTEM BASELINE

KisanAI is an enterprise-grade agricultural supply-chain and direct commerce ecosystem engineered to eliminate intermediary middlemen from the Indian farm-to-buyer transaction loop. Operating on a strict **0% platform commission on agricultural produce**, the platform generates sustainable enterprise revenue via cold-chain logistics aggregation and value-added telematics.

The system seamlessly unifies three operational layers:
1. **Multi-Role Mobile Client (Flutter 3.x):** A unified binary (`KisanAI.apk`, 94.1 MB ARM64-v8a) serving Farmers, Buyers, and Delivery Partners, with separate role registrations (12 configurable delivery vehicle categories + custom `"Other"`), `VerificationStatusScreen` for pending/correction/rejected/suspended states, and full EN/TA/HI localization.
2. **Authoritative REST Backend (FastAPI / Python 3.11/3.13):** Enforces an 11-step canonical order state machine, 9-state verification lifecycle, cryptographic audit trails, and zero-trust RBAC (`/api/v1/staff/role-matrix`, `/api/v1/kyc/queue`, `/api/v1/kyc/{id}/review`, `/api/v1/admin/reset-demo`).
3. **Enterprise Web HQ (admin-web/):** A zero-build vanilla ES6+ SaaS Single Page Application with Chart.js real-data charts, full Verification Centre drawer & modals, EN/TA/HI i18n, Light/Dark themes, Production Role Lock, and Leaflet GIS mapping across 6 specialized staff workstations.

---

## DUAL PRESENTATION VERIFICATION MATRIX

The codebase satisfies all claims made across two competitive presentations:
1. **Innovators Arena PPT:** Voice listing in Tamil/Hindi/English, AI quality scanner (Grades A/B/C/Reject), vehicle-matched cold-chain transport, direct pickup fork (Rs. 0 delivery fee), Agmarknet mandi price hints, double-entry escrow ledger.
2. **HackZ'26 PPT (Team Agriminds, Supply Chain Track):** The 12-Feature Trust Layer (Staff KYC approval, duplicate account detection, 500m farm GPS geofence, AI Quality Passport with 64-bit dHash, signed lot QR traceability, 3-attempt OTP handover lockout, escrow release gates, tamper-evident SHA-256 blockchain audit ledger with SQLite C-triggers, fraud risk engine, OWASP server hardening, trust scores, and cold-chain temperature alerts).

---

## REPOSITORY WORKSPACE & COMPONENT MAP

```
D:\Kisan AI app\APP
├── .env                              [Environment secrets, demo flags, founder meta]
├── Dockerfile                        [Multi-stage Python 3.11-slim container definition]
├── render.yaml                       [Infrastructure-as-Code for Render Cloud & PostgreSQL]
├── requirements-api.txt              [Production Python dependencies for FastAPI backend]
├── pubspec.yaml                      [Flutter 3.x configuration, assets, dependencies]
├── KisanAI.apk                       [Production-ready signed Android release binary (94.1 MB)]
├── KISANAI_IMPLEMENTATION_PROGRESS.md [Verification workflow, RBAC matrix, test & i18n audit report]
├── KisanAI_Master_Project_Handover_Documentation.pdf [Master 9-page PDF manual]
├── MASTER_CONTEXT.md                 [Root master markdown knowledge reference]
├── README.md                         [Architecture blueprint and test documentation]
│
├── kisan_backend/                    [AUTHORITATIVE PYTHON REST API & TRUST ENGINE]
│   ├── main.py                       [FastAPI app, OWASP security headers, CORS, trilingual API]
│   ├── auth.py                       [JWT token manager, bcrypt hasher, RBAC middleware]
│   ├── config.py                     [Pydantic settings parser, environment loader]
│   ├── database.py                   [SQLAlchemy core, connection pool, triggers installer]
│   ├── kyc.py                        [Aadhaar/PAN format verifier, 500m GPS geofence checker]
│   ├── quality.py                    [Perceptual dHash calculator, grading algorithm]
│   ├── delivery_trust.py             [OTP generator, 3-attempt lockout, telematics engine]
│   ├── state_machine.py              [11-step canonical order lifecycle, escrow gates]
│   ├── integrity_engine.py           [SHA-256 hash-chained audit engine, trigger generator]
│   ├── integrity.py                  [Cryptographic validation CLI for ledger, hashes, links]
│   ├── support.py                    [Trilingual support ticket engine, emergency SOS dispatch]
│   ├── seed.py                       [Deterministic data generator: 65 crops, 85 farmers, 415 orders]
│   ├── kisanai_sample.db             [Canonical sample SQLite database with triggers]
│   └── tests/                        [Automated test suite: 67 isolated tests (Phase 1-8, Unified E2E, Workflows/Reset)]
│
├── admin-web/                        [OPERATIONS & MANAGEMENT WEB HEADQUARTERS]
│   ├── index.html                    [SPA containing 6 role workstations & public QR verifier]
│   ├── 404.html                      [GitHub Pages SPA routing bridge]
│   ├── server.py                     [Local development HTTP server with zero-cache headers]
│   ├── scan_emojis.py                [Strict zero-emoji linter for web assets]
│   ├── css/                          [tokens.css, components.css, leaflet.css]
│   ├── js/                           [role-store.js, data-store.js, map-engine.js, kisan-map.js, i18n.js]
│   └── data/production_seed_data.json[Static fallback dataset matching backend seed state]
│
├── lib/                              [FLUTTER 3.X MOBILE APPLICATION CODEBASE]
│   ├── main.dart                     [Application entrypoint, provider tree, routing gate]
│   ├── screens/role_screen.dart      [Tri-Role Entry Gate: Farmer, Buyer, Delivery Partner]
│   ├── screens/                      [Farmer, Buyer, Delivery, Voice, Quality, and Tracking screens]
│   ├── services/                     [Auth, API, Quality, Audio, Offline SQLite sync services]
│   └── widgets/                      [Live maps, voice buttons, product cards, bottom navbars]
│
├── scripts/                          [VERIFICATION, ATTACK SUITES & AUTOMATION TOOLS]
│   ├── phase12_master_attack_suite.py [6/6 Security attack simulation script]
│   ├── secret_scan.py                [Entropy and regex scanner for private keys]
│   └── build_definitive_master_pdf.py[ReportLab master PDF compiler]
│
├── backend/                          [OBSOLETE: Early Java Spring Boot Razorpay prototype]
├── PricePrediction/                  [SUBSUMED: Standalone Python Agmarknet scraper prototype]
└── functions/                        [EXPERIMENTAL: Early Firebase Cloud Functions prototype]
```

---

## THE 11-STEP CANONICAL ORDER STATE MACHINE

All transactions are authoritatively locked to the following sequential states in `kisan_backend/state_machine.py`:

```
1. CREATED
   └── 2. DEMAND_ACCEPTED
       └── 3. ESCROW_LOCKED (Buyer funds secured in platform vault)
           └── 4. DRIVER_ASSIGNED
               └── 5. DRIVER_AT_FARM
                   └── 6. PICKUP_VERIFIED (Farmer OTP validated)
                       └── 7. IN_TRANSIT (Cold-chain monitoring active)
                           └── 8. DRIVER_AT_BUYER
                               └── 9. DELIVERED (Buyer OTP validated)
                                   └── 10. SETTLED (100% produce fee to Farmer, logistics to Driver)
                                       └── 11. COMPLETED
```

---

## MASTER COMMAND CHEAT-SHEET FOR CHATGPT

```bash
# 1. Run Authoritative Backend (FastAPI):
python -m uvicorn kisan_backend.main:app --host 0.0.0.0 --port 8000 --reload

# 2. Run Admin Web Console (Port 8080):
python admin-web/server.py 8080

# 3. Run Automated Unit & Integration Tests (67 backend tests across isolated DBs):
python -m unittest discover -s kisan_backend/tests -p "test_phase*.py"
python -m unittest kisan_backend.tests.test_unified_e2e kisan_backend.tests.test_workflows_and_reset

# 4. Run Master Security Attack Suite (6 blocked attacks):
python -m scripts.phase12_master_attack_suite

# 5. Run Database Cryptographic Integrity Check:
python -m kisan_backend.integrity

# 6. Re-seed Clean Canonical Sample Database:
python -m kisan_backend.seed

# 7. Scan Web Assets for Zero-Emoji Compliance:
python admin-web/scan_emojis.py

# 8. Re-compile Master Handover PDF:
python scripts/generate_definitive_master_pdf.py
```

---

## NON-NEGOTIABLE ARCHITECTURAL INVARIANTS

1. **Zero Commission Policy:** Never charge commission on farmer produce. Platform revenue is derived strictly from delivery logistics aggregation.
2. **Escrow Release Invariant:** Payouts to the farmer's wallet are unlocked exclusively upon cryptographic verification of the 4-digit buyer delivery OTP. Direct jumps to `SETTLED` are forbidden.
3. **Audit Ledger Immutability:** The `audit_ledger` table is protected by C-triggers (`BEFORE UPDATE`, `BEFORE DELETE`) enforcing an append-only SHA-256 blockchain.
4. **Zero Emoji Policy:** All user interfaces, website controls, and backend logs must maintain clean typography with zero Unicode emojis.
5. **Branding Consistency:** The canonical platform name is **KisanAI**. Legacy names (*Vidhai*, *FarmDirect*) must remain isolated to deprecated prototype directories.
6. **Privacy Protection:** Founder contact numbers and personal credentials are strictly isolated in `.env` and must never appear in code, documentation, screenshots, or logs.
