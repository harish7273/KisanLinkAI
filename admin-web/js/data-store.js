/**
 * KisanAI Enterprise Admin — Central Data Store & Authoritative Backend API Client
 * Connects directly to the shared KisanAI FastAPI Backend + SQLite/PostgreSQL database.
 * Falls back cleanly to sample cache ONLY in explicitly flagged offline/sample mode.
 * ZERO EMOJI POLICY: Strictly uses clean SVG keys and formal terminology.
 */

class KisanDataStore {
  constructor() {
    this.isLiveConnected = false;
    this.lastSyncError = null;
    this.lastSyncAt = null;
    this._syncInFlight = false;
    this._activeSyncPromise = null;
    this._demoResetInFlight = false;
    this._pollIntervalId = null;
    this._realtimeSubscribers = [];
    this._lastKnownMode = "sample";
    try {
      this._lastKnownMode = localStorage.getItem("kisanai_last_data_mode") || "sample";
    } catch (_) {}
    this.backendHealth = { demo_open: this._lastKnownMode !== "real", data_mode: this._lastKnownMode, app_env: "production" };
    this.liveOverview = null;
    this.kycQueue = [];
    this.roleMatrix = null;
    this.listings = [];
    this.demands = [];
    this.auctions = [];
    this.pools = [];
    this.qualityScans = [];
    this.qualityCorrections = [];
    this.fraudFlags = [];
    this.platformSettings = {
      zeroCommissionPolicy: true,
      logisticsSurgeMultiplier: 1.0,
      agmarkPassThreshold: 90,
      maintenanceMode: false,
      autoPayoutThreshold: 25000,
      gstRateLogistics: 18,
      gstRateProduce: 0
    };

    // Check URL ?api= override cleanly
    try {
      const params = new URLSearchParams(window.location.search);
      const apiOverride = params.get("api");
      if (apiOverride) {
        localStorage.setItem("kisanai_api_base_url", apiOverride.replace(/\/+$/, ""));
      }
    } catch (_) {}

    if (this._lastKnownMode === "real") {
      this._loadOfflineSampleFallback({ skipRecords: true });
      this._clearOperationalData();
    } else {
      this._loadOfflineSampleFallback({ skipRecords: false });
    }
  }

  _clearOperationalData() {
    this.liveOverview = null;
    this.users = [];
    this.kycQueue = [];
    this.orders = [];
    this.listings = [];
    this.demands = [];
    this.auctions = [];
    this.pools = [];
    this.payouts = [];
    this.reconciliationRows = [];
    this.disputes = [];
    this.supportTickets = [];
    this.qualityScans = [];
    this.qualityCorrections = [];
    this.auditLogs = [];
    this.fraudFlags = [];
    this.notifications = [];
  }

  _sortPriorityUsers(list) {
    const rank = (u) => {
      const st = String(u.rawKycStatus || u.kycStatus || "").toUpperCase();
      if (st === "PENDING_VERIFICATION" || st === "UNDER_REVIEW") return 0;
      if (st === "CORRECTION_REQUIRED" || st === "NEEDS_INFO") return 1;
      if (st === "PHONE_VERIFIED" || st === "OTP_PENDING" || st === "DRAFT" || st === "REGISTERED") return 2;
      if (st === "APPROVED") return 3;
      return 4;
    };
    return [...(list || [])].sort((a, b) => {
      const sa = a.isSample ? 1 : 0;
      const sb = b.isSample ? 1 : 0;
      if (sa !== sb) return sa - sb;
      const ra = rank(a);
      const rb = rank(b);
      if (ra !== rb) return ra - rb;
      const da = String(a.createdAtFull || a.joinedAtFull || a.createdAt || a.joinedAt || "");
      const db = String(b.createdAtFull || b.joinedAtFull || b.createdAt || b.joinedAt || "");
      return db.localeCompare(da);
    });
  }

  _computeDataSignature() {
    const topU = (this.users || []).slice(0, 5).map(u => `${u.uid}:${u.rawKycStatus}`).join(",");
    const topK = (this.kycQueue || []).slice(0, 5).map(k => `${k.uid}:${k.rawKycStatus}`).join(",");
    return [
      this.isLiveConnected ? 1 : 0,
      this.users.length,
      this.kycQueue.length,
      this.orders.length,
      this.auditLogs.length,
      topU,
      topK
    ].join("|");
  }

