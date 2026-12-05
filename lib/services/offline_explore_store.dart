import 'dart:math';

/// Local sample-mode store used ONLY when the user explicitly taps
/// "Quick Demo / Explore without login" while the cloud backend is unreachable
/// or when previewing an existing Firebase login while the cloud server is offline.
class OfflineExploreStore {
  OfflineExploreStore._() {
    _seedInitialData();
  }

  static final OfflineExploreStore instance = OfflineExploreStore._();

  final List<Map<String, dynamic>> _crops = [
    {
      'id': 'crop_tomato',
      'name_en': 'Tomato',
      'name_ta': 'தக்காளி',
      'name_hi': 'टमाटर',
      'category': 'Vegetables',
      'unit': 'kg',
      'base_mandi_price': 28.0,
      'direct_price': 36.0,
    },
    {
      'id': 'crop_onion',
      'name_en': 'Onion',
      'name_ta': 'வெங்காயம்',
      'name_hi': 'प्याज',
      'category': 'Vegetables',
      'unit': 'kg',
      'base_mandi_price': 32.0,
      'direct_price': 42.0,
    },
    {
      'id': 'crop_potato',
      'name_en': 'Potato',
      'name_ta': 'உருளைக்கிழங்கு',
      'name_hi': 'आलू',
      'category': 'Vegetables',
      'unit': 'kg',
      'base_mandi_price': 24.0,
      'direct_price': 30.0,
    },
    {
      'id': 'crop_banana',
      'name_en': 'Banana (Robusta)',
      'name_ta': 'வாழை',
      'name_hi': 'केला',
      'category': 'Fruits',
      'unit': 'kg',
      'base_mandi_price': 34.0,
      'direct_price': 44.0,
    },
    {
      'id': 'crop_coconut',
      'name_en': 'Coconut',
      'name_ta': 'தேங்காய்',
      'name_hi': 'नारियल',
      'category': 'Plantation',
      'unit': 'piece',
      'base_mandi_price': 22.0,
      'direct_price': 28.0,
    },
    {
      'id': 'crop_turmeric',
      'name_en': 'Turmeric (Salem)',
      'name_ta': 'மஞ்சள்',
      'name_hi': 'हल्दी',
      'category': 'Spices',
      'unit': 'kg',
      'base_mandi_price': 115.0,
      'direct_price': 138.0,
    },
  ];

  late List<Map<String, dynamic>> _listings;
  late List<Map<String, dynamic>> _orders;
  late List<Map<String, dynamic>> _auctions;
  late List<Map<String, dynamic>> _pools;
  late List<Map<String, dynamic>> _notifications;
  late List<Map<String, dynamic>> _tickets;
  double _walletBalance = 14250.0;

