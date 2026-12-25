/**
 * KisanAI Enterprise Admin — Central Role & Permissions Store
 * Single source of truth for Role-Based Access Control (RBAC),
 * route guards, permission enforcement, and role switching.
 * ZERO EMOJI POLICY: All avatars and icons use clean SVG asset keys.
 */

const ROLE_SWITCHER_CONFIG = {
  // Mode: "open" (demo/testing: anyone can switch), "head-only" (only super_admin), "off" (production login only)
  MODE: "open", 
  DEFAULT_ROLE: "super_admin",
  STORAGE_KEY: "kisanai_admin_role",
};

const ROLES_DEFINITION = {
  super_admin: {
    id: "super_admin",
    nameEn: "Head / Super Admin",
    nameTa: "தலைவர் / முதன்மை நிர்வாகி",
    nameHi: "प्रमुख / सुपर एडमिन",
    avatar: "role_super_admin",
    route: "#/admin/executive",
    descriptionEn: "Full company governance, executive KPIs, GMV, staff management & audit trail.",
    descriptionTa: "முழு நிறுவன ஆளுகை, உயர்நிலை அளவீடுகள், விற்பனைத் தொகை மற்றும் தணிக்கை பதிவு.",
    descriptionHi: "पूर्ण कंपनी शासन, कार्यकारी केपीआई, सकल बिक्री, कर्मचारी एवं ऑडिट लॉग।",
    permissions: [
      "view_executive", "view_operations", "view_support", "view_quality", 
      "view_finance", "view_field_kyc", "manage_staff", "view_audit_logs", 
      "export_reports", "system_settings", "reassign_partner", "approve_payout", 
      "approve_kyc", "reject_kyc", "request_kyc_correction", "assign_kyc_reviewer",
      "add_kyc_note", "suspend_user", "reset_demo_data", "override_grade", "resolve_dispute"
    ],
    allowedRoutes: [
      "#/admin/executive", "#/admin/operations", "#/admin/support", 
      "#/admin/quality", "#/admin/finance", "#/admin/field-kyc", 
      "#/admin/users", "#/admin/orders", "#/admin/disputes", 
      "#/admin/audit", "#/admin/settings", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-executive", label: "Executive Overview", labelKey: "nav_executive", route: "#/admin/executive", icon: "nav_executive" },
      { id: "nav-field-kyc", label: "Verification Centre", labelKey: "nav_verification_centre", route: "#/admin/field-kyc", icon: "nav_kyc" },
      { id: "nav-operations", label: "Live Fleet & Dispatch", labelKey: "nav_fleet", route: "#/admin/operations", icon: "nav_fleet" },
      { id: "nav-users", label: "Users & Staff Directory", labelKey: "nav_users", route: "#/admin/users", icon: "nav_users" },
      { id: "nav-orders", label: "Orders & Lifecycle", labelKey: "nav_orders", route: "#/admin/orders", icon: "nav_orders" },
      { id: "nav-disputes", label: "Disputes & Mediation", labelKey: "nav_disputes", route: "#/admin/disputes", icon: "nav_disputes" },
      { id: "nav-support", label: "Support Inbox & SLA", labelKey: "nav_support", route: "#/admin/support", icon: "nav_support" },
      { id: "nav-finance", label: "Treasury & Finance", labelKey: "nav_finance", route: "#/admin/finance", icon: "nav_finance" },
      { id: "nav-quality", label: "Quality Oversight", labelKey: "nav_quality", route: "#/admin/quality", icon: "nav_quality" },
      { id: "nav-audit", label: "Immutable Audit Log", labelKey: "nav_audit", route: "#/admin/audit", icon: "nav_audit" },
      { id: "nav-settings", label: "Platform Controls", labelKey: "nav_settings", route: "#/admin/settings", icon: "nav_settings" },
    ]
  },

  ops_manager: {
    id: "ops_manager",
    nameEn: "Operations Manager",
    nameTa: "செயல்பாட்டு மேலாளர்",
    nameHi: "परिचालन प्रबंधक",
    avatar: "role_ops_manager",
    route: "#/admin/operations",
    descriptionEn: "Live logistics dispatch, reefer fleet monitoring, route delays & partner reassignment.",
    descriptionTa: "நேரடி போக்குவரத்து மேலாண்மை, குளிர்பதன வாகனம், வழித்தட தாமதம் & ஓட்டுநர் ஒதுக்கீடு.",
    descriptionHi: "लाइव लॉजिस्टिक्स डिस्पैच, रीफर फ्लीट मॉनिटरिंग, रूट देरी एवं वाहन आवंटन।",
    permissions: [
      "view_operations", "reassign_partner", "view_orders", "view_disputes", 
      "resolve_dispute", "view_live_telematics", "approve_buyer_kyc", "approve_partner_kyc",
      "reject_kyc", "request_kyc_correction", "assign_kyc_reviewer", "add_kyc_note",
      "suspend_user", "reset_demo_data", "view_field_kyc", "view_auctions"
    ],
    allowedRoutes: [
      "#/admin/operations", "#/admin/orders", "#/admin/disputes", "#/admin/field-kyc", "#/admin/users", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-operations", label: "Dispatch Deck & Map", labelKey: "nav_fleet", route: "#/admin/operations", icon: "nav_fleet" },
      { id: "nav-orders", label: "Order Pipeline", labelKey: "nav_orders", route: "#/admin/orders", icon: "nav_orders" },
      { id: "nav-ops-kyc", label: "Buyer & Partner Approvals", labelKey: "nav_buyer_partner_kyc", route: "#/admin/field-kyc", icon: "nav_kyc" },
      { id: "nav-disputes", label: "Delivery Disputes", labelKey: "nav_disputes", route: "#/admin/disputes", icon: "nav_disputes" },
    ]
  },

  support_agent: {
    id: "support_agent",
    nameEn: "Support Agent",
    nameTa: "வாடிக்கையாளர் ஆதரவாளர்",
    nameHi: "ग्राहक सहायता एजेंट",
    avatar: "role_support_agent",
    route: "#/admin/support",
    descriptionEn: "User ticket inbox, partner verification calls, customer lookup & live dispute chat.",
    descriptionTa: "பயனர் உதவி டிக்கெட்டுகள், ஓட்டுநர் அழைப்பு சரிபார்ப்பு & சர்ச்சை தீர்வு அரட்டை.",
    descriptionHi: "उपयोगकर्ता टिकट, पार्टनर कॉल सत्यापन, ऑर्डर पूछताछ एवं समाधान चैट।",
    permissions: [
      "view_support", "view_tickets", "reply_tickets", "lookup_users", 
      "view_orders", "view_disputes", "resolve_dispute", "log_partner_call",
      "view_field_kyc", "add_kyc_note"
    ],
    allowedRoutes: [
      "#/admin/support", "#/admin/orders", "#/admin/disputes", "#/admin/field-kyc", "#/admin/users", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-support", label: "Support Inbox & SLA", labelKey: "nav_support", route: "#/admin/support", icon: "nav_support" },
      { id: "nav-partner-calls", label: "Partner Call Verification", labelKey: "nav_partner_calls", route: "#/admin/field-kyc", icon: "nav_kyc" },
      { id: "nav-orders", label: "Order History Lookup", labelKey: "nav_orders", route: "#/admin/orders", icon: "nav_orders" },
      { id: "nav-disputes", label: "Dispute Queue", labelKey: "nav_disputes", route: "#/admin/disputes", icon: "nav_disputes" },
    ]
  },

  quality_officer: {
    id: "quality_officer",
    nameEn: "Quality / Agronomist",
    nameTa: "தரக்கட்டுப்பாடு / வேளாண் அதிகாரி",
    nameHi: "गुणवत्ता / कृषि विशेषज्ञ",
    avatar: "role_quality_officer",
    route: "#/admin/quality",
    descriptionEn: "AI scanner verification (HITL), AGMARK standards, defect calibration & crop catalogue.",
    descriptionTa: "AI தரக்கட்டுப்பாடு சரிபார்ப்பு, அக்மார்க் தர நிர்ணயம் & பயிர் பட்டியல் மேலாண்மை.",
    descriptionHi: "एआई स्कैनर निरीक्षण, एगमार्क मानक, दोष दर एवं फसल सूची प्रबंधन।",
    permissions: [
      "view_quality", "override_grade", "manage_catalogue", "export_training_set"
    ],
    allowedRoutes: [
      "#/admin/quality", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-quality", label: "Scanner Oversight (HITL)", labelKey: "nav_quality", route: "#/admin/quality", icon: "nav_quality" },
      { id: "nav-catalogue", label: "Crop & Grading Rules", labelKey: "nav_catalogue", route: "#/admin/quality?tab=catalogue", icon: "nav_catalogue" },
    ]
  },

  finance_officer: {
    id: "finance_officer",
    nameEn: "Finance Officer",
    nameTa: "நிதி அதிகாரி",
    nameHi: "वित्त अधिकारी",
    avatar: "role_finance_officer",
    route: "#/admin/finance",
    descriptionEn: "Wallet payouts ledger, bank/UPI UTR confirmation, delivery splits & GST reconciliation.",
    descriptionTa: "பணப்பரிவர்த்தனை தீர்வு, வங்கி UTR பதிவு, கமிஷன் பிரிப்பு & GST அறிக்கை.",
    descriptionHi: "वॉलेट भुगतान निपटान, बैंक/यूपीआई यूटीआर, डिलीवरी शुल्क एवं जीएसटी रिपोर्ट।",
    permissions: [
      "view_finance", "approve_payout", "export_gst_csv", "view_ledger"
    ],
    allowedRoutes: [
      "#/admin/finance", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-finance", label: "Wallet & Payouts Ledger", labelKey: "nav_finance", route: "#/admin/finance", icon: "nav_finance" },
      { id: "nav-settlements", label: "Reconciliation & GST", labelKey: "nav_reconciliation", route: "#/admin/finance?tab=reconciliation", icon: "nav_finance" },
    ]
  },

  field_officer: {
    id: "field_officer",
    nameEn: "Verification Officer",
    nameTa: "கள சரிபார்ப்பு அதிகாரி",
    nameHi: "क्षेत्रीय सत्यापन अधिकारी",
    avatar: "role_field_officer",
    route: "#/admin/field-kyc",
    descriptionEn: "Remote evidence review and targeted field visits for unresolved farm applications.",
    descriptionTa: "நேரடி KYC சரிபார்ப்பு, பட்டா ஆவண ஆய்வு, வாகன பதிவு & நில வரைபட குறியீடு.",
    descriptionHi: "जमीनी केवाईसी सत्यापन, भूमि पट्टा दस्तावेज, वाहन आरसी एवं जियो-टैगिंग।",
    permissions: [
      "view_field_kyc", "approve_kyc", "reject_kyc", "request_kyc_correction", "add_kyc_note", "verify_vehicle"
    ],
    allowedRoutes: [
      "#/admin/field-kyc", "#/admin/profile"
    ],
    navItems: [
      { id: "nav-field-kyc", label: "Verification Centre", labelKey: "nav_verification_centre", route: "#/admin/field-kyc", icon: "nav_kyc" },
      { id: "nav-field-map", label: "Farm & Vehicle Map", labelKey: "nav_field_map", route: "#/admin/field-kyc?tab=map", icon: "nav_fleet" },
    ]
  }
};