  _loadOfflineSampleFallback(opts = {}) {
    const raw = window.kisanSeedData || {};
    this.crops = (raw.crops && raw.crops.length > 0) ? raw.crops : [
      { name: "Tomato", ta: "தக்காளி", hi: "टमाटर", cat: "Vegetables", unit: "kg", mandi: 28.0, direct: 36.0 },
      { name: "Onion", ta: "வெங்காயம்", hi: "प्याज", cat: "Vegetables", unit: "kg", mandi: 32.0, direct: 42.0 },
      { name: "Potato", ta: "உருளைக்கிழங்கு", hi: "आलू", cat: "Vegetables", unit: "kg", mandi: 24.0, direct: 30.0 }
    ];

    this.gradingRules = {};
    this.crops.forEach(c => {
      this.gradingRules[c.name] = {
        crop: c.name,
        category: c.cat,
        unit: c.unit,
        gradeA: { maxRotPct: 0.0, maxDefectPct: 2.0, minUniformityPct: 90, minRipenessPct: 85, shelfLifeDays: 7 },
        gradeB: { maxRotPct: 0.0, maxDefectPct: 6.0, minUniformityPct: 75, minRipenessPct: 70, shelfLifeDays: 4 },
        gradeC: { maxRotPct: 0.0, maxDefectPct: 12.0, minUniformityPct: 60, minRipenessPct: 60, shelfLifeDays: 2 },
        rejectCondition: "Any fungal mycelium, bacterial rot, soft decay, or defect > 12.0% forces automatic REJECT.",
        agmarkStandard: "AGMARK-TN-SPEC-2026",
        updatedAt: "2026-10-21"
      };
    });

    this.users = [];
    this.orders = [];
    this.disputes = [];
    this.supportTickets = [];
    this.payouts = [];
    this.reconciliationRows = [];
    this.auditLogs = [];
    this.notifications = [];

    if (opts && opts.skipRecords) {
      return;
    }

    // Populate offline sample cache ONLY if seed data script is loaded
    (raw.farmers || []).forEach((f, idx) => {
      const pending = idx < 6;
      this.users.push({
        uid: f.uid,
        name: f.name,
        role: "farmer",
        phone: f.phone,
        location: f.location,
        district: f.district,
        lat: f.lat,
        lng: f.lng,
        acres: f.farmSizeAcres || 4.5,
        rating: f.rating || 4.8,
        trust: Math.round((f.rating || 4.8) * 20),
        kycStatus: pending ? "pending" : "approved",
        rawKycStatus: pending ? "UNDER_REVIEW" : "APPROVED",
        verified: !pending,
        docs: ["Aadhaar Card", "Land Patta Extract", "Farm Photo"],
        documents: [],
        walletBalance: 0,
        isSample: true,
        joinedAt: (f.createdAt || "").slice(0, 10)
      });
    });

    (raw.buyers || []).forEach((b, idx) => {
      const pending = idx < 2;
      this.users.push({
        uid: b.uid,
        name: b.name,
        role: "buyer",
        phone: b.phone,
        location: b.location || b.deliveryAddress || "Coimbatore",
        district: b.district,
        lat: b.lat,
        lng: b.lng,
        rating: b.rating || 4.9,
        trust: Math.round((b.rating || 4.9) * 20),
        kycStatus: pending ? "pending" : "approved",
        rawKycStatus: pending ? "UNDER_REVIEW" : "APPROVED",
        verified: !pending,
        docs: ["Business GSTIN", "ID Proof"],
        documents: [],
        walletBalance: 500000,
        isSample: true
      });
    });

    (raw.delivery_partners || []).forEach((p, idx) => {
      const pending = idx < 2;
      this.users.push({
        uid: p.uid,
        name: p.name,
        role: "partner",
        phone: p.phone,
        location: p.location || "Coimbatore Central Yard",
        district: p.district,
        lat: p.lat,
        lng: p.lng,
        rating: p.rating || 4.85,
        trust: Math.round((p.rating || 4.85) * 20),
        kycStatus: pending ? "pending" : "approved",
        rawKycStatus: pending ? "UNDER_REVIEW" : "APPROVED",
        supportCallStatus: pending ? "PENDING" : "COMPLETED",
        verified: !pending,
        docs: ["Driving Licence", "Vehicle RC (" + (p.vehicleType || "Tata Ace") + ")"],
        documents: [],
        vehicleType: p.vehicleType || "Tata Ace Reefer 2.2T",
        vehiclePlate: p.vehiclePlate || "TN-38-BZ-4412",
        isSample: true
      });
    });

    const statusMap = {
      posted: "Posted",
      accepted: "Accepted",
      assigned: "Assigned",
      in_transit: "In Transit",
      delivered: "Delivered",
      cancelled: "Cancelled",
      disputed: "Disputed"
    };

    (raw.orders || []).forEach(o => {
      const item = (o.items && o.items.length > 0) ? o.items[0] : { cropName: "Tomato", quantity: 500, unit: "kg", pricePerUnit: 32 };
      const uiStatus = statusMap[o.lifecycleStatus || o.orderStatus] || "In Transit";
      const amt = o.totalAmount || (item.quantity * item.pricePerUnit);
      this.orders.push({
        orderId: o.orderId || o.id,
        status: uiStatus,
        lifecycleStatus: (o.lifecycleStatus || o.orderStatus || "IN_TRANSIT").toUpperCase(),
        farmer: o.farmerName || "Farmer",
        farmerId: o.farmerId,
        farmerLocation: o.farmerLocation || "Udumalpet Farm",
        pickupLat: 10.5844,
        pickupLng: 77.2476,
        buyer: o.buyerName || "Buyer",
        buyerId: o.buyerId,
        deliveryAddress: o.deliveryAddress || "Coimbatore Market",
        dropLat: 11.0089,
        dropLng: 76.9532,
        driver: o.deliveryPartnerName || "Unassigned",
        vehicleType: o.deliveryPartnerVehicle || "Tata Ace",
        crop: item.cropName || "Tomato",
        qty: `${item.quantity} ${item.unit || "kg"}`,
        gross: `₹${Number(amt).toLocaleString("en-IN")}`,
        rawAmount: amt,
        pickupOtp: o.pickupOtp || "1923",
        deliveryOtp: o.deliveryOtp || "4821",
        distanceKm: o.distanceKm || 45.0,
        etaMinutes: o.etaMinutes || 50,
        paymentStatus: o.paymentStatus || "Escrow Secured",
        createdAt: o.createdAt
      });
    });
  }

  getDefaultCloudUrl() {
    // The hosted dashboard and API share one origin and one database.
    if (window.location.pathname.startsWith("/admin/")) return window.location.origin;
    if (["localhost", "127.0.0.1"].includes(window.location.hostname)) {
      return "http://127.0.0.1:8000";
    }
    return "https://kisanai-backend-demo.up.railway.app";
  }