  void _seedInitialData() {
    final now = DateTime.now().toIso8601String();
    _listings = [
      {
        'id': 'lst_demo_001',
        'farmer_id': 'demo_farmer_01',
        'farmer_name': 'Demo Farmer',
        'farmer_phone': '+919876543210',
        'crop_id': 'crop_tomato',
        'crop_name': 'Tomato',
        'crop_category': 'Vegetables',
        'variety': 'Nadu Hybrid',
        'quantity': 450.0,
        'price': 36.0,
        'unit': 'kg',
        'base_mandi_price': 28.0,
        'direct_price': 36.0,
        'location_id': 'loc_udumalpet',
        'location_name': 'Udumalpet',
        'district': 'Tiruppur',
        'quality_grade': 'Grade A',
        'certificate_id': 'CERT-DEMO-901',
        'lot_id': 'LOT-TN-901',
        'description': 'Fresh farmgate red tomatoes graded today morning.',
        'is_available': 1,
        'status': 'AVAILABLE',
        'created_at': now,
      },
      {
        'id': 'lst_demo_002',
        'farmer_id': 'demo_farmer_01',
        'farmer_name': 'Demo Farmer',
        'farmer_phone': '+919876543210',
        'crop_id': 'crop_onion',
        'crop_name': 'Onion',
        'crop_category': 'Vegetables',
        'variety': 'Bellary Red',
        'quantity': 600.0,
        'price': 42.0,
        'unit': 'kg',
        'base_mandi_price': 32.0,
        'direct_price': 42.0,
        'location_id': 'loc_udumalpet',
        'location_name': 'Udumalpet',
        'district': 'Tiruppur',
        'quality_grade': 'Grade A',
        'certificate_id': 'CERT-DEMO-902',
        'lot_id': 'LOT-TN-902',
        'description': 'Cured dry skin onions ready for bulk dispatch.',
        'is_available': 1,
        'status': 'AVAILABLE',
        'created_at': now,
      },
      {
        'id': 'lst_demo_003',
        'farmer_id': 'frm_pollachi_02',
        'farmer_name': 'Arunmozhi Farms',
        'farmer_phone': '+919842201122',
        'crop_id': 'crop_coconut',
        'crop_name': 'Coconut',
        'crop_category': 'Plantation',
        'variety': 'Pollachi Tall',
        'quantity': 1200.0,
        'price': 28.0,
        'unit': 'piece',
        'base_mandi_price': 22.0,
        'direct_price': 28.0,
        'location_id': 'loc_pollachi',
        'location_name': 'Pollachi',
        'district': 'Coimbatore',
        'quality_grade': 'Grade A',
        'certificate_id': 'CERT-DEMO-903',
        'lot_id': 'LOT-TN-903',
        'description': 'Dehusked heavy mature Pollachi coconuts.',
        'is_available': 1,
        'status': 'AVAILABLE',
        'created_at': now,
      },
      {
        'id': 'lst_demo_004',
        'farmer_id': 'frm_theni_03',
        'farmer_name': 'Selvam Gardens',
        'farmer_phone': '+919443308811',
        'crop_id': 'crop_banana',
        'crop_name': 'Banana (Robusta)',
        'crop_category': 'Fruits',
        'variety': 'G9 Grand Naine',
        'quantity': 800.0,
        'price': 44.0,
        'unit': 'kg',
        'base_mandi_price': 34.0,
        'direct_price': 44.0,
        'location_id': 'loc_theni',
        'location_name': 'Theni',
        'district': 'Theni',
        'quality_grade': 'Grade A',
        'certificate_id': 'CERT-DEMO-904',
        'lot_id': 'LOT-TN-904',
        'description': 'Uniform green export bunches suitable for reefer transit.',
        'is_available': 1,
        'status': 'AVAILABLE',
        'created_at': now,
      },
    ];

    _orders = [
      {
        'id': 'DEM-DEMO-2001',
        'order_number': 'DEM-DEMO-2001',
        'buyer_id': 'demo_buyer_01',
        'buyer_name': 'Demo Retail Buyer',
        'buyer_phone': '+919876543211',
        'farmer_id': null,
        'farmer_name': null,
        'crop_id': 'crop_tomato',
        'crop_name': 'Tomato',
        'unit': 'kg',
        'quantity': 200.0,
        'agreed_price': 36.0,
        'produce_total': 7200.0,
        'delivery_fee': 420.0,
        'total_amount': 7620.0,
        'status': 'DEMAND_POSTED',
        'escrow_status': 'Escrow Held',
        'fulfillment_mode': 'branch_b_partner',
        'delivery_mode': 'delivery_partner',
        'cold_chain_required': true,
        'pickup_location_name': 'Udumalpet',
        'drop_location_name': 'Ukkadam Agro Hub, Coimbatore',
        'pickup_lat': 10.5855,
        'pickup_lng': 77.2492,
        'drop_lat': 10.9925,
        'drop_lng': 76.9614,
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      },
      {
        'id': 'ORD-DEMO-1001',
        'order_number': 'ORD-DEMO-1001',
        'buyer_id': 'demo_buyer_01',
        'buyer_name': 'Demo Retail Buyer',
        'buyer_phone': '+919876543211',
        'farmer_id': 'demo_farmer_01',
        'farmer_name': 'Demo Farmer',
        'farmer_phone': '+919876543210',
        'delivery_partner_id': 'demo_partner_01',
        'partner_name': 'Demo Delivery Partner',
        'partner_phone': '+919876543212',
        'vehicle_type': 'Tata Ace Reefer',
        'vehicle_number': 'TN-38-BZ-4412',
        'crop_id': 'crop_onion',
        'crop_name': 'Onion',
        'unit': 'kg',
        'quantity': 150.0,
        'agreed_price': 42.0,
        'produce_total': 6300.0,
        'delivery_fee': 360.0,
        'total_amount': 6660.0,
        'status': 'PARTNER_ASSIGNED',
        'escrow_status': 'Escrow Locked',
        'fulfillment_mode': 'branch_b_partner',
        'delivery_mode': 'delivery_partner',
        'cold_chain_required': false,
        'pickup_location_name': 'Udumalpet Organic Farm',
        'drop_location_name': 'Gandhipuram Central Market',
        'pickup_lat': 10.5855,
        'pickup_lng': 77.2492,
        'drop_lat': 11.0168,
        'drop_lng': 76.9558,
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      },
      {
        'id': 'ORD-DEMO-1002',
        'order_number': 'ORD-DEMO-1002',
        'buyer_id': 'demo_buyer_01',
        'buyer_name': 'Demo Retail Buyer',
        'buyer_phone': '+919876543211',
        'farmer_id': 'demo_farmer_01',
        'farmer_name': 'Demo Farmer',
        'farmer_phone': '+919876543210',
        'delivery_partner_id': 'demo_partner_01',
        'partner_name': 'Demo Delivery Partner',
        'crop_id': 'crop_coconut',
        'crop_name': 'Coconut',
        'unit': 'piece',
        'quantity': 300.0,
        'agreed_price': 28.0,
        'produce_total': 8400.0,
        'delivery_fee': 0.0,
        'total_amount': 8400.0,
        'status': 'DELIVERED',
        'escrow_status': 'Settled',
        'fulfillment_mode': 'branch_a_direct',
        'delivery_mode': 'buyer_self_pickup',
        'cold_chain_required': false,
        'pickup_location_name': 'Udumalpet Farm Gate',
        'drop_location_name': 'Direct Buyer Self-Pickup',
        'pickup_lat': 10.5855,
        'pickup_lng': 77.2492,
        'drop_lat': 10.5855,
        'drop_lng': 77.2492,
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      },
      {
        'id': 'ORD-DEMO-1003',
        'order_number': 'ORD-DEMO-1003',
        'buyer_id': 'demo_buyer_01',
        'buyer_name': 'Demo Retail Buyer',
        'buyer_phone': '+919876543211',
        'farmer_id': 'frm_pollachi_02',
        'farmer_name': 'Arunmozhi Farms',
        'farmer_phone': '+919842201122',
        'crop_id': 'crop_banana',
        'crop_name': 'Banana (Robusta)',
        'unit': 'kg',
        'quantity': 220.0,
        'agreed_price': 44.0,
        'produce_total': 9680.0,
        'delivery_fee': 450.0,
        'total_amount': 10130.0,
        'status': 'ACCEPTED',
        'escrow_status': 'Escrow Locked',
        'fulfillment_mode': 'branch_b_partner',
        'delivery_mode': 'delivery_partner',
        'cold_chain_required': true,
        'pickup_location_name': 'Pollachi Farm Gate',
        'drop_location_name': 'Ukkadam Market Hub',
        'pickup_lat': 10.6589,
        'pickup_lng': 77.0087,
        'drop_lat': 10.9925,
        'drop_lng': 76.9614,
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      },
    ];

    final ends = DateTime.now().add(const Duration(hours: 6)).toIso8601String();
    _auctions = [
      {
        'id': 'AUC-DEMO-3001',
        'auction_number': 'AUC-3001',
        'farmer_id': 'demo_farmer_01',
        'farmer_name': 'Demo Farmer',
        'crop_id': 'crop_tomato',
        'name_en': 'Tomato',
        'variety': 'Grade A',
        'mode': 'ASCENDING',
        'status': 'LIVE',
        'quantity_kg': 500.0,
        'unit': 'kg',
        'quality_grade': 'Grade A',
        'start_price': 30.0,
        'live_price': 35.5,
        'current_bid': 35.5,
        'min_price': 30.0,
        'bid_count': 4,
        'location_name': 'Udumalpet',
        'starts_at': now,
        'ends_at': ends,
        'created_at': now,
      },
      {
        'id': 'AUC-DEMO-3002',
        'auction_number': 'AUC-3002',
        'farmer_id': 'frm_pollachi_02',
        'farmer_name': 'Arunmozhi Farms',
        'crop_id': 'crop_turmeric',
        'name_en': 'Turmeric (Salem)',
        'variety': 'Finger Grade A',
        'mode': 'DUTCH',
        'status': 'LIVE',
        'quantity_kg': 250.0,
        'unit': 'kg',
        'quality_grade': 'Grade A',
        'start_price': 145.0,
        'live_price': 132.0,
        'current_bid': 132.0,
        'min_price': 118.0,
        'bid_count': 0,
        'location_name': 'Pollachi',
        'starts_at': now,
        'ends_at': ends,
        'created_at': now,
      },
    ];

    _pools = [
      {
        'id': 'POOL-DEMO-1',
        'corridor_name': 'Udumalpet -> Ukkadam Cold Chain',
        'pickup_hub': 'Udumalpet',
        'drop_hub': 'Ukkadam Market, Coimbatore',
        'vehicle_type': 'Tata Ace Reefer 2.2T',
        'departure_window': 'Today 05:30 PM',
        'capacity_kg': 2200.0,
        'used_kg': 1150.0,
        'cost_per_kg': 1.8,
        'status': 'OPEN',
      },
      {
        'id': 'POOL-DEMO-2',
        'corridor_name': 'Pollachi -> Gandhipuram Morning Express',
        'pickup_hub': 'Pollachi',
        'drop_hub': 'Gandhipuram Agro Yard',
        'vehicle_type': 'Ashok Leyland Dost 1.5T',
        'departure_window': 'Tomorrow 06:00 AM',
        'capacity_kg': 1500.0,
        'used_kg': 650.0,
        'cost_per_kg': 1.5,
        'status': 'OPEN',
      },
    ];

    _notifications = [
      {
        'id': 'notif_demo_1',
        'title': 'Sample Explore Mode Active',
        'message': 'Browsing KisanAI sample farm, market, and logistics preview while cloud server is offline.',
        'category': 'system',
        'is_read': 0,
        'created_at': now,
      },
      {
        'id': 'notif_demo_2',
        'title': 'New Buyer Demand Near Udumalpet',
        'message': '200 kg Tomato demand posted at Rs. 36/kg (Escrow verified).',
        'category': 'order',
        'is_read': 0,
        'created_at': now,
      },
    ];

    _tickets = [];
  }