// Compact demo workspaces. Existing specialist accounts retain their original production permissions.
ROLES_DEFINITION.ai_review = {
  id: "ai_review",
  nameEn: "AI Review & Support",
  nameTa: "AI ஆய்வு மற்றும் உதவி",
  nameHi: "AI समीक्षा और सहायता",
  avatar: "nav_quality",
  route: "#/admin/field-kyc",
  descriptionEn: "Review AI-flagged evidence, quality issues and assisted support. Human decisions remain required.",
  descriptionTa: "AI பரிந்துரைகள், ஆவணங்கள், தரம் மற்றும் உதவி கோரிக்கைகளை ஆய்வு செய்க.",
  descriptionHi: "AI सुझाव, दस्तावेज़, गुणवत्ता और सहायता मामलों की समीक्षा।",
  permissions: ["view_field_kyc","approve_kyc","reject_kyc","request_kyc_correction","add_kyc_note","view_quality","override_grade","view_support","view_tickets","reply_tickets","lookup_users","view_orders","view_disputes","log_partner_call"],
  allowedRoutes: ["#/admin/field-kyc","#/admin/quality","#/admin/support","#/admin/orders","#/admin/disputes","#/admin/users","#/admin/profile"],
  navItems: [
    {id:"nav-field-kyc",label:"AI-assisted verification",labelKey:"nav_verification_centre",route:"#/admin/field-kyc",icon:"nav_kyc"},
    {id:"nav-quality",label:"Quality review",labelKey:"nav_quality",route:"#/admin/quality",icon:"nav_quality"},
    {id:"nav-support",label:"Support & assisted access",labelKey:"nav_support",route:"#/admin/support",icon:"nav_support"},
    {id:"nav-orders",label:"Order lookup",labelKey:"nav_orders",route:"#/admin/orders",icon:"nav_orders"},
    {id:"nav-disputes",label:"Disputes",labelKey:"nav_disputes",route:"#/admin/disputes",icon:"nav_disputes"}
  ]
};