  getApiBaseUrl() {
    if (window.KISAN_API_BASE_URL) return window.KISAN_API_BASE_URL;
    try {
      const saved = localStorage.getItem("kisanai_api_base_url");
      if (saved === "https://kisanlinkai-backend.onrender.com") localStorage.removeItem("kisanai_api_base_url");
      else if (saved) return saved;
    } catch (_) {}
    if (this._activeCloudUrl) return this._activeCloudUrl;
    return this.getDefaultCloudUrl();
  }

  setApiBaseUrl(url) {
    const cleaned = String(url || "").trim().replace(/\/+$/, "");
    if (cleaned) {
      localStorage.setItem("kisanai_api_base_url", cleaned);
      this._activeCloudUrl = cleaned;
    } else {
      localStorage.removeItem("kisanai_api_base_url");
      this._activeCloudUrl = null;
    }
  }

  resetApiBaseUrl() {
    this.setApiBaseUrl("");
  }

  _hasStaffToken() {
    try {
      const raw = localStorage.getItem("kisanai_admin_session");
      if (!raw) return false;
      const s = JSON.parse(raw);
      return !!(s && s.token && !s.offlinePreview && s.token !== "offline_demo_preview");
    } catch (_) {
      return false;
    }
  }

  isProductionRealMode() {
    return (
      (this.backendHealth && this.backendHealth.data_mode === "real") ||
      (this.backendHealth && this.backendHealth.demo_open === false)
    );
  }

  normalizeKycUiStatus(rawStatus, isActive = true) {
    const code = String(rawStatus || "PENDING_VERIFICATION").trim().toUpperCase();
    if (!isActive || code === "SUSPENDED") return "suspended";
    if (code === "APPROVED") return "approved";
    if (code === "REJECTED") return "rejected";
    if (code === "CORRECTION_REQUIRED" || code === "NEEDS_INFO") return "correction_required";
    if (code === "UNDER_REVIEW") return "under_review";
    return "pending";
  }

  _authHeaders(extra = {}) {
    const headers = { "Content-Type": "application/json", ...extra };
    try {
      const raw = localStorage.getItem("kisanai_admin_session");
      if (raw) {
        const s = JSON.parse(raw);
        if (s && s.token && !s.offlinePreview && s.token !== "offline_demo_preview") {
          headers["Authorization"] = `Bearer ${s.token}`;
        }
      }
    } catch (_) {}
    return headers;
  }

  async _apiFetch(path, options = {}) {
    const base = this.getApiBaseUrl();
    const res = await fetch(`${base}${path}`, {
      ...options,
      headers: this._authHeaders(options.headers || {}),
      signal: options.signal || AbortSignal.timeout(25000)
    });
    const text = await res.text();
    let body = null;
    try {
      body = text ? JSON.parse(text) : null;
    } catch (_) {
      body = text;
    }
    if (!res.ok) {
      const msg = (body && body.detail) ? body.detail : `HTTP ${res.status}`;
      throw new Error(msg);
    }
    return body;
  }

  async syncWithBackend() {
    if (this._syncInFlight && this._activeSyncPromise) {
      return await this._activeSyncPromise;
    }
    this._syncInFlight = true;
    this._activeSyncPromise = this._performSync().finally(() => {
      this._syncInFlight = false;
      this._activeSyncPromise = null;
    });
    return await this._activeSyncPromise;
  }

