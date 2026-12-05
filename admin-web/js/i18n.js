/**
 * KisanAI Enterprise Admin — Internationalization (i18n) Engine
 * Full trilingual translation dictionary for English, Tamil, and Hindi.
 * ZERO EMOJI POLICY.
 */

const KISAN_TRANSLATIONS = {
  en: {
    app_title: "KisanAI HQ",
    app_subtitle: "Enterprise Operations Deck",
    viewing_as: "Viewing as:",
    switch_role: "Switch Active Role",
    search_placeholder: "Search farmers, buyers, orders, vehicles, application refs (Ctrl+K)...",
    notifications: "Notifications",
    theme_light: "Light Mode",
    theme_dark: "Dark Mode",
    refresh_data: "Refresh Data",
    sign_out: "Sign Out",
    role_switcher_locked: "Production Lock Active",
    access_denied_title: "Access Restricted",
    access_denied_desc: "Your active role does not have authorization to view this module.",
    back_to_workspace: "Return to My Workspace",
    loading_data: "Synchronizing live operations data...",
    no_records_found: "No matching records found for the current filters.",
    backend_offline_banner: "Live server unreachable — displaying local workspace cache.",
    live_mode_badge: "Live Mode",
    sample_mode_badge: "Demo / Sample Mode",

    // Sidebar Navigation
    nav_executive: "Executive Overview",
    nav_fleet: "Live Fleet & Dispatch",
    nav_verification_centre: "Verification Centre",
    nav_users: "Users & Staff Directory",
    nav_orders: "Orders & Lifecycle",
    nav_disputes: "Disputes & Mediation",
    nav_support: "Support Inbox & SLA",
    nav_finance: "Treasury & Finance",
    nav_quality: "Quality Oversight",
    nav_audit: "Immutable Audit Log",
    nav_settings: "Platform Controls",
    nav_catalogue: "Crop & Grading Rules",
    nav_field_map: "Farm & Vehicle Map",
    nav_reconciliation: "Reconciliation & GST",
    nav_partner_calls: "Partner Call Verification",
    nav_buyer_partner_kyc: "Buyer & Partner Approvals",
    nav_profile: "Staff Profile",

    // Status Badges
    status_draft: "Draft",
    status_otp_pending: "OTP Pending",
    status_phone_verified: "Phone Verified",
    status_pending: "Pending Verification",
    status_pending_verification: "Pending Verification",
    status_under_review: "Under Review",
    status_in_review: "Under Review",
    status_correction_required: "Correction Required",
    status_approved: "Approved",
    status_rejected: "Rejected",
    status_suspended: "Suspended",
    status_delivered: "Delivered",
    status_settled: "Settled",
    status_transit: "In Transit",
    status_open: "Open",
    status_resolved: "Resolved",
    status_posted: "Posted",
    status_accepted: "Accepted",
    status_assigned: "Partner Assigned",

    // Staff Roles
    role_super_admin: "Head / Super Admin",
    role_ops_manager: "Operations Manager",
    role_support_agent: "Support Agent",
    role_quality_officer: "Quality / Agronomist",
    role_finance_officer: "Finance Officer",
    role_field_officer: "Field Officer",

    // User Roles
    user_role_farmer: "Farmer",
    user_role_buyer: "Buyer",
    user_role_partner: "Delivery Partner",
    user_role_all: "All Roles",

    // Overview & Sections
    gmv_title: "Settled GMV (Zero Commission)",
    active_fleet_title: "Active Logistics Fleet",
    cv_pass_title: "AI Quality Pass Rate",
    pending_kyc_title: "Pending Verifications",
    active_orders_title: "Active Orders",
    completed_orders_title: "Completed Orders",
    escrow_held_title: "Escrow Held Amount",
    reefer_active_title: "Cold Chain Active",
    sla_compliance_title: "Support SLA On-Time",
    pending_payouts_title: "Pending Payout Amount",
    total_farmers_title: "Registered Farmers",
    total_buyers_title: "Registered Buyers",
    total_partners_title: "Delivery Partners",
    audit_chain_title: "Immutable Audit Log",
    platform_controls_title: "Platform Governance Controls",
    crop_rules_title: "AGMARK Crop & Grading Rules",
    reconciliation_title: "Daily GST & Bank Reconciliation",
    farm_map_title: "Geospatial Land & Fleet Map",
    profile_title: "Staff Account & Profile",
    chart_order_lifecycle: "Order Lifecycle Distribution",
    chart_verification_pipeline: "User & Verification Pipeline",
    pending_action_queue: "Pending Action Queue",
    recent_system_activity: "Recent System Activity",
    quick_actions: "Quick Operational Actions",
    revenue_settlement_summary: "Escrow & Settlement Summary",

    // Verification Centre
    verification_centre_title: "Verification & KYC Review Centre",
    verification_centre_desc: "Inspect submitted farm deeds, business registrations, vehicle compliance, and manage account approvals.",
    tab_all: "All Applications",
    tab_pending: "Pending",
    tab_under_review: "Under Review",
    tab_correction: "Correction Required",
    tab_approved: "Approved",
    tab_rejected: "Rejected",
    tab_suspended: "Suspended",
    filter_role: "Role",
    filter_district: "District",
    filter_reviewer: "Assigned Reviewer",
    filter_date_from: "From Date",
    filter_date_to: "To Date",
    filter_clear: "Clear Filters",
    col_applicant: "Applicant & Ref",
    col_role: "Role",
    col_location: "District / State",
    col_phone_status: "Phone Verified",
    col_kyc_status: "Verification Status",
    col_assigned: "Reviewer",
    col_submitted: "Submitted",
    col_actions: "Actions",
    drawer_dossier_title: "Applicant Verification Dossier",
    app_ref_label: "Application Ref",
    submitted_profile_details: "Submitted Profile & Assets",
    documents_preview_title: "Submitted Documents (Watermarked)",
    review_history_title: "Verification Timeline & Internal Notes",
    correction_fields_label: "Fields Requiring Correction",
    reviewer_notes_label: "Reviewer Reason / Note",
    assign_reviewer_label: "Assign Reviewer",
    no_documents_uploaded: "No uploaded documents attached to this dossier.",
    no_review_history: "No prior verification actions recorded.",
    role_gate_notice: "Your staff role permissions apply strictly to authorized applicant roles.",
    support_call_required_notice: "Delivery Partners require a completed Support Call verification log before Operations approval.",

    // Buttons & Modals
    action_review: "Inspect Dossier",
    action_approve: "Approve Application",
    action_reject: "Reject Application",
    action_request_correction: "Request Correction",
    action_mark_under_review: "Mark Under Review",
    action_suspend: "Suspend Account",
    action_activate: "Reactivate Account",
    action_assign: "Assign",
    action_add_note: "Save Internal Note",
    action_log_call: "Log Verification Call",
    action_reassign: "Reassign",
    action_track: "Track Live",
    action_export: "Export CSV",
    action_release: "Release Payout",
    action_audit: "Audit Trail",
    action_inspect: "Inspect",
    action_open_chat: "Open Chat",
    action_verify_grade: "Verify Grade",
    cancel: "Cancel",
    confirm: "Confirm",
    close: "Close",
    submit: "Submit",

    // Confirmation & Demo Reset
    confirm_approve_title: "Confirm Account Approval",
    confirm_approve_desc: "Approving activates full marketplace, bidding, listing, or delivery access immediately.",
    confirm_reject_title: "Reject Verification Application",
    confirm_reject_reason_required: "Please enter a clear rejection reason before rejecting this application.",
    confirm_correction_reason_required: "Please specify what details must be corrected by the applicant.",
    reset_demo_title: "Reset Demo Dataset",
    reset_demo_btn: "Reset Demo Data",
    reset_demo_badge: "DEMO ENVIRONMENT ONLY",
    reset_demo_warning: "This resets the KisanAI sample database to the canonical demo dataset (farmers, buyers, delivery partners across verification states, orders, and ledger balances). Real production mode is strictly locked against reset.",
    reset_demo_confirm_checkbox: "I understand this restores canonical sample data for the current demo environment.",
    reset_demo_in_progress: "Resetting sample database and synchronizing dashboard...",
    reset_demo_success: "Demo dataset restored successfully.",
    reset_demo_blocked_real: "Reset blocked: system is running in Production / Real Data Mode.",

    // Login Card
    login_title: "KisanAI Operations Command",
    login_subtitle: "Sign in with authorized staff credentials to manage verification queues, logistics, treasury, and compliance.",
    login_phone_label: "Staff Mobile / Identifier",
    login_password_label: "Password",
    login_totp_label: "2FA Code (Founder Only)",
    login_submit_btn: "Sign In to Operations Desk",
    login_demo_btn: "Enter Demo Operations Workspace",
    login_demo_hint: "Authorized demo session for Founder, Operations, Support, Quality, Finance, or Field Officer workflows."
  },

  ta: {
    app_title: "கிசான் AI தலைமையகம்",
    app_subtitle: "நிறுவன செயல்பாட்டு தளம்",
    viewing_as: "செயல்பாட்டுப் பங்கு:",
    switch_role: "பங்கை மாற்று",
    search_placeholder: "விவசாயிகள், வாங்குபவர்கள், ஆர்டர்கள், வாகனங்கள், விண்ணப்ப எண் தேடுக (Ctrl+K)...",
    notifications: "அறிவிப்புகள்",
    theme_light: "பகல் தோற்றம்",
    theme_dark: "இரவு தோற்றம்",
    refresh_data: "தரவைப் புதுப்பி",
    sign_out: "வெளியேறு",
    role_switcher_locked: "நேரடி உற்பத்திப் பூட்டு செயலில்",
    access_denied_title: "அணுகல் மறுக்கப்பட்டது",
    access_denied_desc: "இந்தப் பகுதியைப் பார்க்க உங்கள் பங்கிற்கு அனுமதி இல்லை.",
    back_to_workspace: "எனது பணியிடத்திற்குத் திரும்பு",
    loading_data: "நேரடி செயல்பாட்டுத் தரவு ஒத்திசைக்கப்படுகிறது...",
    no_records_found: "தேர்ந்தெடுத்த வடிகட்டிகளுக்குப் பொருந்தும் பதிவுகள் இல்லை.",
    backend_offline_banner: "சர்வர் இணைப்பு இல்லை — உள்ளூர் மாதிரி தரவு காட்டப்படுகிறது.",
    live_mode_badge: "நேரடி முறை",
    sample_mode_badge: "டெமோ / மாதிரி முறை",

    // Sidebar Navigation
    nav_executive: "தலைமை சுருக்கம்",
    nav_fleet: "நேரடி வாகனப் போக்குவரத்து",
    nav_verification_centre: "சரிபார்ப்பு மையம்",
    nav_users: "பயனர்கள் & பணியாளர்கள்",
    nav_orders: "ஆர்டர்கள் & நிலை",
    nav_disputes: "சர்ச்சைகள் & தீர்வு",
    nav_support: "ஆதரவு மையம் & SLA",
    nav_finance: "நிதி & பணப்பரிவர்த்தனை",
    nav_quality: "தரக்கட்டுப்பாட்டு ஆய்வு",
    nav_audit: "மாற்ற முடியாத தணிக்கைப் பதிவு",
    nav_settings: "தளக் கட்டுப்பாடுகள்",
    nav_catalogue: "பயிர் & தர விதிகள்",
    nav_field_map: "பண்ணை & வாகன வரைபடம்",
    nav_reconciliation: "GST & வங்கிச் சமன்பாடு",
    nav_partner_calls: "ஓட்டுநர் அழைப்பு சரிபார்ப்பு",
    nav_buyer_partner_kyc: "வாங்குபவர் & ஓட்டுநர் அனுமதி",
    nav_profile: "பணியாளர் சுயவிவரம்",

    // Status Badges
    status_draft: "வரைவு",
    status_otp_pending: "OTP நிலுவையில்",
    status_phone_verified: "கைபேசி சரிபார்க்கப்பட்டது",
    status_pending: "சரிபார்ப்பு நிலுவையில்",
    status_pending_verification: "சரிபார்ப்பு நிலுவையில்",
    status_under_review: "ஆய்வில் உள்ளது",
    status_in_review: "ஆய்வில் உள்ளது",
    status_correction_required: "திருத்தம் தேவை",
    status_approved: "அங்கீகரிக்கப்பட்டது",
    status_rejected: "நிராகரிக்கப்பட்டது",
    status_suspended: "தற்காலிக நிறுத்தம்",
    status_delivered: "வழங்கப்பட்டது",
    status_settled: "தீர்வு செய்யப்பட்டது",
    status_transit: "வழியில் உள்ளது",
    status_open: "திறந்துள்ளது",
    status_resolved: "தீர்க்கப்பட்டது",
    status_posted: "பதிவிடப்பட்டது",
    status_accepted: "ஏற்கப்பட்டது",
    status_assigned: "வாகனம் ஒதுக்கப்பட்டது",

    // Staff Roles
    role_super_admin: "தலைவர் / முதன்மை நிர்வாகி",
    role_ops_manager: "செயல்பாட்டு மேலாளர்",
    role_support_agent: "ஆதரவு அதிகாரி",
    role_quality_officer: "தரக்கட்டுப்பாடு / வேளாண் அதிகாரி",
    role_finance_officer: "நிதி அதிகாரி",
    role_field_officer: "கள சரிபார்ப்பு அதிகாரி",

    // User Roles
    user_role_farmer: "விவசாயி",
    user_role_buyer: "வாங்குபவர்",
    user_role_partner: "விநியோக கூட்டாளர்",
    user_role_all: "அனைத்துப் பங்குகளும்",

    // Overview & Sections
    gmv_title: "மொத்த விற்பனை (0% கமிஷன்)",
    active_fleet_title: "இயங்கும் வாகனங்கள்",
    cv_pass_title: "AI தர தேர்ச்சி விகிதம்",
    pending_kyc_title: "நிலுவையிலுள்ள சரிபார்ப்புகள்",
    active_orders_title: "செயலில் உள்ள ஆர்டர்கள்",
    completed_orders_title: "முடிந்த ஆர்டர்கள்",
    escrow_held_title: "பாதுகாப்புக் கணக்குத் தொகை",
    reefer_active_title: "குளிர்பதன வாகனங்கள்",
    sla_compliance_title: "SLA நேரப் பொருத்தம்",
    pending_payouts_title: "நிலுவையிலுள்ள தொகை",
    total_farmers_title: "பதிவு செய்த விவசாயிகள்",
    total_buyers_title: "பதிவு செய்த வாங்குபவர்கள்",
    total_partners_title: "விநியோக கூட்டாளர்கள்",
    audit_chain_title: "மாற்ற முடியாத தணிக்கைப் பதிவு",
    platform_controls_title: "தள ஆளுகைக் கட்டுப்பாடுகள்",
    crop_rules_title: "AGMARK பயிர் & தர விதிகள்",
    reconciliation_title: "தினசரி GST & வங்கிச் சமன்பாடு",
    farm_map_title: "நிலம் & வாகன வரைபடம்",
    profile_title: "பணியாளர் கணக்கு & சுயவிவரம்",
    chart_order_lifecycle: "ஆர்டர் நிலைப் பகிர்வு",
    chart_verification_pipeline: "பயனர் & சரிபார்ப்பு நிலை",
    pending_action_queue: "உடனடி நடவடிக்கை வரிசை",
    recent_system_activity: "சமீபத்திய கணினி செயல்பாடுகள்",
    quick_actions: "விரைவுச் செயல்கள்",
    revenue_settlement_summary: "பாதுகாப்புக் கணக்கு & தீர்வு சுருக்கம்",

    // Verification Centre
    verification_centre_title: "சரிபார்ப்பு & KYC ஆய்வு மையம்",
    verification_centre_desc: "பண்ணை ஆவணங்கள், வணிகப் பதிவுகள், வாகன இணக்கம் ஆகியவற்றை ஆய்வு செய்து கணக்குகளுக்கு அனுமதி அளிக்கவும்.",
    tab_all: "அனைத்து விண்ணப்பங்கள்",
    tab_pending: "நிலுவையில்",
    tab_under_review: "ஆய்வில்",
    tab_correction: "திருத்தம் தேவை",
    tab_approved: "அங்கீகரிக்கப்பட்டது",
    tab_rejected: "நிராகரிக்கப்பட்டது",
    tab_suspended: "நிறுத்தப்பட்டது",
    filter_role: "பங்கு",
    filter_district: "மாவட்டம்",
    filter_reviewer: "ஒதுக்கப்பட்ட அதிகாரி",
    filter_date_from: "தொடக்கத் தேதி",
    filter_date_to: "இறுதித் தேதி",
    filter_clear: "வடிகட்டியை அழி",
    col_applicant: "விண்ணப்பதாரர் & எண்",
    col_role: "பங்கு",
    col_location: "மாவட்டம் / மாநிலம்",
    col_phone_status: "கைபேசி சரிபார்ப்பு",
    col_kyc_status: "சரிபார்ப்பு நிலை",
    col_assigned: "அதிகாரி",
    col_submitted: "சமர்ப்பித்த நாள்",
    col_actions: "செயல்கள்",
    drawer_dossier_title: "விண்ணப்பதாரர் சரிபார்ப்பு கோப்பு",
    app_ref_label: "விண்ணப்ப எண்",
    submitted_profile_details: "சமர்ப்பித்த சுயவிவரம் & சொத்து விவரம்",
    documents_preview_title: "சமர்ப்பித்த ஆவணங்கள் (நீர்க்குறியிடப்பட்டது)",
    review_history_title: "சரிபார்ப்பு வரலாறு & உள் குறிப்புகள்",
    correction_fields_label: "திருத்த வேண்டிய புலங்கள்",
    reviewer_notes_label: "அதிகாரி காரணம் / குறிப்பு",
    assign_reviewer_label: "அதிகாரியை ஒதுக்கு",
    no_documents_uploaded: "இந்த விண்ணப்பத்துடன் ஆவணங்கள் இணைக்கப்படவில்லை.",
    no_review_history: "முந்தைய சரிபார்ப்பு நடவடிக்கைகள் எதுவும் இல்லை.",
    role_gate_notice: "உங்கள் பணியாளர் பங்கு அனுமதி பெற்ற விண்ணப்பப் பங்குகளுக்கு மட்டுமே பொருந்தும்.",
    support_call_required_notice: "செயல்பாட்டு அனுமதிக்கு முன் விநியோக கூட்டாளர்களுக்கு ஆதரவு அழைப்பு சரிபார்ப்பு பதிவு தேவை.",

    // Buttons & Modals
    action_review: "கோப்பை ஆய்வு செய்",
    action_approve: "விண்ணப்பத்தை அங்கீகரி",
    action_reject: "விண்ணப்பத்தை நிராகரி",
    action_request_correction: "திருத்தம் கோரு",
    action_mark_under_review: "ஆய்வில் எனக் குறி",
    action_suspend: "கணக்கை நிறுத்து",
    action_activate: "கணக்கை இயக்கு",
    action_assign: "ஒதுக்கு",
    action_add_note: "உள் குறிப்பைச் சேமி",
    action_log_call: "அழைப்பு சரிபார்ப்பைப் பதிவிடு",
    action_reassign: "மறுஒதுக்கீடு",
    action_track: "நேரலை கண்காணி",
    action_export: "CSV ஏற்றுமதி",
    action_release: "தொகை விடுவி",
    action_audit: "தணிக்கை பதிவு",
    action_inspect: "ஆய்வு செய்",
    action_open_chat: "அரட்டை திற",
    action_verify_grade: "தரம் உறுதி செய்",
    cancel: "ரத்து செய்",
    confirm: "உறுதி செய்",
    close: "மூடு",
    submit: "சமர்ப்பி",

    // Confirmation & Demo Reset
    confirm_approve_title: "கணக்கு அங்கீகாரத்தை உறுதி செய்க",
    confirm_approve_desc: "அங்கீகரிப்பதன் மூலம் சந்தை, ஏலம் மற்றும் விநியோக அணுகல் உடனடியாகத் திறக்கப்படும்.",
    confirm_reject_title: "விண்ணப்பத்தை நிராகரி",
    confirm_reject_reason_required: "நிராகரிக்கும் முன் தெளிவான காரணத்தை உள்ளிடவும்.",
    confirm_correction_reason_required: "விண்ணப்பதாரர் திருத்த வேண்டிய விவரங்களைக் குறிப்பிடவும்.",
    reset_demo_title: "டெமோ தரவை மீட்டமை",
    reset_demo_btn: "டெமோ தரவை மீட்டமை",
    reset_demo_badge: "டெமோ சூழல் மட்டும்",
    reset_demo_warning: "இது கிசான் AI மாதிரி தரவுத்தளத்தை நிலையான டெமோ நிலைக்கு மீட்டமைக்கும். நேரடி உற்பத்தி முறையில் இந்தச் செயல் பூட்டப்பட்டுள்ளது.",
    reset_demo_confirm_checkbox: "தற்போதைய டெமோ சூழலுக்கான மாதிரித் தரவு மீட்டமைக்கப்படும் என்பதை நான் புரிந்துகொள்கிறேன்.",
    reset_demo_in_progress: "மாதிரித் தரவு மீட்டமைக்கப்பட்டு ஒத்திசைக்கப்படுகிறது...",
    reset_demo_success: "டெமோ தரவு வெற்றிகரமாக மீட்டமைக்கப்பட்டது.",
    reset_demo_blocked_real: "மீட்டமைப்பு தடுக்கப்பட்டது: கணினி நேரடி உற்பத்தி முறையில் உள்ளது.",

    // Login Card
    login_title: "கிசான் AI செயல்பாட்டு மையம்",
    login_subtitle: "சரிபார்ப்பு வரிசைகள், போக்குவரத்து, நிதி மற்றும் இணக்கத்தை நிர்வகிக்க அங்கீகரிக்கப்பட்ட பணியாளர் கணக்கில் உள்நுழையவும்.",
    login_phone_label: "பணியாளர் எண் / அடையாளம்",
    login_password_label: "கடவுச்சொல்",
    login_totp_label: "2FA குறியீடு (நிறுவனர் மட்டும்)",
    login_submit_btn: "செயல்பாட்டு மையத்தில் உள்நுழை",
    login_demo_btn: "டெமோ பணியிடத்தில் நுழை",
    login_demo_hint: "நிறுவனர், செயல்பாடு, ஆதரவு, தரம், நிதி மற்றும் கள அதிகாரி பணிப்பாய்வுகளுக்கான டெமோ அமர்வு."
  },

  hi: {
    app_title: "किसान AI मुख्यालय",
    app_subtitle: "एंटरप्राइज संचालन केंद्र",
    viewing_as: "सक्रिय भूमिका:",
    switch_role: "भूमिका बदलें",
    search_placeholder: "किसान, खरीदार, ऑर्डर, वाहन, आवेदन संदर्भ खोजें (Ctrl+K)...",
    notifications: "सूचनाएं",
    theme_light: "लाइट मोड",
    theme_dark: "डार्क मोड",
    refresh_data: "डेटा रीफ्रेश करें",
    sign_out: "लॉग आउट",
    role_switcher_locked: "प्रोडक्शन लॉक सक्रिय",
    access_denied_title: "पहुंच प्रतिबंधित",
    access_denied_desc: "आपकी सक्रिय भूमिका को इस मॉड्यूल को देखने की अनुमति नहीं है।",
    back_to_workspace: "मेरे कार्यक्षेत्र पर लौटें",
    loading_data: "लाइव संचालन डेटा सिंक हो रहा है...",
    no_records_found: "वर्तमान फ़िल्टर के लिए कोई रिकॉर्ड नहीं मिला।",
    backend_offline_banner: "लाइव सर्वर अनुपलब्ध — स्थानीय कार्यक्षेत्र कैश दिखाया जा रहा है।",
    live_mode_badge: "लाइव मोड",
    sample_mode_badge: "डेमो / सैंपल मोड",

    // Sidebar Navigation
    nav_executive: "कार्यकारी सारांश",
    nav_fleet: "लाइव फ्लीट और डिस्पैच",
    nav_verification_centre: "सत्यापन केंद्र",
    nav_users: "उपयोगकर्ता और कर्मचारी",
    nav_orders: "ऑर्डर और जीवनचक्र",
    nav_disputes: "विवाद और समाधान",
    nav_support: "सहायता इनबॉक्स और SLA",
    nav_finance: "कोषागार और वित्त",
    nav_quality: "गुणवत्ता निगरानी",
    nav_audit: "अपरिवर्तनीय ऑडिट लॉग",
    nav_settings: "प्लेटफ़ॉर्म नियंत्रण",
    nav_catalogue: "फसल और ग्रेडिंग नियम",
    nav_field_map: "फार्म और वाहन मानचित्र",
    nav_reconciliation: "बैंक और GST मिलान",
    nav_partner_calls: "पार्टनर कॉल सत्यापन",
    nav_buyer_partner_kyc: "खरीदार और पार्टनर स्वीकृति",
    nav_profile: "कर्मचारी प्रोफ़ाइल",

    // Status Badges
    status_draft: "ड्राफ्ट",
    status_otp_pending: "OTP लंबित",
    status_phone_verified: "फ़ोन सत्यापित",
    status_pending: "सत्यापन लंबित",
    status_pending_verification: "सत्यापन लंबित",
    status_under_review: "समीक्षाधीन",
    status_in_review: "समीक्षाधीन",
    status_correction_required: "सुधार आवश्यक",
    status_approved: "स्वीकृत",
    status_rejected: "अस्वीकृत",
    status_suspended: "निलंबित",
    status_delivered: "वितरित",
    status_settled: "निपटान पूर्ण",
    status_transit: "रास्ते में",
    status_open: "खुला",
    status_resolved: "हल किया गया",
    status_posted: "पोस्ट किया गया",
    status_accepted: "स्वीकार किया गया",
    status_assigned: "पार्टनर आवंटित",

    // Staff Roles
    role_super_admin: "प्रमुख / सुपर एडमिन",
    role_ops_manager: "परिचालन प्रबंधक",
    role_support_agent: "सहायता एजेंट",
    role_quality_officer: "गुणवत्ता / कृषि विशेषज्ञ",
    role_finance_officer: "वित्त अधिकारी",
    role_field_officer: "क्षेत्रीय सत्यापन अधिकारी",

    // User Roles
    user_role_farmer: "किसान",
    user_role_buyer: "खरीदार",
    user_role_partner: "डिलीवरी पार्टनर",
    user_role_all: "सभी भूमिकाएं",

    // Overview & Sections
    gmv_title: "कुल सकल बिक्री (शून्य कमीशन)",
    active_fleet_title: "सक्रिय वाहन बेड़ा",
    cv_pass_title: "AI गुणवत्ता पास दर",
    pending_kyc_title: "लंबित सत्यापन",
    active_orders_title: "सक्रिय ऑर्डर",
    completed_orders_title: "पूर्ण ऑर्डर",
    escrow_held_title: "एस्क्रो सुरक्षित राशि",
    reefer_active_title: "कोल्ड चेन सक्रिय",
    sla_compliance_title: "SLA समय अनुपालन",
    pending_payouts_title: "लंबित भुगतान राशि",
    total_farmers_title: "पंजीकृत किसान",
    total_buyers_title: "पंजीकृत खरीदार",
    total_partners_title: "डिलीवरी पार्टनर",
    audit_chain_title: "अपरिवर्तनीय ऑडिट लॉग",
    platform_controls_title: "प्लेटफ़ॉर्म शासन नियंत्रण",
    crop_rules_title: "AGMARK फसल और ग्रेडिंग नियम",
    reconciliation_title: "दैनिक GST और बैंक मिलान",
    farm_map_title: "भूमि और वाहन मानचित्र",
    profile_title: "कर्मचारी खाता और प्रोफ़ाइल",
    chart_order_lifecycle: "ऑर्डर जीवनचक्र वितरण",
    chart_verification_pipeline: "उपयोगकर्ता और सत्यापन पाइपलाइन",
    pending_action_queue: "लंबित कार्रवाई कतार",
    recent_system_activity: "हाल की सिस्टम गतिविधि",
    quick_actions: "त्वरित संचालन कार्रवाइयां",
    revenue_settlement_summary: "एस्क्रो और निपटान सारांश",

    // Verification Centre
    verification_centre_title: "सत्यापन एवं KYC समीक्षा केंद्र",
    verification_centre_desc: "जमा किए गए भूमि दस्तावेज़, व्यवसाय पंजीकरण, वाहन अनुपालन की जांच करें और खाता स्वीकृति प्रबंधित करें।",
    tab_all: "सभी आवेदन",
    tab_pending: "लंबित",
    tab_under_review: "समीक्षाधीन",
    tab_correction: "सुधार आवश्यक",
    tab_approved: "स्वीकृत",
    tab_rejected: "अस्वीकृत",
    tab_suspended: "निलंबित",
    filter_role: "भूमिका",
    filter_district: "जिला",
    filter_reviewer: "नियुक्त समीक्षक",
    filter_date_from: "प्रारंभ तिथि",
    filter_date_to: "अंतिम तिथि",
    filter_clear: "फ़िल्टर हटाएं",
    col_applicant: "आवेदक और संदर्भ",
    col_role: "भूमिका",
    col_location: "जिला / राज्य",
    col_phone_status: "फ़ोन सत्यापन",
    col_kyc_status: "सत्यापन स्थिति",
    col_assigned: "समीक्षक",
    col_submitted: "सबमिट तिथि",
    col_actions: "कार्रवाई",
    drawer_dossier_title: "आवेदक सत्यापन डोजियर",
    app_ref_label: "आवेदन संदर्भ",
    submitted_profile_details: "सबमिट प्रोफ़ाइल और संपत्ति विवरण",
    documents_preview_title: "अपलोड किए गए दस्तावेज़ (वॉटरमार्क युक्त)",
    review_history_title: "सत्यापन इतिहास और आंतरिक नोट्स",
    correction_fields_label: "सुधार हेतु चिह्नित फ़ील्ड",
    reviewer_notes_label: "समीक्षक कारण / नोट",
    assign_reviewer_label: "समीक्षक सौंपें",
    no_documents_uploaded: "इस डोजियर के साथ कोई दस्तावेज़ संलग्न नहीं है।",
    no_review_history: "कोई पूर्व सत्यापन कार्रवाई दर्ज नहीं है।",
    role_gate_notice: "आपकी स्टाफ़ अनुमतियां केवल अधिकृत आवेदक भूमिकाओं पर लागू होती हैं।",
    support_call_required_notice: "परिचालन स्वीकृति से पहले डिलीवरी पार्टनर का सहायता कॉल सत्यापन लॉग आवश्यक है।",

    // Buttons & Modals
    action_review: "डोजियर जांचें",
    action_approve: "आवेदन स्वीकृत करें",
    action_reject: "आवेदन अस्वीकृत करें",
    action_request_correction: "सुधार मांगें",
    action_mark_under_review: "समीक्षाधीन चिह्नित करें",
    action_suspend: "खाता निलंबित करें",
    action_activate: "खाता सक्रिय करें",
    action_assign: "सौंपें",
    action_add_note: "आंतरिक नोट सहेजें",
    action_log_call: "सत्यापन कॉल दर्ज करें",
    action_reassign: "पुनः आवंटित करें",
    action_track: "लाइव ट्रैक करें",
    action_export: "CSV निर्यात",
    action_release: "भुगतान जारी करें",
    action_audit: "ऑडिट लॉग",
    action_inspect: "निरीक्षण करें",
    action_open_chat: "चैट खोलें",
    action_verify_grade: "ग्रेड सत्यापित करें",
    cancel: "रद्द करें",
    confirm: "पुष्टि करें",
    close: "बंद करें",
    submit: "सबमिट करें",

    // Confirmation & Demo Reset
    confirm_approve_title: "खाता स्वीकृति की पुष्टि करें",
    confirm_approve_desc: "स्वीकृति से मार्केटप्लेस, बोली, लिस्टिंग और डिलीवरी एक्सेस तुरंत सक्रिय हो जाता है।",
    confirm_reject_title: "सत्यापन आवेदन अस्वीकृत करें",
    confirm_reject_reason_required: "अस्वीकृत करने से पहले कृपया स्पष्ट कारण दर्ज करें।",
    confirm_correction_reason_required: "कृपया बताएं कि आवेदक को कौन सा विवरण सुधारना है।",
    reset_demo_title: "डेमो डेटासेट रीसेट करें",
    reset_demo_btn: "डेमो डेटा रीसेट करें",
    reset_demo_badge: "केवल डेमो वातावरण",
    reset_demo_warning: "यह किसान AI सैंपल डेटाबेस को मानक डेमो डेटासेट पर रीसेट करता है। वास्तविक प्रोडक्शन मोड में यह कार्रवाई पूरी तरह लॉक रहती है।",
    reset_demo_confirm_checkbox: "मैं समझता हूं कि यह वर्तमान डेमो वातावरण के लिए सैंपल डेटा को बहाल करता है।",
    reset_demo_in_progress: "सैंपल डेटाबेस रीसेट और सिंक हो रहा है...",
    reset_demo_success: "डेमो डेटासेट सफलतापूर्वक बहाल किया गया।",
    reset_demo_blocked_real: "रीसेट अवरुद्ध: सिस्टम प्रोडक्शन / वास्तविक डेटा मोड में है।",

    // Login Card
    login_title: "किसान AI संचालन कमांड",
    login_subtitle: "सत्यापन कतार, लॉजिस्टिक्स, कोषागार और अनुपालन प्रबंधित करने के लिए अधिकृत स्टाफ़ क्रेडेंशियल से साइन इन करें।",
    login_phone_label: "स्टाफ़ मोबाइल / पहचानकर्ता",
    login_password_label: "पासवर्ड",
    login_totp_label: "2FA कोड (केवल संस्थापक)",
    login_submit_btn: "संचालन डेस्क में साइन इन करें",
    login_demo_btn: "डेमो संचालन कार्यक्षेत्र में प्रवेश करें",
    login_demo_hint: "संस्थापक, संचालन, सहायता, गुणवत्ता, वित्त और क्षेत्रीय अधिकारी कार्यप्रवाह के लिए डेमो सत्र।"
  }
};