const STAFF_PROFILES = {
  super_admin: {
    name: "Head / Super Admin",
    title: "KisanAI Central Node",
    dept: "Central Governance & Directorate",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Active Session",
    accessLevel: "Tier 1 — Full System Administration"
  },
  ops_manager: {
    name: "Operations Desk",
    title: "Logistics & Fleet Command",
    dept: "Operations & Telematics Dispatch",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Today, 09:15 AM",
    accessLevel: "Tier 2 — Dispatch & Route Operations"
  },
  support_agent: {
    name: "Support Desk",
    title: "Senior Escalation Specialist",
    dept: "Customer Experience & Dispute Desk",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Today, 09:45 AM",
    accessLevel: "Tier 3 — Customer Resolution & Tickets"
  },
  quality_officer: {
    name: "Quality Desk",
    title: "Chief Agronomist & CV Specialist",
    dept: "Agronomy & Computer Vision Lab",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Today, 08:50 AM",
    accessLevel: "Tier 2 — AGMARK Standards & HITL"
  },
  finance_officer: {
    name: "Finance Desk",
    title: "Head of Treasury & Settlement",
    dept: "Treasury & Escrow Settlements",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Today, 10:00 AM",
    accessLevel: "Tier 2 — Payouts & GST Ledger"
  },
  field_officer: {
    name: "Verification Desk",
    title: "Senior Field Verification Officer",
    dept: "Ground Inspection & Land Audit",
    email: "Protected",
    phone: "Protected",
    empId: "Demo role",
    sessionStarted: "Today, 08:00 AM",
    accessLevel: "Tier 3 — Ground KYC & Land Patta"
  }
};