  async _performSync() {
    const candidates = [this.getApiBaseUrl()];
    let healthRes = null;
    let resolvedBase = candidates[0];
    try {
      for (const candidate of candidates) {
        try {
          const res = await fetch(`${candidate}/health`, { signal: AbortSignal.timeout(20000) });
          if (res.ok) {
            healthRes = res;
            resolvedBase = candidate;
            this._activeCloudUrl = candidate;
            break;
          }
          resolvedBase = candidate;
          healthRes = res;
        } catch (_) {}
      }
      if (!healthRes || !healthRes.ok) {
        this.isLiveConnected = false;
        this.lastSyncError = healthRes ? `Backend returned HTTP ${healthRes.status}` : `Unable to reach ${candidates[0]}`;
        if (this._lastKnownMode === "real") {
          this._clearOperationalData();
        }
        return false;
      }
      this.backendHealth = await healthRes.json();
      if (this.backendHealth.brand !== "KisanAI" ||
          this.backendHealth.status !== "healthy" ||
          this.backendHealth.db_ready !== true) {
        this.isLiveConnected = false;
        this.lastSyncError = "KisanAI database or backend unavailable";
        if (this._lastKnownMode === "real") this._clearOperationalData();
        return false;
      }
      const detectedMode = this.isProductionRealMode() ? "real" : "sample";
      this._lastKnownMode = detectedMode;
      try {
        localStorage.setItem("kisanai_last_data_mode", detectedMode);
      } catch (_) {}

      if (detectedMode === "real") {
        // Real mode must never keep or display preloaded offline sample records
        this._clearOperationalData();
      }

      if (window.kisanRoleStore && typeof window.kisanRoleStore.syncSecurityMode === "function") {
        let authRole = null;
        try {
          const sess = JSON.parse(localStorage.getItem("kisanai_admin_session") || "null");
          if (sess && sess.staff_role) {
            authRole = sess.staff_role === "founder" ? "super_admin" : sess.staff_role;
          }
        } catch (_) {}
        window.kisanRoleStore.syncSecurityMode(this.backendHealth, authRole);
      }

      const fetches = [
        this._apiFetch("/api/v1/admin/overview"),
        this._apiFetch("/api/v1/admin/users?limit=500"),
        this._apiFetch("/api/v1/orders?limit=200"),
        this._apiFetch("/api/v1/listings?include_paused=true&limit=150"),
        this._apiFetch("/api/v1/demands"),
        this._apiFetch("/api/v1/auctions"),
        this._apiFetch("/api/v1/pools"),
        this._apiFetch("/api/v1/admin/payouts"),
        this._apiFetch("/api/v1/admin/reconciliation?limit=100"),
        this._apiFetch("/api/v1/disputes"),
        this._apiFetch("/api/v1/support/tickets"),
        this._apiFetch("/api/v1/quality/scans?limit=50"),
        this._apiFetch("/api/v1/quality/corrections"),
        this._apiFetch("/api/v1/admin/audit-logs?limit=100"),
        this._apiFetch("/api/v1/admin/fraud/flags"),
        this._apiFetch("/api/v1/crops")
      ];
      if (this._hasStaffToken()) {
        fetches.push(this._apiFetch("/api/v1/kyc/queue?status=ALL&limit=500"));
        fetches.push(this._apiFetch("/api/v1/staff/role-matrix"));
      }
      const results = await Promise.allSettled(fetches);

      const val = (i) => (results[i] && results[i].status === "fulfilled" ? results[i].value : null);

      if (val(0)) this.liveOverview = val(0);

      const liveUsers = val(1);
      if (Array.isArray(liveUsers)) {
        this.users = liveUsers.map(u => {
          const roleUi = u.role === "delivery_partner" ? "partner" : u.role;
          const kycRaw = (u.kyc_status || "PENDING_VERIFICATION").toUpperCase();
          const isActive = u.is_active !== 0 && u.is_active !== false;
          const kycUi = this.normalizeKycUiStatus(kycRaw, isActive);
          const docs = (u.documents && u.documents.length > 0)
            ? u.documents.map(d => `${d.doc_type}${d.masked_number ? " (" + d.masked_number + ")" : ""}`)
            : [];
          return {
            uid: u.id,
            name: u.name,
            role: roleUi,
            rawRole: u.role,
            phone: u.role === "staff" && u.staff_role === "founder" ? "Protected" : u.phone,
            email: u.email || "",
            applicationRef: u.application_ref || "",
            phoneVerified: u.phone_verified === 1 || u.phone_verified === true,
            isActive: isActive,
            location: u.farm_village || u.buyer_address || u.department || u.farm_district || u.district || "Tamil Nadu",
            district: u.farm_district || u.district || "Coimbatore",
            state: u.state || "Tamil Nadu",
            lat: u.farm_lat || 10.993,
            lng: u.farm_lng || 76.96,
            acres: u.farm_size_acres || 0,
            gstin: u.gstin || "",
            buyerType: u.buyer_type || "",
            buyerTypeOther: u.buyer_type_other || "",
            vehicleCategory: u.vehicle_category || "",
            vehicleType: u.vehicle_type || "",
            vehicleTypeOther: u.vehicle_type_other || "",
            vehiclePlate: u.plate_number || "",
            supportCallStatus: u.support_call_status || "PENDING",
            supportCallRating: u.support_call_rating || null,
            rating: u.partner_rating || 4.8,
            trust: kycUi === "approved" ? 95 : 40,
            kycStatus: kycUi,
            rawKycStatus: kycRaw,
            verified: u.is_verified === 1 && kycRaw === "APPROVED" && isActive,
            assignedReviewerId: u.assigned_reviewer_id || "",
            assignedReviewerRole: u.assigned_reviewer_role || "",
            correctionFields: Array.isArray(u.correction_fields) ? u.correction_fields : [],
            rejectionReason: u.rejection_reason || u.kyc_rejection_reason || "",
            docs: docs,
            documents: u.documents || [],
            walletBalance: u.wallet_balance || 0,
            isSample: u.is_sample === 1,
            joinedAt: (u.created_at || "").slice(0, 10),
            joinedAtFull: u.created_at || ""
          };
        });
        this.users = this._sortPriorityUsers(this.users);
      }

      const liveKycQueue = val(16);
      if (Array.isArray(liveKycQueue)) {
        this.kycQueue = liveKycQueue.map(k => {
          const roleUi = k.role === "delivery_partner" ? "partner" : k.role;
          const kycRaw = (k.kyc_status || "PENDING_VERIFICATION").toUpperCase();
          const isActive = k.is_active !== 0 && k.is_active !== false;
          const kycUi = this.normalizeKycUiStatus(kycRaw, isActive);
          return {
            uid: k.id,
            name: k.name,
            role: roleUi,
            rawRole: k.role,
            phone: k.phone || "",
            email: k.email || "",
            applicationRef: k.application_ref || "",
            phoneVerified: k.phone_verified === 1 || k.phone_verified === true,
            isActive: isActive,
            kycStatus: kycUi,
            rawKycStatus: kycRaw,
            verified: k.is_verified === 1 && kycRaw === "APPROVED" && isActive,
            state: k.state || "Tamil Nadu",
            district: k.district || k.buyer_district || k.partner_district || k.farm_district || "",
            village: k.village || k.farm_village || "",
            address: k.address || k.buyer_address || "",
            farmName: k.farm_name || "",
            farmSizeAcres: k.farm_size_acres || 0,
            landUnit: k.land_unit || "acres",
            cropsGrown: k.crops_grown || "",
            businessName: k.business_name || "",
            buyerType: k.buyer_type || "",
            buyerTypeOther: k.buyer_type_other || "",
            businessRegNo: k.business_reg_no || "",
            gstin: k.gstin || "",
            vehicleCategory: k.vehicle_category || "",
            vehicleType: k.vehicle_type || "",
            vehicleTypeOther: k.vehicle_type_other || "",
            vehicleSpecs: k.vehicle_specs || "",
            vehiclePlate: k.plate_number || "",
            capacityKg: k.capacity_kg || 0,
            hasColdChain: k.has_cold_chain === 1 || k.has_cold_chain === true,
            drivingLicence: k.driving_licence || "",
            rcNumber: k.rc_number || "",
            insurance: k.insurance || "",
            permitNumber: k.permit_number || "",
            availabilityHours: k.availability_hours || "",
            supportCallStatus: k.support_call_status || "PENDING",
            supportCallRating: k.support_call_rating || null,
            assignedReviewerId: k.assigned_reviewer_id || "",
            assignedReviewerRole: k.assigned_reviewer_role || "",
            verificationRoute: k.verification_route || null,
            correctionFields: Array.isArray(k.correction_fields) ? k.correction_fields : [],
            rejectionReason: k.kyc_rejection_reason || k.rejection_reason || "",
            documents: Array.isArray(k.documents) ? k.documents : [],
            reviews: Array.isArray(k.reviews) ? k.reviews : [],
            isSample: k.is_sample === 1,
            createdAt: (k.created_at || "").slice(0, 10),
            createdAtFull: k.created_at || ""
          };
        });
        this.kycQueue = this._sortPriorityUsers(this.kycQueue);
      }
      if (val(17)) this.roleMatrix = val(17);
      this.lastSyncAt = new Date().toISOString();

      const statusLabelMap = {
        DEMAND_POSTED: "Posted",
        ACCEPTED: "Accepted",
        PARTNER_ASSIGNED: "Assigned",
        READY_FOR_PICKUP: "Ready Pickup",
        IN_TRANSIT: "In Transit",
        DELIVERED: "Delivered",
        SETTLED: "Settled",
        CANCELLED: "Cancelled",
        DISPUTED: "Disputed"
      };

      const liveOrders = val(2);
      if (Array.isArray(liveOrders)) {
        this.orders = liveOrders.map(o => {
          const stCode = (o.status || "").toUpperCase();
          const amt = Number(o.total_amount || 0);
          return {
            orderId: o.order_number || o.id,
            id: o.id,
            status: statusLabelMap[stCode] || o.status || "Posted",
            lifecycleStatus: stCode,
            farmer: o.farmer_name || "Awaiting Farmer",
            farmerId: o.farmer_id || "",
            farmerLocation: o.pickup_location_name || "Regional Farm",
            pickupLat: o.pickup_lat || 10.5844,
            pickupLng: o.pickup_lng || 77.2476,
            buyer: o.buyer_name || "Buyer",
            buyerId: o.buyer_id || "",
            deliveryAddress: o.drop_location_name || "Regional Mandi",
            dropLat: o.drop_lat || 11.0089,
            dropLng: o.drop_lng || 76.9532,
            driver: o.partner_name || (o.fulfillment_mode === "branch_a_pickup" ? "Direct Farm Pickup" : "Awaiting Assignment"),
            deliveryPartnerId: o.delivery_partner_id || "",
            vehicleType: o.fulfillment_mode === "branch_a_pickup" ? "Buyer Direct Pickup" : "KisanAI Logistics",
            crop: o.crop_name || "Produce",
            cropTamil: o.crop_name_ta || "",
            cropHindi: o.crop_name_hi || "",
            qty: `${o.quantity} ${o.unit || "kg"}`,
            rate: `₹${o.agreed_price}/${o.unit || "kg"}`,
            gross: `₹${amt.toLocaleString("en-IN")}`,
            rawAmount: amt,
            subtotal: Number(o.produce_total || 0),
            deliveryFee: Number(o.delivery_fee || 0),
            pickupOtp: o.pickup_otp || "-",
            deliveryOtp: o.delivery_otp || "-",
            paymentStatus: o.payment_status || "ESCROW_RESERVED",
            createdAt: o.created_at,
            updatedAt: o.updated_at
          };
        });
      }

      if (Array.isArray(val(3))) this.listings = val(3);
      if (Array.isArray(val(4))) this.demands = val(4);
      if (Array.isArray(val(5))) this.auctions = val(5);
      if (Array.isArray(val(6))) this.pools = val(6);

      const livePayouts = val(7);
      if (Array.isArray(livePayouts)) {
        this.payouts = livePayouts.map(p => ({
          id: p.id,
          name: p.user_name || p.user_id,
          role: p.user_role,
          amount: `₹${Number(p.amount).toLocaleString("en-IN")}`,
          rawAmount: Number(p.amount),
          method: p.payout_method,
          target: p.upi_id || p.bank_account || "Bank/UPI",
          status: p.status === "PROCESSED" || p.status === "APPROVED" ? "Approved" : "Pending",
          rawStatus: p.status,
          time: (p.requested_at || "").slice(0, 16).replace("T", " ")
        }));
      }

      const liveRecon = val(8);
      if (Array.isArray(liveRecon)) this.reconciliationRows = liveRecon;

      const liveDisputes = val(9);
      if (Array.isArray(liveDisputes)) {
        this.disputes = liveDisputes.map(d => ({
          id: d.id,
          orderId: d.order_number || d.order_id,
          complainant: d.raised_by_name || d.buyer_name || "Complainant",
          against: d.partner_name || d.farmer_name || "Counterparty",
          category: "Order Dispute",
          reason: d.reason,
          evidence: d.resolution_notes || "Attached order telemetry & ledger record",
          claimAmount: `₹${Number(d.resolution_amount || d.total_amount || 0).toLocaleString("en-IN")}`,
          status: d.status === "RESOLVED" ? "Resolved" : "Open",
          time: (d.created_at || "").slice(0, 16).replace("T", " ")
        }));
      }

      const liveTickets = val(10);
      if (Array.isArray(liveTickets)) {
        this.supportTickets = liveTickets.map(t => ({
          id: t.ticket_number || t.id,
          rawId: t.id,
          user: `${t.user_name || t.user_id} (${t.user_role})`,
          userId: t.user_id,
          subject: t.subject,
          description: t.description,
          category: t.category,
          priority: t.priority,
          status: t.status,
          slaMinutes: t.priority === "URGENT" ? 15 : 45,
          messages: (t.messages && t.messages.length > 0)
            ? t.messages.map(m => ({
                sender: m.sender_role === "staff" ? "Support Specialist" : (t.user_name || m.sender_id),
                role: m.sender_role,
                time: (m.timestamp || "").slice(11, 16),
                text: m.message
              }))
            : [{ sender: t.user_name || t.user_id, role: t.user_role, time: (t.created_at || "").slice(11, 16), text: t.description }]
        }));
      }

      if (Array.isArray(val(11))) this.qualityScans = val(11);
      if (Array.isArray(val(12))) this.qualityCorrections = val(12);

      const liveAudit = val(13);
      if (Array.isArray(liveAudit)) {
        this.auditLogs = liveAudit.map(a => ({
          id: a.id,
          timestamp: (a.timestamp || "").slice(0, 19).replace("T", " "),
          actor: (a.actor_role || "SYSTEM").toUpperCase(),
          actorName: a.actor_id,
          action: a.action,
          target: a.target_entity,
          details: a.details,
          prevHash: a.prev_hash,
          blockHash: a.curr_hash
        }));
      }

      const liveFraud = val(14);
      if (liveFraud && Array.isArray(liveFraud.flagged_accounts)) {
        this.fraudFlags = liveFraud.flagged_accounts;
      }

      const liveCrops = val(15);
      if (Array.isArray(liveCrops) && liveCrops.length > 0) {
        this.crops = liveCrops.map(c => ({
          id: c.id,
          name: c.name_en,
          ta: c.name_ta,
          hi: c.name_hi,
          cat: c.category,
          unit: c.unit,
          mandi: c.base_mandi_price,
          direct: c.direct_price
        }));
      }

      if (!Array.isArray(liveKycQueue)) {
        this.kycQueue = this.users.filter(u => u.role !== "staff");
      }

      this.isLiveConnected = true;
      this.lastSyncError = null;
      return true;
    } catch (e) {
      this.isLiveConnected = false;
      this.lastSyncError = e.message || String(e);
      if (this.kycQueue.length === 0) {
        this.kycQueue = this.users.filter(u => u.role !== "staff");
      }
      return false;
    }
  }