class KisanI18n {
  constructor() {
    this.locale = localStorage.getItem('kisanai_admin_lang') || 'en';
    if (!KISAN_TRANSLATIONS[this.locale]) this.locale = 'en';
    this.listeners = [];
    if (typeof document !== 'undefined' && document.documentElement) {
      document.documentElement.lang = this.locale;
    }
  }

  getLocale() {
    return this.locale;
  }

  setLocale(lang) {
    if (!KISAN_TRANSLATIONS[lang]) return;
    this.locale = lang;
    localStorage.setItem('kisanai_admin_lang', lang);
    if (typeof document !== 'undefined' && document.documentElement) {
      document.documentElement.lang = lang;
    }
    this.listeners.forEach(fn => fn(lang));
  }

  t(key, params = null) {
    const dict = KISAN_TRANSLATIONS[this.locale] || KISAN_TRANSLATIONS.en;
    let val = dict[key] || KISAN_TRANSLATIONS.en[key] || key;
    if (params && typeof params === 'object') {
      Object.entries(params).forEach(([k, v]) => {
        val = val.replaceAll(`{${k}}`, String(v));
      });
    }
    return val;
  }

  translateStatus(rawStatus) {
    if (!rawStatus) return this.t('status_pending_verification');
    const code = String(rawStatus).trim().toUpperCase();
    const map = {
      DRAFT: 'status_draft',
      OTP_PENDING: 'status_otp_pending',
      PHONE_VERIFIED: 'status_phone_verified',
      PENDING: 'status_pending_verification',
      PENDING_VERIFICATION: 'status_pending_verification',
      UNDER_REVIEW: 'status_under_review',
      IN_REVIEW: 'status_under_review',
      CORRECTION_REQUIRED: 'status_correction_required',
      NEEDS_INFO: 'status_correction_required',
      APPROVED: 'status_approved',
      REJECTED: 'status_rejected',
      SUSPENDED: 'status_suspended',
      DELIVERED: 'status_delivered',
      SETTLED: 'status_settled',
      IN_TRANSIT: 'status_transit',
      OPEN: 'status_open',
      RESOLVED: 'status_resolved',
      DEMAND_POSTED: 'status_posted',
      ACCEPTED: 'status_accepted',
      PARTNER_ASSIGNED: 'status_assigned',
    };
    return this.t(map[code] || 'status_pending_verification');
  }

  translateUserRole(role) {
    const r = String(role || '').toLowerCase();
    if (r === 'buyer') return this.t('user_role_buyer');
    if (r === 'partner' || r === 'delivery_partner' || r === 'delivery') {
      return this.t('user_role_partner');
    }
    return this.t('user_role_farmer');
  }

  auditMissing() {
    const enKeys = Object.keys(KISAN_TRANSLATIONS.en);
    const taKeys = new Set(Object.keys(KISAN_TRANSLATIONS.ta));
    const hiKeys = new Set(Object.keys(KISAN_TRANSLATIONS.hi));
    return {
      totalEn: enKeys.length,
      missingTa: enKeys.filter(k => !taKeys.has(k)),
      missingHi: enKeys.filter(k => !hiKeys.has(k)),
    };
  }

  subscribe(listener) {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(fn => fn !== listener);
    };
  }
}

window.kisanI18n = new KisanI18n();