  Map<String, dynamic> buildSampleUser({
    required String role,
    String? phone,
    String? name,
  }) {
    final normalizedRole = role == 'delivery' ? 'delivery_partner' : role;
    final cleanPhone = (phone != null && phone.trim().isNotEmpty)
        ? phone.trim()
        : (normalizedRole == 'buyer'
            ? '+919876543211'
            : (normalizedRole == 'delivery_partner' ? '+919876543212' : '+919876543210'));

    final uid = normalizedRole == 'buyer'
        ? 'demo_buyer_01'
        : (normalizedRole == 'delivery_partner' ? 'demo_partner_01' : 'demo_farmer_01');

    final resolvedName = (name != null && name.trim().isNotEmpty)
        ? name.trim()
        : (normalizedRole == 'buyer'
            ? 'Demo Retail Buyer'
            : (normalizedRole == 'delivery_partner' ? 'Demo Delivery Partner' : 'Demo Farmer'));

    return {
      'id': uid,
      'name': resolvedName,
      'phone': cleanPhone,
      'email': '${cleanPhone.replaceAll(RegExp(r'[^0-9]'), '')}@kisanai.app',
      'role': normalizedRole,
      'kyc_status': 'APPROVED',
      'is_verified': 1,
      'phone_verified': 1,
      'is_active': 1,
      'application_ref': 'APP-DEMO-001',
      'preferred_language': 'en',
      'farm_village': 'Udumalpet',
      'farm_district': 'Tiruppur',
      'district': 'Tiruppur',
      'trust_score': 94,
      'wallet_balance': _walletBalance,
      'profile': {
        'farm_name': 'Udumalpet Green Demo Farm',
        'district': 'Tiruppur',
        'village': 'Udumalpet',
        'vehicle_type': 'Tata Ace Reefer',
        'vehicle_number': 'TN-38-BZ-4412',
        'driving_licence': 'TN38-2026-DEMO',
        'is_available': true,
        'current_lat': 10.5855,
        'current_lng': 77.2492,
        'total_deliveries': 18,
        'today_deliveries': 2,
        'in_progress_deliveries': 1,
        'rating': 4.9,
      },
      'documents': [
        {'doc_type': 'AADHAAR', 'masked_number': 'XXXX-8821', 'status': 'APPROVED'},
      ],
    };
  }