  _isPendingVerificationStatus(kycStatus) {
    return ["pending", "under_review", "correction_required"].includes(String(kycStatus || "").toLowerCase());
  }

  getRoleKpiData(roleId) {
    const ov = this.liveOverview;
    const t = (k, fallback) => (window.kisanI18n && window.kisanI18n.t(k) !== k) ? window.kisanI18n.t(k) : (fallback || k);
    const kycSource = (this.kycQueue && this.kycQueue.length > 0) ? this.kycQueue : this.users.filter(u => u.role !== "staff");
    const pendingKycCount = ov
      ? (Number(ov.pending_kyc || 0) + Number(ov.under_review_kyc || 0) + Number(ov.correction_required_kyc || 0)) || Number(ov.pending_kyc || 0)
      : kycSource.filter(u => this._isPendingVerificationStatus(u.kycStatus)).length;
    const settledGmv = ov ? ov.settled_gmv : this.orders.filter(o => ["Delivered", "Settled"].includes(o.status)).reduce((s, o) => s + (o.rawAmount || 0), 0);
    const inTransit = ov ? ov.in_transit_orders : this.orders.filter(o => o.status === "In Transit").length;
    const openTickets = ov ? ov.open_tickets : this.supportTickets.filter(t => t.status !== "RESOLVED").length;
    const openDisputes = ov ? ov.open_disputes : this.disputes.filter(d => d.status !== "Resolved").length;

    switch (roleId) {
      case "super_admin":
        return [
          { title: t("gmv_title", "Settled GMV (Zero Commission)"), value: `₹${Number(settledGmv).toLocaleString("en-IN")}`, delta: `${ov?.total_orders ?? this.orders.length} Total Orders`, positive: true, icon: "nav_finance" },
          { title: t("total_farmers_title", "Registered Farmers"), value: `${ov ? (ov.total_farmers ?? this.users.filter(u => u.role === "farmer").length) : this.users.filter(u => u.role === "farmer").length}`, delta: `${ov ? (ov.total_buyers ?? this.users.filter(u => u.role === "buyer").length) : this.users.filter(u => u.role === "buyer").length} Buyers · ${ov ? (ov.total_partners ?? this.users.filter(u => u.role === "partner").length) : this.users.filter(u => u.role === "partner").length} Partners`, positive: true, icon: "nav_users" },
          { title: t("cv_pass_title", "AI Quality Pass Rate"), value: `${ov ? ov.quality_pass_rate : 100}%`, delta: `${this.qualityScans.length} Audited Scans`, positive: true, icon: "nav_quality" },
          { title: t("pending_kyc_title", "Pending Verifications"), value: `${pendingKycCount}`, delta: t("verification_centre_title", "Verification Centre"), positive: pendingKycCount === 0, icon: "nav_kyc" }
        ];
      case "ops_manager":
        return [
          { title: t("active_fleet_title", "Active Logistics Fleet"), value: `${inTransit} ${t("status_transit", "In Transit")}`, delta: `${ov ? ov.active_fleet : this.users.filter(u => u.role === "partner").length} Fleet Vehicles`, positive: true, icon: "nav_fleet" },
          { title: t("nav_buyer_partner_kyc", "Buyer & Partner Approvals"), value: `${kycSource.filter(u => (u.role === "buyer" || u.role === "partner") && this._isPendingVerificationStatus(u.kycStatus)).length}`, delta: t("verification_centre_title", "Ops Verification"), positive: false, icon: "nav_kyc" },
          { title: t("active_orders_title", "Active Orders"), value: `${ov ? (ov.active_orders ?? inTransit) : inTransit}`, delta: `${this.auctions.filter(a => a.status === "LIVE").length} Live Auctions`, positive: true, icon: "nav_orders" },
          { title: t("nav_disputes", "Disputes & Mediation"), value: `${openDisputes}`, delta: "Logistics Mediation", positive: openDisputes === 0, icon: "nav_disputes" }
        ];
      case "support_agent":
        return [
          { title: t("nav_support", "Support Inbox & SLA"), value: `${openTickets}`, delta: "Live Queue", positive: openTickets === 0, icon: "nav_support" },
          { title: t("nav_partner_calls", "Partner Call Verification"), value: `${kycSource.filter(u => u.role === "partner" && u.supportCallStatus === "PENDING").length}`, delta: t("support_call_required_notice", "Call Log Required"), positive: false, icon: "nav_kyc" },
          { title: t("nav_disputes", "Disputes & Mediation"), value: `${openDisputes}`, delta: "Order Mediation", positive: openDisputes === 0, icon: "nav_disputes" },
          { title: t("nav_orders", "Orders & Lifecycle"), value: `${this.orders.length}`, delta: "Lookup Ready", positive: true, icon: "nav_orders" }
        ];
      case "quality_officer":
        return [
          { title: t("crop_rules_title", "AGMARK Crop & Grading Rules"), value: `${this.crops.length}`, delta: "AGMARK Rules", positive: true, icon: "nav_catalogue" },
          { title: t("nav_quality", "Quality Oversight"), value: `${this.qualityCorrections.filter(q => q.status === "PENDING_REVIEW").length}`, delta: "HITL Queue", positive: false, icon: "nav_quality" },
          { title: t("cv_pass_title", "AI Quality Pass Rate"), value: `${ov ? ov.quality_pass_rate : 100}%`, delta: `${this.qualityScans.length} Recorded Scans`, positive: true, icon: "nav_quality" },
          { title: t("reefer_active_title", "Cold Chain Active"), value: `${this.pools.length}`, delta: "Shared Cold Chain", positive: true, icon: "nav_fleet" }
        ];
      case "finance_officer":
        return [
          { title: t("gmv_title", "Settled GMV (Zero Commission)"), value: `₹${Number(settledGmv).toLocaleString("en-IN")}`, delta: "0% Platform Cut", positive: true, icon: "nav_finance" },
          { title: t("pending_payouts_title", "Pending Payout Amount"), value: `₹${Number(ov ? ov.pending_payout_amount : 0).toLocaleString("en-IN")}`, delta: `${this.payouts.filter(p => p.status === "Pending").length} Pending UTR`, positive: false, icon: "nav_finance" },
          { title: t("reconciliation_title", "Reconciled Orders"), value: `${this.reconciliationRows.length}`, delta: "Double-Entry Verified", positive: true, icon: "nav_audit" },
          { title: t("escrow_held_title", "Escrow Held Amount"), value: `₹${Number(ov ? (ov.escrow_held_amount || 0) : 0).toLocaleString("en-IN")}`, delta: "Produce 0% GST", positive: true, icon: "nav_executive" }
        ];
      case "ai_review":
      case "field_officer":
        const farmerPending = kycSource.filter(u => u.role === "farmer" && this._isPendingVerificationStatus(u.kycStatus)).length;
        const farmerApproved = kycSource.filter(u => u.role === "farmer" && u.kycStatus === "approved").length;
        return [
          { title: t("pending_kyc_title", "Pending Verifications"), value: `${farmerPending}`, delta: "Land Patta & GPS", positive: farmerPending === 0, icon: "nav_kyc" },
          { title: t("total_farmers_title", "Verified Farmers"), value: `${farmerApproved}`, delta: t("status_approved", "Approved"), positive: true, icon: "nav_audit" },
          { title: t("total_partners_title", "Delivery Partners"), value: `${kycSource.filter(u => u.role === "partner").length}`, delta: "RC & DL Tracked", positive: true, icon: "nav_fleet" },
          { title: t("refresh_data", "Backend Sync"), value: this.isLiveConnected ? "LIVE" : "OFFLINE", delta: (this.backendHealth.data_mode || "sample").toUpperCase(), positive: this.isLiveConnected, icon: "nav_fleet" }
        ];
      default:
        return [];
    }
  }

