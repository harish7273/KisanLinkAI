# KisanAI: Direct Farm-to-Buyer Agro-Commerce & Cold-Chain Logistics Platform

[![Flutter](https://img.shields.io/badge/Flutter-3.x-02569B?logo=flutter&logoColor=white)](https://flutter.dev)
[![Dart](https://img.shields.io/badge/Dart-3.x-0175C2?logo=dart&logoColor=white)](https://dart.dev)
[![Firebase](https://img.shields.io/badge/Firebase-Firestore-FFCA28?logo=firebase&logoColor=black)](https://firebase.google.com)
[![OpenStreetMap](https://img.shields.io/badge/Maps-OpenStreetMap-7EBC6F?logo=openstreetmap&logoColor=white)](https://www.openstreetmap.org)
[![Commission](https://img.shields.io/badge/Platform%20Commission-0%25%20to%20Farmer-22C55E)](#)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## Table of Contents
1. [Overview & Vision: Why "KisanAI"?](#1-overview--vision-why-kisanai)
2. [The 3-Sided Ecosystem](#2-the-3-sided-ecosystem)
3. [The 5-Step Shared Workflow](#3-the-5-step-shared-workflow)
4. [AI Quality Assaying & Statistical Crate Sampling](#4-ai-quality-assaying--statistical-crate-sampling)
5. [Anti-Fraud & "Crate Topping" Prevention](#5-anti-fraud--crate-topping-prevention)
6. [Financial Architecture & Automated Money Splitting](#6-financial-architecture--automated-money-splitting)
7. [Cash on Delivery (COD) & Floating Cash Management](#7-cash-on-delivery-cod--floating-cash-management)
8. [Maps, Navigation & GPS Sanitization](#8-maps-navigation--gps-sanitization)
9. [Tech Stack & Architecture](#9-tech-stack--architecture)
10. [Getting Started](#10-getting-started)

---

## 1. Overview & Vision: Why "KisanAI"?

Traditional agricultural supply chains in India force smallholder farmers to lose **30% to 40%** of their hard-earned produce value to physical middlemen, commission agents (*dalals*), grading rejections, and delayed 15-day credit cycles.

**KisanAI** fuses India's agricultural backbone (**Kisan**) with modern computational intelligence (**AI**):
* **"Kisan" (Farmer-Centricity):** Eliminates predatory middlemen. 100% of produce earnings are credited directly to the farmer's wallet with **0% platform commission**.
* **"AI" (Accessible Intelligence):** Powers voice search in **Tamil, Hindi, and English** for rural accessibility, intelligent market pricing, computer vision quality assaying, and smart logistics vehicle matching.

---

## 2. The 3-Sided Ecosystem

KisanAI seamlessly coordinates three distinct mobile interfaces in real time through the unified FastAPI backend and shared database:

| Stakeholder | Role in Ecosystem | Key Capabilities |
| :--- | :--- | :--- |
| **Buyer** | Wholesalers, retail vendors, institutions, end-buyers | Post bulk crop demands, track live GPS deliveries, inspect certified quality, direct farmer chat. |
| **Farmer** | Independent growers, FPOs, agricultural cooperatives | Accept broadcast demands, manage orders, direct farm gate sales, instant wallet cashouts via UPI/Bank. |
| **Delivery Partner** | Commercial agro-logistics fleet (Tata Ace Reefer, Bolero) | Cold-chain dispatch, 3-point produce damage inspection, doorstep OTP verification, trip earnings. |

---

## 3. The 5-Step Shared Workflow

```mermaid
flowchart TD
    subgraph Step1 ["Step 1: Buyer Posts Demand"]
        B1[Buyer Defines Crop, Volume e.g. 500kg & Price] --> B2{Fulfillment Method}
        B2 -->|Branch A| B3[Direct Farm Pickup - ₹0 Fee]
        B2 -->|Branch B| B4[KisanAI Delivery Partner - Reefer/Bolero]
        B3 & B4 --> B5[Broadcast to Unified API]
    end

    subgraph Step2 ["Step 2: Farmer Evaluates & Accepts"]
        B5 --> F1[Farmer Views Real-Time Demand Feed]
        F1 --> F2[Farmer Taps 'Accept Buyer Demand']
    end

    subgraph Step3 ["Step 3: Fulfillment Decision Fork"]
        F2 --> ForkCheck{Is Branch A or B?}
        ForkCheck -->|Branch A| F3[Status: 'Ready for Farm Pickup']
        ForkCheck -->|Branch B| D1[Auto-Assign Nearest Qualified Partner]
        D1 --> D2[Status: 'Partner Assigned' -> 'Pickup in Progress']
    end

    subgraph Step4 ["Step 4: Inspection & OTP Handover"]
        F3 --> FA1[Buyer Arrives at Farm Gate]
        FA1 --> FA2[Farmer Verifies 4-Digit Buyer Handover OTP]
        D2 --> FB1[Driver Arrives at Farm Gate]
        FB1 --> FB2[Zero-Damage Quality Checklist]
        FB2 --> FB3[In Transit with Live OpenStreetMap GPS]
        FB3 --> FB4[Driver Verifies 4-Digit Delivery OTP at Doorstep]
    end

    subgraph Step5 ["Step 5: Instant Split Settlement"]
        FA2 --> S1[100% Produce Earnings Credited to Farmer Wallet]
        FB4 --> S2[Produce to Farmer + Logistics Fee to Driver]
        S1 & S2 --> S3[Payout Ledger Recorded • 0% Middleman Cut]
    end
```

### Fulfillment Decision Fork:
* **Branch A (Direct Farm Gate Pickup):**
  * Buyer travels directly to the farm.
  * **Zero delivery fees (₹0).** 100% of produce money goes to the farmer.
  * Verified via 4-digit buyer handover OTP at the farm gate.
* **Branch B (Integrated Logistics):**
  * Automatically matches vehicle capability to produce sensitivity:
    * **Tata Ace Reefer:** Active cold-chain refrigeration for perishables (tomatoes, berries).
    * **Mahindra Bolero Maxi Truck:** High payload ambient transit for bulk grains and bananas.

---

## 4. AI Quality Assaying & Statistical Crate Sampling

### How does the system grade 500 kg (~5,000 tomatoes)?
Neither humans nor machines scan thousands of tomatoes individually. KisanAI uses **Statistical Batch Sampling** (the industry-standard method used by clinical pathology and certified assayers):

1. **Representative Sampling:**
   * 500 kg tomatoes = **25 crates** (20 kg each).
   * 3 random crates are sampled (e.g., Crate #1, #12, and #25).
2. **Computer Vision Scan (YOLO / MobileNet):**
   * A single overhead photograph captures ~60 tomatoes on an inspection surface.
   * Analyzes:
     * **Color & Ripeness Index:** HSV spectrum (% uniform red vs breaker vs green).
     * **Size Uniformity (Caliber):** Millimeter diameter distribution (55mm–70mm for Grade A).
     * **Surface Blemishes:** Detects fungal spots, skin cuts, rot, or insect damage.
3. **Objective Digital Certification:**
   * Generates an unalterable digital quality score (e.g., *94.2% Grade A Certification*), preventing mandi middlemen from falsely claiming high-grade produce is defective.

---

## 5. Anti-Fraud & "Crate Topping" Prevention

**"Crate Topping"** is the traditional fraud where bad produce is hidden beneath a top layer of good produce. KisanAI completely eliminates this vulnerability through 4 structural layers:

1. **Random Core Sampling:** The driver selects an internal crate from the middle or bottom of the truck and tilts it into an inspection tray, exposing the bottom fruit.
2. **Mathematical Size-Disparity Checks:** The AI measures diameter variance. If Grade B tomatoes (38mm) are mixed into Grade A (65mm), the variance spikes, automatically downgrading the lot to *Mixed Grade B*.
3. **The Escrow & OTP Gate:** The farmer is **not paid upon loading**. Money stays locked in Escrow until the buyer unloads at destination. If bad produce was hidden, the buyer **refuses to provide the 4-digit OTP**, pausing settlement.
4. **Farmer Public Trust Score:** Repeat quality disputes lower the farmer's public rating (★ 1 to 5), revoking priority wholesale broadcasting privileges.

---

## 6. Financial Architecture & Automated Money Splitting

KisanAI uses an **RBI-compliant Escrow Model** similar to ride-hailing and food-delivery networks:

```
[Buyer Total Payment] ──► [KisanAI Digital Escrow Vault]
                                    │
               (Handover OTP Verified + Zero-Damage Inspection)
                                    │
           ┌────────────────────────┴────────────────────────┐
           ▼                                                 ▼
[Farmer Digital Wallet]                           [Driver Digital Wallet]
100% Produce Value                                100% Logistics Fee
(0% Platform Middleman Cut)                       (Instant Cashout via UPI)
```

### Real-World Example (500 kg Tomatoes):
* Produce Cost: **₹14,000**
* Logistics Trip Fee: **₹500**
* Total Buyer Payment: **₹14,500**
* **Step 5 Settlement Split:**
  * **Farmer receives:** **₹14,000** (Full produce price, 0% platform commission).
  * **Driver receives:** **₹425** (85% net fare after 15% platform aggregation cut).
  * **Platform Company revenue:** **₹75** (from logistics aggregation).

---

## 7. Cash on Delivery (COD) & Floating Cash Management

Carrying ₹14,000 to ₹1,00,000 in paper currency on highway routes creates theft risks. KisanAI handles COD through 3 safe channels:

1. **Dynamic Doorstep QR ("Digital COD"):** The driver presents a dynamic UPI QR code on arrival. The buyer scans via GPay/PhonePe directly into Escrow, unlocking the delivery OTP.
2. **Farm Gate Direct Cash (Branch A):** The buyer pays cash directly into the farmer's hands at the farm gate. Zero driver intermediary.
3. **Floating Cash Threshold & App Lock (For small physical cash collections):**
   * If a driver collects physical cash, their digital wallet balance becomes negative:
     $$\text{Wallet} = \text{Trip Fare} - \text{Cash Collected}$$
   * If the negative balance exceeds the **Floating Cash Limit (e.g. ₹8,000)**, the driver app **locks automatically**.
   * The driver cannot accept new orders until they remit the cash back via UPI or a bank Cash Deposit Machine (CDM).

---

## 8. Maps, Navigation & GPS Sanitization

* **OpenStreetMap Integration:** Standard OSM raster tiles (`tile.openstreetmap.org`) replace watermarked proprietary basemaps.
* **Geographic Sanitizer (`LocationDirectoryService`):**
  * Android emulators default to Mountain View, CA (`37.42, -122.08`), causing artificial 17,908 km overseas glitches.
  * `LocationDirectoryService.sanitize()` detects coordinates outside India and snaps them to verified Tamil Nadu agro hubs.
* **Realistic Road Circuity Modeling:**
  * Applies a `1.285x` highway circuity factor over straight-line haversine distance.
  * Accurately calculates real regional routes:
    * **Udumalpet $\to$ Ukkadam:** **~71.5 km** (ETA: ~107 mins @ 40 km/h).
    * **Pollachi $\to$ Gandhipuram:** **~44.0 km** (ETA: ~66 mins).

---

## 9. Tech Stack & Architecture

* **Mobile App:** [Flutter](https://flutter.dev) (v3.x), Dart (lib/) — Role-separated Farmer, Buyer, and 4-step Delivery Partner registrations (12 configurable vehicle types + Other custom spec), VerificationStatusScreen w/ correction resubmission, EN/TA/HI support.
* **Admin Operations Website:** Zero-build SaaS SPA (dmin-web/) with Chart.js real-data visualizations, Verification Centre (7 lifecycle tabs, multi-filter queue, watermarked doc review drawer), strict RBAC + Production Lock, full EN/TA/HI support, Light/Dark themes, and guarded Demo Reset modal.
* **Unified Backend & Database:** FastAPI (kisan_backend/) + SQLite/PostgreSQL with SHA-256 hash-chained audit logs, role-gated KYC workflow (DRAFT -> OTP_PENDING -> PHONE_VERIFIED -> PENDING_VERIFICATION -> UNDER_REVIEW -> CORRECTION_REQUIRED / APPROVED / REJECTED / SUSPENDED), and demo/real isolation.
* **Maps & GIS:** [flutter_map](https://pub.dev/packages/flutter_map) (OpenStreetMap), [latlong2](https://pub.dev/packages/latlong2), [geolocator](https://pub.dev/packages/geolocator)
* **Multilingual:** Complete trilingual translation engine (LanguageService + dmin-web/js/i18n.js) verified across English, Tamil, and Hindi.

See [KISANAI_IMPLEMENTATION_PROGRESS.md](KISANAI_IMPLEMENTATION_PROGRESS.md) for the complete staff role/permission matrix, verification workflow diagram, API changelog, multilingual audit, demo reset verification, and release test summary.

---

## 10. Getting Started

### 1. Unified Backend
`ash
cp .env.example .env
pip install -r requirements-api.txt
python -m kisan_backend.seed  # sample mode only
python -m uvicorn kisan_backend.main:app --host 0.0.0.0 --port 8000
`

### 2. Admin Operations Website
`ash
cd admin-web
python server.py 8080
`

### 3. Mobile Application
`ash
flutter pub get
flutter analyze --no-fatal-warnings --no-fatal-infos lib test
flutter test --no-pub
flutter build apk --release --target-platform android-arm64
`

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