  dynamic handleRequest(
    String method,
    String path, {
    Map<String, dynamic>? body,
    Map<String, dynamic>? currentUser,
  }) {
    final cleanPath = path.split('?').first;
    final query = path.contains('?') ? Uri.splitQueryString(path.split('?').last) : <String, String>{};
    final now = DateTime.now().toIso8601String();
    final uid = currentUser?['id']?.toString() ?? 'demo_farmer_01';

    if (cleanPath.startsWith('/api/v1/users/')) {
      if (method == 'GET') {
        return currentUser ?? buildSampleUser(role: 'farmer');
      }
      if (method == 'PUT' && currentUser != null && body != null) {
        final profile = Map<String, dynamic>.from(currentUser['profile'] as Map? ?? {});
        profile.addAll(body);
        if (body.containsKey('is_online')) {
          profile['is_available'] = body['is_online'] == true;
        }
        currentUser['profile'] = profile;
        return {'status': 'updated', 'user': currentUser};
      }
      if (method == 'POST') {
        return {'status': 'uploaded', 'kyc_status': 'APPROVED'};
      }
    }

    if (cleanPath == '/api/v1/config/vehicle-options') {
      return {'options': []};
    }

    if (cleanPath == '/api/v1/auth/resubmit-verification' && method == 'POST') {
      final updated = Map<String, dynamic>.from(currentUser ?? buildSampleUser(role: 'farmer'));
      updated['kyc_status'] = 'PENDING_VERIFICATION';
      return {'status': 'success', 'kyc_status': 'PENDING_VERIFICATION', 'user': updated};
    }

    if (cleanPath == '/api/v1/crops') {
      return _crops;
    }

    if (cleanPath.startsWith('/api/v1/crops/') && cleanPath.endsWith('/mandi')) {
      final crop = _crops.first;
      return {
        'crop': crop['name_en'],
        'mandi_price': crop['base_mandi_price'],
        'direct_price': crop['direct_price'],
        'market': 'Coimbatore APMC (Sample)',
      };
    }

    if (cleanPath == '/api/v1/listings' && method == 'GET') {
      final farmerId = query['farmer_id'];
      final includePaused = query['include_paused'] == 'true';
      return _listings.where((item) {
        if (!includePaused && item['status'] == 'PAUSED') return false;
        if (farmerId != null && farmerId.isNotEmpty && item['farmer_id'] != farmerId) return false;
        return true;
      }).toList();
    }

    if (cleanPath == '/api/v1/listings' && method == 'POST' && body != null) {
      final cropMatch = _crops.firstWhere(
        (c) =>
            c['id'] == body['crop_id'] ||
            c['name_en'].toString().toLowerCase() == body['crop_id'].toString().toLowerCase(),
        orElse: () => _crops.first,
      );
      final id = 'lst_demo_${100 + Random().nextInt(900)}';
      final created = {
        'id': id,
        'farmer_id': uid,
        'farmer_name': currentUser?['name'] ?? 'Demo Farmer',
        'farmer_phone': currentUser?['phone'] ?? '+919876543210',
        'crop_id': cropMatch['id'],
        'crop_name': cropMatch['name_en'],
        'crop_category': cropMatch['category'],
        'variety': body['variety'] ?? '',
        'quantity': body['quantity'] ?? 100.0,
        'price': body['price'] ?? cropMatch['direct_price'],
        'unit': body['unit'] ?? cropMatch['unit'],
        'base_mandi_price': cropMatch['base_mandi_price'],
        'direct_price': cropMatch['direct_price'],
        'location_id': body['location_id'] ?? 'loc_udumalpet',
        'location_name': 'Udumalpet',
        'district': 'Tiruppur',
        'quality_grade': body['quality_grade'] ?? 'Grade A',
        'certificate_id': body['certificate_id'] ?? 'CERT-DEMO-NEW',
        'lot_id': body['lot_id'] ?? 'LOT-DEMO-NEW',
        'description': body['description'] ?? 'Added in Sample Explore mode',
        'is_available': 1,
        'status': 'AVAILABLE',
        'created_at': now,
      };
      _listings.insert(0, created);
      return created;
    }

    if (cleanPath.startsWith('/api/v1/listings/')) {
      final lid = cleanPath.split('/').last;
      final idx = _listings.indexWhere((e) => e['id'] == lid);
      if (method == 'PUT' && idx != -1 && body != null) {
        _listings[idx] = {..._listings[idx], ...body};
        if (body.containsKey('status')) {
          _listings[idx]['is_available'] = body['status'] == 'AVAILABLE' ? 1 : 0;
        }
        return _listings[idx];
      }
      if (method == 'DELETE' && idx != -1) {
        _listings.removeAt(idx);
        return {'status': 'deleted'};
      }
    }

    if (cleanPath == '/api/v1/demands' && method == 'GET') {
      return _orders.where((o) => o['status'] == 'DEMAND_POSTED').toList();
    }

    if (cleanPath == '/api/v1/orders/demand' && method == 'POST' && body != null) {
      final qty = (body['quantity'] as num?)?.toDouble() ?? 100.0;
      final price = (body['target_price'] as num?)?.toDouble() ?? 35.0;
      final fee = body['delivery_mode'] == 'buyer_self_pickup' ? 0.0 : 350.0;
      final id = 'DEM-DEMO-${2000 + Random().nextInt(999)}';
      final created = {
        'id': id,
        'order_number': id,
        'buyer_id': uid,
        'buyer_name': currentUser?['name'] ?? 'Demo Retail Buyer',
        'farmer_id': null,
        'crop_id': body['crop_id'] ?? 'crop_tomato',
        'crop_name': body['crop_id']?.toString() ?? 'Tomato',
        'unit': 'kg',
        'quantity': qty,
        'agreed_price': price,
        'produce_total': qty * price,
        'delivery_fee': fee,
        'total_amount': (qty * price) + fee,
        'status': 'DEMAND_POSTED',
        'escrow_status': 'Escrow Held',
        'fulfillment_mode': body['delivery_mode'] == 'buyer_self_pickup' ? 'branch_a_direct' : 'branch_b_partner',
        'delivery_mode': body['delivery_mode'] ?? 'delivery_partner',
        'cold_chain_required': body['cold_chain_required'] ?? false,
        'pickup_location_name': 'Udumalpet',
        'drop_location_name': 'Coimbatore Hub',
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      };
      _orders.insert(0, created);
      return {'status': 'created', 'order': created};
    }

    if (cleanPath == '/api/v1/orders/checkout' && method == 'POST' && body != null) {
      final items = (body['items'] as List?) ?? [];
      final firstItem = items.isNotEmpty ? Map<String, dynamic>.from(items.first as Map) : <String, dynamic>{};
      final qty = (firstItem['quantity'] as num?)?.toDouble() ?? 50.0;
      final price = (firstItem['price'] as num?)?.toDouble() ?? 36.0;
      final isDirect = body['fulfillment_mode'] == 'branch_a_direct';
      final fee = isDirect ? 0.0 : 280.0;
      final id = 'ORD-DEMO-${1100 + Random().nextInt(899)}';
      final created = {
        'id': id,
        'order_number': id,
        'buyer_id': uid,
        'buyer_name': currentUser?['name'] ?? 'Demo Retail Buyer',
        'farmer_id': firstItem['farmer_id'] ?? 'demo_farmer_01',
        'farmer_name': firstItem['farmer_name'] ?? 'Demo Farmer',
        'crop_id': firstItem['product_id'] ?? 'crop_tomato',
        'crop_name': firstItem['name'] ?? 'Tomato',
        'unit': 'kg',
        'quantity': qty,
        'agreed_price': price,
        'produce_total': qty * price,
        'delivery_fee': fee,
        'total_amount': (qty * price) + fee,
        'status': 'ACCEPTED',
        'escrow_status': 'Escrow Locked',
        'fulfillment_mode': body['fulfillment_mode'] ?? 'branch_b_partner',
        'delivery_address': body['delivery_address'] ?? 'Coimbatore Central',
        'pickup_location_name': 'Udumalpet',
        'drop_location_name': body['delivery_address'] ?? 'Coimbatore Hub',
        'delivery_otp': '4821',
        'pickup_otp': '1923',
        'created_at': now,
      };
      _orders.insert(0, created);
      return {'status': 'success', 'orders': [created], 'order': created};
    }

    if (cleanPath == '/api/v1/orders' && method == 'GET') {
      return _orders;
    }

    if (cleanPath.startsWith('/api/v1/orders/')) {
      final segs = cleanPath.split('/');
      if (segs.length >= 5) {
        final oid = segs[4];
        final action = segs.length > 5 ? segs[5] : '';
        final idx = _orders.indexWhere((o) => o['id'] == oid);
        if (method == 'GET' && action.isEmpty) {
          return {'order': idx != -1 ? _orders[idx] : _orders.first, 'events': []};
        }
        if (idx != -1 && method == 'POST') {
          if (action == 'accept' || action == 'respond') {
            _orders[idx]['farmer_id'] = uid;
            _orders[idx]['farmer_name'] = currentUser?['name'] ?? 'Demo Farmer';
            _orders[idx]['status'] = 'ACCEPTED';
          } else if (action == 'assign') {
            _orders[idx]['delivery_partner_id'] = body?['partner_id'] ?? 'demo_partner_01';
            _orders[idx]['partner_name'] = currentUser?['name'] ?? 'Demo Delivery Partner';
            _orders[idx]['status'] = 'PARTNER_ASSIGNED';
          } else if (action == 'status') {
            _orders[idx]['status'] = body?['status'] ?? _orders[idx]['status'];
          } else if (action == 'handover') {
            final otp = body?['otp']?.toString().trim() ?? '';
            if (otp != '4821' && otp != (_orders[idx]['delivery_otp']?.toString() ?? '4821')) {
              return {'status': 'failed', 'detail': 'Incorrect handover OTP (Sample demo OTP is 4821)'};
            }
            _orders[idx]['status'] = 'DELIVERED';
            _orders[idx]['escrow_status'] = 'Settled';
          }
          return {'status': 'ok', 'order': _orders[idx]};
        }
      }
    }

    if (cleanPath.startsWith('/api/v1/demands/') && cleanPath.endsWith('/respond') && method == 'POST') {
      final oid = cleanPath.split('/')[4];
      final idx = _orders.indexWhere((o) => o['id'] == oid);
      if (idx != -1) {
        _orders[idx]['farmer_id'] = uid;
        _orders[idx]['farmer_name'] = currentUser?['name'] ?? 'Demo Farmer';
        _orders[idx]['status'] = 'ACCEPTED';
        return {'status': 'accepted', 'order': _orders[idx]};
      }
    }

    if (cleanPath == '/api/v1/deliveries/available') {
      return _orders
          .where((o) => o['status'] == 'ACCEPTED' || o['status'] == 'DEMAND_POSTED')
          .toList();
    }

    if (cleanPath == '/api/v1/deliveries/partners') {
      return [
        {
          'id': 'demo_partner_01',
          'name': 'Ramesh Kumar',
          'phone': '+919876543212',
          'vehicle_type': 'Tata Ace Reefer',
          'plate_number': 'TN-38-BZ-4412',
          'rating': 4.9,
          'is_available': 1,
        },
        {
          'id': 'par_demo_02',
          'name': 'Karthik V',
          'phone': '+919843112233',
          'vehicle_type': 'Eicher Cold Chain 3T',
          'plate_number': 'TN-37-AK-1180',
          'rating': 4.8,
          'is_available': 1,
        },
      ];
    }

    if (cleanPath.startsWith('/api/v1/deliveries/') && cleanPath.endsWith('/telematics')) {
      return {'status': 'logged', 'alert': false};
    }

    if (cleanPath.startsWith('/api/v1/wallets/')) {
      if (cleanPath.endsWith('/withdraw') && method == 'POST') {
        final amt = (body?['amount'] as num?)?.toDouble() ?? 0.0;
        _walletBalance = max(0.0, _walletBalance - amt);
        return {'status': 'requested', 'balance': _walletBalance};
      }
      return {
        'user_id': uid,
        'balance': _walletBalance,
        'pending_escrow': 3200.0,
        'total_earned': 38600.0,
        'transactions': [
          {
            'id': 'tx_demo_1',
            'type': 'ESCROW_RELEASE',
            'amount': 8400.0,
            'description': 'Settlement for ORD-DEMO-1002 (Coconut)',
            'created_at': now,
          },
          {
            'id': 'tx_demo_2',
            'type': 'ESCROW_RELEASE',
            'amount': 5850.0,
            'description': 'Settlement for Pollachi Tomato Lot',
            'created_at': now,
          },
        ],
      };
    }

    if (cleanPath == '/api/v1/quality/scan') {
      final defect = (body?['defect_percentage'] as num?)?.toDouble() ?? 1.5;
      final rot = (body?['rot_percentage'] as num?)?.toDouble() ?? 0.0;
      final grade = (rot > 0.0 || defect > 12.0)
          ? 'Reject'
          : (defect <= 2.0 ? 'Grade A' : (defect <= 6.0 ? 'Grade B' : 'Grade C'));
      return {
        'certificate_id': 'CERT-DEMO-${100 + Random().nextInt(900)}',
        'lot_number': 'LOT-DEMO-${100 + Random().nextInt(900)}',
        'grade': grade,
        'photo_hash': 'dhash_demo_sample_88a41f',
        'qr_url': 'https://harish7273.github.io/KisanLinkAI/#/verify/LOT-DEMO-901',
        'status': 'PASSED',
      };
    }

    if (cleanPath == '/api/v1/quality/corrections') {
      return {'status': 'recorded'};
    }

    if (cleanPath == '/api/v1/auctions' && method == 'GET') {
      return _auctions;
    }

    if (cleanPath == '/api/v1/auctions' && method == 'POST' && body != null) {
      final id = 'AUC-DEMO-${3100 + Random().nextInt(899)}';
      final created = {
        'id': id,
        'auction_number': id,
        'farmer_id': uid,
        'farmer_name': currentUser?['name'] ?? 'Demo Farmer',
        'crop_id': body['crop_id'] ?? 'crop_tomato',
        'name_en': body['crop_name'] ?? 'Fresh Produce',
        'mode': body['mode'] ?? 'ASCENDING',
        'status': 'LIVE',
        'quantity_kg': body['quantity_kg'] ?? 100.0,
        'unit': 'kg',
        'quality_grade': body['quality_grade'] ?? 'Grade A',
        'start_price': body['start_price'] ?? 30.0,
        'live_price': body['start_price'] ?? 30.0,
        'current_bid': body['start_price'] ?? 30.0,
        'bid_count': 0,
        'location_name': 'Udumalpet',
        'created_at': now,
      };
      _auctions.insert(0, created);
      return created;
    }

    if (cleanPath.startsWith('/api/v1/auctions/') && method == 'POST') {
      final aid = cleanPath.split('/')[4];
      final idx = _auctions.indexWhere((a) => a['id'] == aid);
      if (idx != -1) {
        if (cleanPath.endsWith('/bid')) {
          final amt = (body?['amount'] as num?)?.toDouble() ??
              ((_auctions[idx]['current_bid'] as num).toDouble() + 1.0);
          _auctions[idx]['current_bid'] = amt;
          _auctions[idx]['live_price'] = amt;
          _auctions[idx]['bid_count'] = ((_auctions[idx]['bid_count'] as num?)?.toInt() ?? 0) + 1;
        } else if (cleanPath.endsWith('/buy-now')) {
          _auctions[idx]['status'] = 'ENDED';
        }
        return {'status': 'ok', 'auction': _auctions[idx]};
      }
    }

    if (cleanPath == '/api/v1/pools') {
      return _pools;
    }

    if (cleanPath.startsWith('/api/v1/pools/') && cleanPath.endsWith('/join')) {
      return {'status': 'joined', 'booking_id': 'PB-DEMO-1'};
    }

    if (cleanPath.startsWith('/api/v1/notifications/')) {
      if (cleanPath.endsWith('/read') && method == 'POST') {
        return {'status': 'read'};
      }
      return _notifications;
    }

    if (cleanPath == '/api/v1/support/tickets') {
      if (method == 'POST' && body != null) {
        final t = {'id': 'TKT-DEMO-${_tickets.length + 1}', ...body, 'status': 'OPEN', 'created_at': now};
        _tickets.insert(0, t);
        return t;
      }
      return _tickets;
    }

    if (cleanPath == '/api/v1/support/sos') {
      return {'status': 'dispatched', 'ticket_id': 'SOS-DEMO-1'};
    }

    if (cleanPath == '/api/v1/sync/batch') {
      return {'results': []};
    }

    return {'status': 'ok'};
  }
}