  // ============================================================
  // AUTHORITATIVE BACKEND MUTATIONS
  // ============================================================

  async kycReviewAction(uid, payload = {}) {
    const res = await this._apiFetch(`/api/v1/kyc/${encodeURIComponent(uid)}/review`, {
      method: "POST",
      body: JSON.stringify(payload)
    });
    await this.syncWithBackend();
    return res;
  }

  async approveKyc(uid, notes = "Verified and approved by KisanAI operations officer.") {
    return await this.kycReviewAction(uid, { action: "APPROVE", reason: notes, notes });
  }

  async rejectKyc(uid, reason) {
    return await this.kycReviewAction(uid, {
      action: "REJECT",
      reason: reason || "Document verification failed",
      notes: reason || "Document verification failed"
    });
  }

  async needsInfoKyc(uid, reason, correctionFields = []) {
    return await this.kycReviewAction(uid, {
      action: "CORRECTION_REQUIRED",
      reason: reason || "Additional clarity requested.",
      notes: reason || "Additional clarity requested.",
      correction_fields: Array.isArray(correctionFields) ? correctionFields : []
    });
  }

  async logPartnerSupportCall(uid, outcome, rating, notes) {
    await this._apiFetch(`/api/v1/kyc/${encodeURIComponent(uid)}/support-call`, {
      method: "POST",
      body: JSON.stringify({ call_outcome: outcome, rating: Number(rating), notes: notes || "Call verified." })
    });
    await this.syncWithBackend();
    return true;
  }