STAFF_PROFILES.ai_review = {
  name:"AI Review Desk", title:"Human review and assisted support",
  dept:"Operations & quality", email:"Demo workspace", phone:"Protected",
  empId:"DEMO-REVIEW", sessionStarted:"Demo session", accessLevel:"Scoped review"
};

class KisanRoleStore {
  constructor() {
    this.currentRole = this._loadInitialRole();
    this.listeners = [];
  }

  _loadInitialRole() {
    const saved = localStorage.getItem(ROLE_SWITCHER_CONFIG.STORAGE_KEY);
    if (saved && ROLES_DEFINITION[saved]) {
      return saved;
    }
    const hash = window.location.hash;
    if (hash) {
      for (const [roleKey, roleDef] of Object.entries(ROLES_DEFINITION)) {
        if (roleDef.route === hash) {
          localStorage.setItem(ROLE_SWITCHER_CONFIG.STORAGE_KEY, roleKey);
          return roleKey;
        }
      }
    }
    return ROLE_SWITCHER_CONFIG.DEFAULT_ROLE;
  }

  getRole() {
    return this.currentRole;
  }

  getRoleDef(roleId = this.currentRole) {
    return ROLES_DEFINITION[roleId] || ROLES_DEFINITION.super_admin;
  }

  getStaffProfile(roleId = this.currentRole) {
    return STAFF_PROFILES[roleId] || STAFF_PROFILES.super_admin;
  }

  getAllRoles() {
    return ROLE_SWITCHER_CONFIG.MODE === "off" ? [this.getRoleDef()] : ["super_admin","ops_manager","ai_review","finance_officer"].map(id => ROLES_DEFINITION[id]);
  }

  hasPermission(permission) {
    const roleDef = this.getRoleDef();
    return roleDef.permissions.includes(permission);
  }

