import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable
)
from reportlab.pdfgen import canvas


class StatusReportCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int):
        self.saveState()
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.6)
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#334155"))
            self.drawString(36, 812, "KISANAI — CURRENT PROJECT STATE & HANDOVER REPORT FOR CHATGPT")
            self.drawRightString(559, 812, "SNAPSHOT: 2026-12-05")
            self.line(36, 805, 559, 805)
        self.line(36, 36, 559, 36)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        self.drawString(36, 24, "KisanAI Live Technical Brief | Repository: github.com/harish7273/KisanLinkAI")
        self.drawRightString(559, 24, f"Page {self._pageNumber} of {total_pages}")
        self.restoreState()


def _tbl(data, col_widths, header_bg="#0F172A"):
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_bg)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def build_current_status_pdf(output_path: str):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=48,
        bottomMargin=46,
    )
    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("TitleSt", parent=styles["Heading1"], fontSize=20, leading=24, textColor=colors.HexColor("#0F172A"), spaceAfter=6)
    sub_st = ParagraphStyle("SubSt", parent=styles["Normal"], fontSize=10.5, leading=14, textColor=colors.HexColor("#475569"), spaceAfter=12)
    h1 = ParagraphStyle("H1", parent=styles["Heading2"], fontSize=13, leading=17, textColor=colors.HexColor("#065F46"), spaceBefore=10, spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading3"], fontSize=10.5, leading=14, textColor=colors.HexColor("#1E293B"), spaceBefore=8, spaceAfter=4)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#1E293B"), spaceAfter=5)
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=14, bulletIndent=4, spaceAfter=3)
    alert_box = ParagraphStyle("Alert", parent=body, backColor=colors.HexColor("#FEF3C7"), borderColor=colors.HexColor("#F59E0B"), borderWidth=0.8, borderPadding=8, spaceBefore=6, spaceAfter=8)
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=8, leading=10.5, textColor=colors.HexColor("#1E293B"))
    cell_b = ParagraphStyle("CellB", parent=cell, fontName="Helvetica-Bold")
    cell_hdr = ParagraphStyle("CellHdr", parent=cell_b, fontSize=8.5, textColor=colors.white)

    P = Paragraph
    story = []

    # Cover Header
    story.append(P("KISANAI — CURRENT PROJECT STATE & HANDOVER REPORT", title_st))
    story.append(P(
        "Verified Current Snapshot for ChatGPT | Generated 2026-12-05 | Replaces Prior Handover Figures With Verified Live Measurements",
        sub_st
    ))
    story.append(HRFlowable(width="100%", thickness=1.2, color=colors.HexColor("#10B981"), spaceAfter=10))

    story.append(P(
        "<b>EXECUTIVE SUMMARY (READ FIRST):</b> All code upgrades across the unified FastAPI backend "
        "(<b>kisan_backend/</b>), Flutter mobile app (<b>lib/</b> + signed release <b>KisanAI.apk</b>), and "
        "Admin Operations Website (<b>admin-web/</b>) are implemented, locally verified, committed to "
        "<b>main</b>, and published to GitHub Pages (<b>https://harish7273.github.io/KisanLinkAI/</b>). "
        "<b>CRITICAL DEPLOYMENT GAP EXPLAINING WHY WEBSITE DATA APPEARS STATIC:</b> Both cloud backend URLs "
        "(<b>https://kisanlinkai-backend.onrender.com/health</b> and fallback "
        "<b>https://kisanai-cloud-api.onrender.com/health</b>) currently return <b>HTTP 404 Not Found</b> "
        "because the Render web service in <b>render.yaml</b> is not yet live. While the cloud backend returns 404, "
        "GitHub Pages serves the updated SaaS UI backed only by static offline sample cache "
        "(<b>admin-web/js/seed-data.js</b>), displays the red offline pill, hides live-only controls such as "
        "<b>Reset Demo Data</b>, and cannot receive live registrations or orders from the Android app.",
        alert_box
    ))

    # 1. Live System & Artifact Reality Matrix
    story.append(P("1. CURRENT SYSTEM REALITY & ARTIFACT INVENTORY (VERIFIED 2026-12-05)", h1))
    inv_rows = [
        [P("<b>Layer / Resource</b>", cell_hdr), P("<b>Current Live Location / Endpoint</b>", cell_hdr), P("<b>Verified Status Right Now</b>", cell_hdr)],
        [P("Git Repository", cell_b), P("https://github.com/harish7273/KisanLinkAI.git (branch: main)", cell), P("Updated & pushed cleanly; working tree synced via commit history", cell)],
        [P("Admin Website (Frontend SPA)", cell_b), P("https://harish7273.github.io/KisanLinkAI/ (GitHub Pages CI)", cell), P("LIVE HTTP 200 (185,763 bytes); Chart.js, Verification Centre, EN/TA/HI i18n, Demo Reset modal deployed. Hard refresh (Ctrl+Shift+R) clears old browser cache.", cell)],
        [P("Unified Backend API (Render Cloud)", cell_b), P("https://kisanlinkai-backend.onrender.com (fallback: kisanai-cloud-api.onrender.com)", cell), P("OFFLINE (HTTP 404 Not Found). Pending Render Blueprint / Web Service deployment from render.yaml.", cell)],
        [P("Android App Binary", cell_b), P("D:\\Kisan AI app\\APP\\KisanAI.apk (Release ARM64-v8a)", cell), P("REBUILT: 98,649,557 bytes (~94.1 MB), SHA-256: A263EEB898E5DC35BDF2D97D93D2232C064A7C423465D99150C873CC568FCF0C", cell)],
        [P("Sample SQLite Database", cell_b), P("D:\\Kisan AI app\\APP\\kisan_backend\\kisanai_sample.db", cell), P("Seeded cleanly with 15 locations, 65 crops, 6 staff, 85 farmers, 85 buyers, 45 partners, 520 listings, 415 orders; 0 integrity errors.", cell)],
        [P("Pre-Change Backups", cell_b), P("D:\\Kisan AI app\\Backups\\kisanai_*_checkpoint_20261205*", cell), P("Git bundle + full workspace zip (76,244,623 bytes) preserved outside repo.", cell)],
    ]
    story.append(_tbl(inv_rows, [115, 200, 208]))
    story.append(Spacer(1, 8))

    # 2. Root Cause Breakdown: Why Changes Didn't Show on Website Initially & Current Offline Behavior
    story.append(P("2. ROOT CAUSE ANALYSIS: WHY WEBSITE CHANGES APPEARED MISSING & CURRENT GAP", h1))
    causes = [
        "<b>Cause A — Prior to Push (Resolved):</b> All edits existed only locally on disk until pushed via commit <i>3f04cc2</i>. Until that push completed, GitHub Pages continued serving the older November bundle (<i>?v=20261110-v5</i>).",
        "<b>Cause B — Browser Disk Cache:</b> Browsers that loaded <i>https://harish7273.github.io/KisanLinkAI/</i> previously can retain old cached HTML/CSS/JS until refreshed with <b>Ctrl+Shift+R</b> (cache-buster query tags bumped cleanly to <i>?v=20261205-v7</i>).",
        "<b>Cause C — Render Cloud API Returning HTTP 404 (OPEN BLOCKER FOR FULL APP-TO-WEB SYNC):</b> In <i>admin-web/js/data-store.js</i>, <i>syncWithBackend()</i> calls <i>https://kisanlinkai-backend.onrender.com/health</i>. Because Render currently returns 404, <i>isLiveConnected</i> becomes <i>false</i>, switching the top bar to red (<i>\"Live server unreachable — displaying local workspace cache\"</i>), falling back to static <i>seed-data.js</i> (same 85 farmers / Rs. 1,04,41,598 preview figures), and hiding server-dependent controls like <b>Reset Demo Data</b>.",
        "<b>Cause D — Minor KPI Text Clipping (Fixed Now):</b> Visual inspection of the live screenshot revealed 42px font on <i>.kpi-number</i> clipped 9-digit rupee totals (<i>Rs. 1,04,41,598</i>); replaced with responsive <i>clamp(22px, 2.1vw, 34px)</i> in <i>components.css</i>.",
    ]
    for c in causes:
        story.append(P(f"&bull; {c}", bullet))

    # 3. Current Architecture & Implemented Code Inventory
    story.append(P("3. CURRENT IMPLEMENTED ARCHITECTURE & CODEBASE CHANGES", h1))

    story.append(P("3.1 Backend & Shared Database (kisan_backend/)", h2))
    backend_items = [
        "<b>database.py:</b> Non-destructive ALTER TABLE migrations adding <i>phone_verified</i>, <i>is_active</i>, <i>application_ref</i>, <i>assigned_reviewer_id</i>, <i>assigned_reviewer_role</i>, <i>consent_given</i>, <i>correction_fields</i>, <i>state</i>, <i>block_taluk</i>, buyer <i>buyer_type_other</i> / <i>business_reg_no</i>, partner <i>vehicle_category</i> / <i>vehicle_type_other</i> / <i>vehicle_specs</i> / <i>permit_number</i> / <i>availability_hours</i>, and <i>verification_reviews</i> audit columns. Audit logs remain protected by SQLite <i>trg_prevent_audit_update</i> and <i>trg_prevent_audit_delete</i>.",
        "<b>auth.py &amp; main.py:</b> Enforces 9 lifecycle states (<i>DRAFT, OTP_PENDING, PHONE_VERIFIED, PENDING_VERIFICATION, UNDER_REVIEW, CORRECTION_REQUIRED/NEEDS_INFO, APPROVED, REJECTED, SUSPENDED</i>). Phone OTP verify updates <i>phone_verified=1</i> and <i>PHONE_VERIFIED</i> only (never auto-approves KYC). Mandatory custom descriptions validated for buyer <i>buyer_type='other'</i> and partner <i>vehicle_category='other'</i>.",
        "<b>Configurable 12 Vehicle Options (GET /api/v1/config/vehicle-options):</b> Serves localized EN/TA/HI labels + metadata (<i>default_capacity_kg</i>, <i>requires_dl/rc/insurance/permit</i>, <i>cold_chain_supported</i>, <i>requires_custom_description</i>) for: Motorcycle/Two-Wheeler, Three-Wheeler Cargo, Auto-Rickshaw, Mini Goods Carrier, Pickup Truck, Small/Medium/Heavy Commercial Trucks, Tractor with Trailer, Refrigerated/Reefer, Electric Cargo, and Other.",
        "<b>marketplace.py &amp; logistics_auctions.py:</b> Fixed broken SQL column reference in <i>GET /api/v1/deliveries/partners</i>; strictly rejects unapproved or suspended accounts (HTTP 403) on listing creation/edits, demands, checkouts, assignments, auction bids/buy-now, and pool joins.",
        "<b>Protected Demo Reset (POST /api/v1/admin/reset-demo):</b> Restricted to authenticated <i>founder</i> or <i>ops_manager</i> staff when <i>DEMO_OPEN=true</i> and <i>DATA_MODE=sample</i>. Returns 403 in real mode, 409 under concurrent execution (<i>_DEMO_RESET_LOCK</i>), preserves audit triggers, and logs <i>DEMO_DATA_RESET</i>.",
    ]
    for b in backend_items:
        story.append(P(f"&bull; {b}", bullet))

    story.append(P("3.2 Mobile Application (Flutter 3.x — lib/)", h2))
    mobile_items = [
        "<b>Role-Separated Onboarding:</b> Upgraded <i>farmer_register_screen.dart</i> (state, block/taluk, land unit, irrigation, GPS, patta doc, consent, review dialog), <i>buyer_registration_screen.dart</i> (8 buyer types + dynamic mandatory <i>Other</i> input, business reg no, monthly volume, consent, review modal), and created dedicated 4-step <i>lib/screens/delivery/delivery_register_screen.dart</i> linked from <i>delivery_login_screen.dart</i> with all 12 configurable vehicle options.",
        "<b>Pending Verification &amp; Correction Flow:</b> Created <i>lib/screens/verification_status_screen.dart</i> (<i>VerificationStatusScreen</i>, <i>PendingVerificationBanner</i>, <i>guardVerifiedAction</i>). Pending, correction-required, rejected, and suspended users log in to view <i>application_ref</i>, phone verification badge, reviewer notes, review timeline, OTP verification box, and interactive correction resubmission (<i>/api/v1/auth/resubmit-verification</i>). Operational actions across Farmer, Buyer, Auction, KisanPool, Cart Checkout, and Delivery screens block cleanly until <i>APPROVED</i>.",
        "<b>Complete Trilingual Localization (language_service.dart):</b> Expanded to <b>594 keys</b> in English, Tamil, and Hindi covering all <b>331</b> <i>tr()</i> usages across <i>lib/</i> with <b>0 missing keys</b>.",
    ]
    for m in mobile_items:
        story.append(P(f"&bull; {m}", bullet))

    story.append(P("3.3 Admin Operations Website (admin-web/)", h2))
    web_items = [
        "<b>Executive Overview Redesign (index.html &amp; components.css):</b> Real-data KPIs (Farmers, Buyers, Partners, Verifications, Active/Completed Orders, Settled GMV, Escrow), two live Chart.js charts (<i>#execOrderChart</i> &amp; <i>#execKycChart</i> computed directly from backend arrays), live pending Action Queue and Recent System Activity replacing static hardcoded alert boxes, plus persisted Light/Dark themes and Tamil/Devanagari non-clipping font rules.",
        "<b>Verification Centre (#/admin/field-kyc):</b> 7 status tabs (All, Pending, Under Review, Correction Required, Approved, Rejected, Suspended), filters (Role, District, Reviewer, Date range, Search), rich <i>openKycDrawer</i> (application ref, phone status, custom Other buyer/vehicle specs, watermarked SVG document preview, review history, reviewer assign, internal notes), and <i>#kycActionModal</i> with correction field checkboxes replacing native <i>prompt()</i>.",
        "<b>Safe Demo Reset &amp; Localization:</b> Replaced native <i>confirm()</i> with styled <i>#resetDemoModal</i> requiring confirmation checkbox + concurrency lock; expanded <i>admin-web/js/i18n.js</i> to <b>168 keys</b> across EN/TA/HI with <b>0 missing keys</b>.",
    ]
    for w in web_items:
        story.append(P(f"&bull; {w}", bullet))

    story.append(PageBreak())

    # 4. Staff Role & Verification RBAC Matrix
    story.append(P("4. CURRENT STAFF RBAC & VERIFICATION AUTHORITY MATRIX", h1))
    rbac_rows = [
        [P("<b>Staff Role</b>", cell_hdr), P("<b>Role Key</b>", cell_hdr), P("<b>Verification Permissions</b>", cell_hdr), P("<b>Module Scope &amp; Constraints</b>", cell_hdr)],
        [P("Head / Super Admin", cell_b), P("super_admin / founder", cell), P("Approve, Reject, Request Correction, Suspend, Assign Reviewer, Internal Notes across Farmer/Buyer/Partner", cell), P("Full console access + Demo Reset (locked out in Real Mode). Self-approval blocked server-side.", cell)],
        [P("Operations Manager", cell_b), P("ops_manager", cell), P("Approve, Reject, Correction, Suspend, Assign across Buyer &amp; Partner (Partner approval requires Support Call log)", cell), P("Fleet Dispatch, Orders, Disputes, Verification Centre (Buyer/Partner), Users, Demo Reset (demo only).", cell)],
        [P("Field Officer", cell_b), P("field_officer", cell), P("Approve, Reject, Request Correction, Under Review, Notes for Farmers only", cell), P("Verification Centre + Farm/Vehicle GIS Map. Cannot approve Buyers/Partners or view Treasury.", cell)],
        [P("Support Agent", cell_b), P("support_agent", cell), P("Log Delivery Partner Call Verification + Internal Notes (cannot finalize approval)", cell), P("Support Inbox &amp; SLA, Partner Calls, Order Lookup, Dispute Mediation.", cell)],
        [P("Quality / Agronomist", cell_b), P("quality_officer", cell), P("None on KYC", cell), P("AI Scanner HITL Oversight &amp; AGMARK Crop Grading Catalogue.", cell)],
        [P("Finance Officer", cell_b), P("finance_officer", cell), P("None on KYC", cell), P("Wallet &amp; Payouts Ledger (UTR release) &amp; Daily GST/Bank Reconciliation.", cell)],
    ]
    story.append(_tbl(rbac_rows, [95, 95, 165, 168]))
    story.append(Spacer(1, 10))

    # 5. Verified Post-Edit Test & Build Results
    story.append(P("5. VERIFIED TEST, SECURITY & BUILD EVIDENCE (MEASURED THIS SESSION)", h1))
    test_rows = [
        [P("<b>Verification Check</b>", cell_hdr), P("<b>Scope &amp; Execution Mode</b>", cell_hdr), P("<b>Exact Verified Result</b>", cell_hdr)],
        [P("Backend Phase 1-8 Unittests", cell_b), P("Isolated temp SQLite DB (test_phase*.py)", cell), P("62 / 62 PASSED (runs in ~1.8s)", cell)],
        [P("Unified App-to-Web E2E", cell_b), P("Isolated temp SQLite DB (test_unified_e2e.py)", cell), P("2 / 2 PASSED (Note: hits 429 rate limiter if run same-process right after Phase 8 brute-force test)", cell)],
        [P("Workflows, RBAC &amp; Demo Reset", cell_b), P("Isolated temp SQLite DB (test_workflows_and_reset.py)", cell), P("3 / 3 PASSED (12 vehicles, Other custom specs, 403 pending locks, RBAC matrix, reset locks)", cell)],
        [P("Phase 12 Security Attack Suite", cell_b), P("Isolated temp SQLite DB (scripts/phase12_master_attack_suite.py)", cell), P("6 / 6 ATTACKS BLOCKED (unverified listing/payout, forged JWT, tampered HMAC, duplicate photo dHash, audit trigger tamper, direct SETTLED bypass)", cell)],
        [P("Flutter Unit &amp; Widget Suites", cell_b), P("flutter test --no-pub across 7 test files", cell), P("57 / 57 PASSED (52 core + registration/i18n/vehicle + 5 AI scanner truth tests)", cell)],
        [P("Flutter Static Analysis", cell_b), P("flutter analyze --no-fatal-warnings --no-fatal-infos lib test", cell), P("PASSED (exit code 0; 0 compile errors)", cell)],
        [P("Admin Web Local Browser E2E", cell_b), P("Headless Chrome CDP against temp uvicorn + static server", cell), P("PASSED (0 JS errors, EN/TA/HI live switch, Chart.js canvases, Verification Centre Drawer, Demo Reset Modal)", cell)],
        [P("Live GitHub Pages Smoke Test", cell_b), P("Headless Chrome CDP on https://harish7273.github.io/KisanLinkAI/", cell), P("HTTP 200 loaded, Executive Overview + Chart.js + #resetDemoModal + 168 EN/TA/HI keys, 0 JS errors (API offline cache active)", cell)],
        [P("Security &amp; Hygiene Scans", cell_b), P("secret_scan.py, scan_emojis.py, build_index.py, kisan_backend.integrity", cell), P("0 leaked secrets (87 files), 0 emojis, valid 185,763B HTML, 0 DB integrity problems", cell)],
        [P("Android APK Build", cell_b), P("flutter build apk --release --target-platform android-arm64", cell), P("BUILT (150.6s) -> KisanAI.apk (98,649,557 bytes)", cell)],
    ]
    story.append(_tbl(test_rows, [120, 175, 228]))
    story.append(Spacer(1, 10))

    story.append(PageBreak())

    # Clean spacing fix before Page 4 section
    story.append(P("6. IMMEDIATE ACTION PLAN FOR GO-LIVE (NEXT SESSION / CHATGPT)", h1))
    next_items = [
        "<b>1. Deploy Cloud Backend on Render:</b> Open Render Dashboard -&gt; New Blueprint or Web Service -&gt; connect <i>https://github.com/harish7273/KisanLinkAI.git</i> (uses <i>render.yaml</i> with <i>uvicorn kisan_backend.main:app --host 0.0.0.0 --port $PORT</i>). Verify <i>GET /health</i> returns HTTP 200 JSON.",
        "<b>2. Verify Cloud Backend URL Alignment:</b> If Render assigns a service URL other than <i>https://kisanlinkai-backend.onrender.com</i>, update <i>getDefaultCloudUrl()</i> in <i>admin-web/js/data-store.js</i> and <i>hostedCloudApiUrl</i> in <i>lib/constants/api_config.dart</i>, rebuild <i>KisanAI.apk</i>, and push.",
        "<b>3. Verify End-to-End Mobile-to-Web Sync:</b> Register a Delivery Partner with custom <i>\"Other\"</i> vehicle on Android APK -&gt; verify record appears immediately in Admin Verification Centre -&gt; Approve as Operations Manager after Support Call log -&gt; confirm Android app refreshes from Pending to Dashboard.",
        "<b>4. Production Switch Checklist (Before Real Launch):</b> Set <i>DATA_MODE=real</i>, <i>DEMO_OPEN=false</i>, configure real DLT SMS gateway env vars (<i>SMS_PROVIDER, SMS_API_KEY</i>), attach persistent PostgreSQL disk/URL (so Render ephemeral container restarts never wipe real users), and set strong unique <i>JWT_SECRET</i> / <i>HMAC_SECRET</i> / <i>FOUNDER_PHONE</i> in Render Environment Variables.",
    ]
    for n in next_items:
        story.append(P(f"&bull; {n}", bullet))

    story.append(Spacer(1, 8))
    story.append(P("7. UPDATED ENTRYPOINT FILE MAP & COMMANDS FOR CHATGPT", h1))
    map_rows = [
        [P("<b>Component</b>", cell_hdr), P("<b>Authoritative File(s)</b>", cell_hdr), P("<b>Role in Unified KisanAI System</b>", cell_hdr)],
        [P("Backend Auth &amp; Vehicles", cell_b), P("kisan_backend/auth.py", cell), P("JWT, PBKDF2, TOTP 2FA, VEHICLE_OPTIONS (12 types), /register, /resubmit-verification", cell)],
        [P("Backend Core &amp; RBAC", cell_b), P("kisan_backend/main.py, kyc.py", cell), P("/kyc/queue, /kyc/{id}/review, /staff/role-matrix, /admin/overview, /admin/reset-demo", cell)],
        [P("Backend Orders &amp; Escrow", cell_b), P("kisan_backend/marketplace.py, logistics_auctions.py, state_machine.py", cell), P("Listings, Demands, Checkout, Partner Assignment, 11-state Handover OTP, Auctions, Pools", cell)],
        [P("Admin Web SPA", cell_b), P("admin-web/index.html, css/components.css, js/i18n.js, role-store.js, data-store.js", cell), P("Executive Charts, Verification Centre Drawer, Modal workflows, EN/TA/HI (168 keys), Real-Mode Lock", cell)],
        [P("Mobile Auth &amp; Sync", cell_b), P("lib/services/kisan_api_service.dart, offline_explore_store.dart, language_service.dart", cell), P("REST client, offline explore fallback, EN/TA/HI translations (594 keys / 0 missing)", cell)],
        [P("Mobile Onboarding &amp; Guard", cell_b), P("lib/screens/verification_status_screen.dart, farmer_register_screen.dart, buyer_registration_screen.dart, delivery/delivery_register_screen.dart", cell), P("Role-separated registrations, custom Other inputs, Pending/Correction hub &amp; UI action guards", cell)],
    ]
    story.append(_tbl(map_rows, [110, 195, 218]))

    doc.build(story, canvasmaker=StatusReportCanvas)
    print(f"PDF generated cleanly: {output_path} ({os.path.getsize(output_path)} bytes)")


if __name__ == "__main__":
    build_current_status_pdf(r"d:\Kisan AI app\APP\KisanAI_Current_Status_Handover_Report.pdf")