  async releasePayout(payoutId, utr) {
    await this._apiFetch(`/api/v1/admin/payouts/${encodeURIComponent(payoutId)}/release`, {
      method: "POST",
      body: JSON.stringify({ utr })
    });
    await this.syncWithBackend();
    return true;
  }

  async reassignDriver(orderId, partnerId) {
    await this._apiFetch(`/api/v1/orders/${encodeURIComponent(orderId)}/assign`, {
      method: "POST",
      body: JSON.stringify({ partner_id: partnerId, actor_id: "staff_ops", actor_role: "staff" })
    });
    await this.syncWithBackend();
    return true;
  }

  async resolveDispute(disputeId, actionType, notes) {
    await this._apiFetch(`/api/v1/disputes/${encodeURIComponent(disputeId)}/resolve`, {
      method: "POST",
      body: JSON.stringify({ action_type: actionType, notes: notes || "Resolved on mediation desk." })
    });
    await this.syncWithBackend();
    return true;
  }

  async confirmQualityGrade(corrId, grade) {
    await this._apiFetch(`/api/v1/quality/corrections/${encodeURIComponent(corrId)}/review`, {
      method: "POST",
      body: JSON.stringify({ final_grade: grade, status: "APPROVED" })
    });
    await this.syncWithBackend();
    return true;
  }