  isRouteAllowed(route) {
    const roleDef = this.getRoleDef();
    const base = route.split('?')[0];
    return roleDef.allowedRoutes.some(r => base.startsWith(r));
  }

  syncSecurityMode(backendHealth, authenticatedRole = null) {
    const isReal = backendHealth && (backendHealth.data_mode === "real" || backendHealth.demo_open === false);
    ROLE_SWITCHER_CONFIG.MODE = isReal ? "off" : "open";
    if (isReal && authenticatedRole && ROLES_DEFINITION[authenticatedRole] && this.currentRole !== authenticatedRole) {
      this.currentRole = authenticatedRole;
      localStorage.setItem(ROLE_SWITCHER_CONFIG.STORAGE_KEY, authenticatedRole);
      this.listeners.forEach(fn => fn(authenticatedRole, null));
    }
    return ROLE_SWITCHER_CONFIG.MODE;
  }

  canActOnVerification(applicantRole, actionName) {
    const r = String(applicantRole || "").toLowerCase();
    const act = String(actionName || "").toUpperCase();
    const role = this.currentRole;

    if (["FIELD_REFERRAL", "REMOTE_REVIEW"].includes(act)) {
      return r === "farmer" && ["super_admin", "ops_manager", "field_officer", "ai_review"].includes(role);
    }
    if (act === "ADD_NOTE" || act === "UNDER_REVIEW") {
      return ["super_admin", "ops_manager", "field_officer", "support_agent", "ai_review"].includes(role);
    }
    if (act === "SUPPORT_CALL") {
      return (r === "partner" || r === "delivery_partner") &&
        ["super_admin", "ops_manager", "support_agent", "ai_review"].includes(role);
    }
    if (act === "ASSIGN_REVIEWER" || act === "SUSPEND" || act === "ACTIVATE") {
      return ["super_admin", "ops_manager"].includes(role);
    }
    if (["APPROVE", "REJECT", "CORRECTION_REQUIRED"].includes(act)) {
      if (role === "super_admin") return true;
      if (role === "field_officer" || role === "ai_review") return r === "farmer" || (role === "ai_review" && act === "CORRECTION_REQUIRED" && ["partner","delivery_partner"].includes(r));
      if (role === "ops_manager") return ["farmer", "buyer", "partner", "delivery_partner"].includes(r);
      return false;
    }
    return false;
  }

  switchRole(newRoleId, reason = "User selected from dropdown") {
    if (!ROLES_DEFINITION[newRoleId]) {
      console.error(`Invalid role: ${newRoleId}`);
      return false;
    }

    if (ROLE_SWITCHER_CONFIG.MODE === "off") {
      console.warn("Role switcher is locked in production/real mode.");
      return false;
    }
    if (ROLE_SWITCHER_CONFIG.MODE === "head-only" && this.currentRole !== "super_admin") {
      alert("Only Super Admin / Head is permitted to switch view contexts.");
      return false;
    }

    const previousRole = this.currentRole;
    this.currentRole = newRoleId;

    localStorage.setItem(ROLE_SWITCHER_CONFIG.STORAGE_KEY, newRoleId);
    this._logRoleSwitchAudit(previousRole, newRoleId, reason);

    const targetRoute = ROLES_DEFINITION[newRoleId].route;
    window.location.hash = targetRoute;

    this.listeners.forEach(fn => fn(newRoleId, previousRole));
    return true;
  }

  _logRoleSwitchAudit(fromRole, toRole, reason) {
    const logEntry = {
      timestamp: new Date().toISOString(),
      action: "SWITCH_ROLE",
      actor: "STAFF_SESSION",
      fromRole: fromRole,
      toRole: toRole,
      details: reason,
    };
    try {
      const logs = JSON.parse(localStorage.getItem('kisanai_audit_logs') || '[]');
      logs.unshift(logEntry);
      localStorage.setItem('kisanai_audit_logs', JSON.stringify(logs.slice(0, 100)));
    } catch (_) {}
  }

  subscribe(listener) {
    this.listeners.push(listener);
    return () => {
      this.listeners = this.listeners.filter(fn => fn !== listener);
    };
  }
}

window.kisanRoleStore = new KisanRoleStore();