  async replyTicket(ticketId, messageText) {
    await this._apiFetch(`/api/v1/support/tickets/${encodeURIComponent(ticketId)}/reply`, {
      method: "POST",
      body: JSON.stringify({ sender_id: "staff_support", sender_role: "staff", message: messageText })
    });
    await this.syncWithBackend();
    return true;
  }

  async verifyAuditChain() {
    return await this._apiFetch("/api/v1/admin/audit/verify");
  }

  async resetDemoData() {
    if (this._demoResetInFlight) {
      throw new Error("A demo reset operation is already running.");
    }
    if (this.isProductionRealMode()) {
      throw new Error("Demo reset is permanently locked in Production / Real Data Mode.");
    }
    this._demoResetInFlight = true;
    try {
      const res = await this._apiFetch("/api/v1/admin/reset-demo", { method: "POST" });
      await this.syncWithBackend();
      return res;
    } finally {
      this._demoResetInFlight = false;
    }
  }

  initRealtime(onDataUpdated = null) {
    if (typeof onDataUpdated === "function") {
      this._realtimeSubscribers.push(onDataUpdated);
    }
    const notifyUpdate = (changed, newUsersDelta = 0) => {
      this._realtimeSubscribers.forEach(fn => {
        try {
          fn(changed, newUsersDelta);
        } catch (_) {}
      });
      if (this._realtimeSubscribers.length === 0 && window.renderActiveWorkspace) {
        window.renderActiveWorkspace();
      }
    };

    const runPollOrEventSync = async () => {
      if (document && document.hidden) return;
      const prevSig = this._computeDataSignature();
      const prevUserCount = (this.users || []).filter(u => u.role !== "staff").length;
      await this.syncWithBackend();
      const nextSig = this._computeDataSignature();
      const nextUserCount = (this.users || []).filter(u => u.role !== "staff").length;
      const changed = prevSig !== nextSig;
      const delta = Math.max(0, nextUserCount - prevUserCount);
      if (changed) {
        notifyUpdate(true, delta);
      }
    };

    if (!this._realtimeInitialized) {
      this._realtimeInitialized = true;
      const base = this.getApiBaseUrl();
      try {
        const source = new EventSource(`${base}/api/v1/realtime/stream`);
        const onEvt = async () => {
          await runPollOrEventSync();
        };
        source.addEventListener("user_registered", onEvt);
        source.addEventListener("verification_resubmitted", onEvt);
        source.addEventListener("demo_reset", onEvt);
        source.addEventListener("order_updated", onEvt);
        source.addEventListener("demand_created", onEvt);
        source.addEventListener("kyc_updated", onEvt);
        source.addEventListener("ticket_created", onEvt);
        source.addEventListener("sos_alert", onEvt);
      } catch (_) {}

      // Reliable periodic polling fallback (works on serverless/Vercel and across proxy drops)
      if (!this._pollIntervalId) {
        this._pollIntervalId = setInterval(() => {
          runPollOrEventSync().catch(() => {});
        }, 8000);
      }
    }
  }
}

window.kisanDataStore = new KisanDataStore();
