import 'dart:async';
import 'dart:convert';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

import '../constants/api_config.dart';
import '../models/order_model.dart';
import 'offline_explore_store.dart';

class KisanApiException implements Exception {
  final int statusCode;
  final String message;
  final bool isGatewayOrUnreachable;

  KisanApiException(
    this.statusCode,
    this.message, {
    this.isGatewayOrUnreachable = false,
  });

  @override
  String toString() => message;
}

class KisanApiService {
  KisanApiService._();
  static final KisanApiService instance = KisanApiService._();

  static const String _tokenKey = 'kisanai_jwt_token';
  static const String _userKey = 'kisanai_user_profile';
  static const String _serverUrlKey = 'kisanai_server_url';
  static const String _offlineExploreKey = 'kisanai_offline_explore';

  String? _token;
  Map<String, dynamic>? _currentUser;
  String? _resolvedBaseUrl;
  bool _isOfflineExplore = false;

  final ValueNotifier<Map<String, dynamic>?> userNotifier =
      ValueNotifier<Map<String, dynamic>?>(null);
  final ValueNotifier<bool> isBackendOnlineNotifier = ValueNotifier<bool>(false);
  final ValueNotifier<String> dataModeNotifier = ValueNotifier<String>('sample');
  bool smsConfigured = false;
  bool get isRealMode => dataModeNotifier.value == 'real';

  String? get token => _token;
  Map<String, dynamic>? get currentUser => _currentUser;
  String get currentUserId => _currentUser?['id']?.toString() ?? '';
  String get currentUserName => _currentUser?['name']?.toString() ?? '';
  String get currentUserRole => _currentUser?['role']?.toString() ?? '';
  String get currentUserPhone => _currentUser?['phone']?.toString() ?? '';
  String get kycStatus => _currentUser?['kyc_status']?.toString() ?? 'DRAFT';
  String get applicationRef => _currentUser?['application_ref']?.toString() ?? '';
  bool get isPhoneVerified =>
      _currentUser?['phone_verified'] == 1 || _currentUser?['phone_verified'] == true;
  bool get isActive =>
      _currentUser?['is_active'] != 0 &&
      _currentUser?['is_active'] != false &&
      kycStatus != 'SUSPENDED';
  bool get isVerified => kycStatus == 'APPROVED' && isActive;
  bool get isLoggedIn =>
      ((_token != null && _token!.isNotEmpty) || _isOfflineExplore) &&
      _currentUser != null;
  bool get isOfflineExplore => _isOfflineExplore;
  String get currentBaseUrl =>
      _resolvedBaseUrl ?? ApiConfig.customBackendUrl ?? ApiConfig.hostedCloudApiUrl;

  Future<void> initialize() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      _token = prefs.getString(_tokenKey);
      _isOfflineExplore = prefs.getBool(_offlineExploreKey) ?? false;
      var savedUrl = prefs.getString(_serverUrlKey);
      if (savedUrl == 'https://kisanlinkai-backend.onrender.com') {
        await prefs.remove(_serverUrlKey);
        savedUrl = null;
      }
      if (savedUrl != null && savedUrl.isNotEmpty) {
        ApiConfig.customBackendUrl = savedUrl;
        _resolvedBaseUrl = savedUrl;
      } else {
        _resolvedBaseUrl = ApiConfig.hostedCloudApiUrl;
      }
      final rawUser = prefs.getString(_userKey);
      if (rawUser != null && rawUser.isNotEmpty) {
        _currentUser = jsonDecode(rawUser) as Map<String, dynamic>;
        userNotifier.value = _currentUser;
      }
      unawaited(probeAndRefresh());
    } catch (e) {
      debugPrint('[KisanApiService] Init error: $e');
    }
  }

  Future<void> probeAndRefresh() async {
    await resolveBaseUrl();
    if (!_isOfflineExplore && isLoggedIn && currentUserId.isNotEmpty) {
      try {
        await refreshCurrentUser();
      } catch (_) {}
    }
  }

  Future<bool> setCustomServerUrl(String url) async {
    final cleaned = url.trim().replaceAll(RegExp(r'/+$'), '');
    isBackendOnlineNotifier.value = false;
    final prefs = await SharedPreferences.getInstance();
    if (cleaned.isEmpty) {
      await prefs.remove(_serverUrlKey);
      ApiConfig.customBackendUrl = null;
      _resolvedBaseUrl = null;
    } else {
      await prefs.setString(_serverUrlKey, cleaned);
      ApiConfig.customBackendUrl = cleaned;
      _resolvedBaseUrl = cleaned;
    }
    await resolveBaseUrl(forceProbe: true);
    return isBackendOnlineNotifier.value;
  }

  Future<String> resolveBaseUrl({bool forceProbe = false}) async {
    if (!forceProbe && _resolvedBaseUrl != null && isBackendOnlineNotifier.value) {
      return _resolvedBaseUrl!;
    }

    for (final candidate in ApiConfig.candidateBackendUrls) {
      try {
        final res = await http
            .get(Uri.parse('$candidate/health'))
            .timeout(const Duration(seconds: 20));
        if (res.statusCode == 200) {
          final body = jsonDecode(res.body) as Map<String, dynamic>;
          if (body['brand'] != 'KisanAI' ||
              body['status'] != 'healthy' ||
              body['db_ready'] != true) {
            continue;
          }
          _resolvedBaseUrl = candidate;
          isBackendOnlineNotifier.value = true;
          dataModeNotifier.value = body['data_mode']?.toString() ?? 'sample';
          smsConfigured = body['sms_configured'] == true;
          return candidate;
        }
      } catch (_) {}
    }

    isBackendOnlineNotifier.value = false;
    return _resolvedBaseUrl ?? ApiConfig.customBackendUrl ?? ApiConfig.hostedCloudApiUrl;
  }

  Map<String, String> _headers() {
    final headers = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (_token != null && _token!.isNotEmpty) {
      headers['Authorization'] = 'Bearer $_token';
    }
    return headers;
  }

  Future<dynamic> _request(
    String method,
    String path, {
    Map<String, dynamic>? body,
    Duration timeout = const Duration(seconds: 25),
    bool bypassOfflineExplore = false,
  }) async {
    if (!bypassOfflineExplore && _isOfflineExplore) {
      return OfflineExploreStore.instance.handleRequest(
        method,
        path,
        body: body,
        currentUser: _currentUser,
      );
    }

    final base = await resolveBaseUrl();
    if (!isBackendOnlineNotifier.value) {
      throw KisanApiException(
        0,
        'KisanAI backend or database unavailable at $base. Check Server URL or retry.',
        isGatewayOrUnreachable: true,
      );
    }
    final uri = Uri.parse('$base$path');
    late http.Response res;

    try {
      switch (method) {
        case 'GET':
          res = await http.get(uri, headers: _headers()).timeout(timeout);
          break;
        case 'POST':
          res = await http
              .post(uri, headers: _headers(), body: jsonEncode(body ?? {}))
              .timeout(timeout);
          break;
        case 'PUT':
          res = await http
              .put(uri, headers: _headers(), body: jsonEncode(body ?? {}))
              .timeout(timeout);
          break;
        case 'DELETE':
          res = await http.delete(uri, headers: _headers()).timeout(timeout);
          break;
        default:
          throw ArgumentError('Unsupported HTTP method $method');
      }
    } catch (e) {
      isBackendOnlineNotifier.value = false;
      throw KisanApiException(
        0,
        'Unable to reach KisanAI server ($base). Please check internet or configure Server URL.',
        isGatewayOrUnreachable: true,
      );
    }

    dynamic decoded;
    try {
      decoded = res.body.isNotEmpty ? jsonDecode(res.body) : null;
    } catch (_) {
      decoded = res.body;
    }

    final isJsonMap = decoded is Map;
    if (!isJsonMap && (res.statusCode == 404 || res.statusCode >= 502)) {
      isBackendOnlineNotifier.value = false;
      throw KisanApiException(
        res.statusCode,
        'KisanAI cloud server is unavailable at $base (HTTP ${res.statusCode}). Please check Server URL or retry.',
        isGatewayOrUnreachable: true,
      );
    }

    isBackendOnlineNotifier.value = true;

    if (res.statusCode < 200 || res.statusCode >= 300) {
      final detail = isJsonMap ? (decoded['detail']?.toString() ?? res.body) : res.body;
      throw KisanApiException(
        res.statusCode,
        detail.trim().isEmpty ? 'Server returned HTTP ${res.statusCode}' : detail,
      );
    }
    return decoded;
  }

  Future<void> _saveSession(
    String token,
    Map<String, dynamic> user, {
    bool offlineExplore = false,
  }) async {
    _token = token;
    _currentUser = user;
    _isOfflineExplore = offlineExplore;
    userNotifier.value = user;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_tokenKey, token);
    await prefs.setString(_userKey, jsonEncode(user));
    await prefs.setBool(_offlineExploreKey, offlineExplore);
  }

  Future<void> logout() async {
    _token = null;
    _currentUser = null;
    _isOfflineExplore = false;
    userNotifier.value = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_tokenKey);
    await prefs.remove(_userKey);
    await prefs.remove(_offlineExploreKey);
  }

  Future<Map<String, dynamic>> startOfflineExploreSession({
    required String role,
    String? phone,
    String? name,
  }) async {
    final user = OfflineExploreStore.instance.buildSampleUser(
      role: role,
      phone: phone,
      name: name,
    );
    await _saveSession('offline_sample_explore_token', user, offlineExplore: true);
    dataModeNotifier.value = 'sample';
    return user;
  }

  Future<Map<String, dynamic>> exploreWithoutLogin({
    required String role,
    String? phone,
    String? name,
  }) async {
    final normalizedRole = role == 'delivery' ? 'delivery_partner' : role;
    final demoPhone = phone ??
        (normalizedRole == 'buyer'
            ? '9876543211'
            : (normalizedRole == 'delivery_partner' ? '9876543212' : '9876543210'));
    final demoName = name ??
        (normalizedRole == 'buyer'
            ? 'Demo Retail Buyer'
            : (normalizedRole == 'delivery_partner' ? 'Demo Delivery Partner' : 'Demo Farmer'));

    try {
      final data = await verifyOtp(
        phone: demoPhone,
        otp: '123456',
        role: normalizedRole,
        name: demoName,
      );
      return {'offline': false, 'user': data['user']};
    } on KisanApiException catch (e) {
      if (!e.isGatewayOrUnreachable &&
          e.statusCode == 403 &&
          e.message.toLowerCase().contains('real')) {
        rethrow;
      }
      final user = await startOfflineExploreSession(
        role: normalizedRole,
        phone: demoPhone,
        name: demoName,
      );
      return {'offline': true, 'user': user};
    } catch (_) {
      final user = await startOfflineExploreSession(
        role: normalizedRole,
        phone: demoPhone,
        name: demoName,
      );
      return {'offline': true, 'user': user};
    }
  }

  // ============================================================
  // AUTHENTICATION & REGISTRATION
  // ============================================================

  Future<Map<String, dynamic>> sendOtp({
    required String phone,
    required String role,
  }) async {
    final res = await _request(
      'POST',
      '/api/v1/auth/otp/send',
      body: {
        'phone': phone.trim(),
        'role': role,
      },
      bypassOfflineExplore: true,
    );
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> checkRegistrationOtp({
    required String phone,
    required String otp,
    required String role,
  }) async {
    final res = await _request(
      'POST',
      '/api/v1/auth/otp/check',
      body: {
        'phone': phone.trim(),
        'otp': otp.trim(),
        'role': role,
      },
      bypassOfflineExplore: true,
    );
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> verifyOtp({
    required String phone,
    required String otp,
    required String role,
    String? name,
  }) async {
    final res = await _request(
      'POST',
      '/api/v1/auth/otp/verify',
      body: {
        'phone': phone.trim(),
        'otp': otp.trim(),
        'role': role,
        if (name != null && name.isNotEmpty) 'name': name.trim(),
      },
      bypassOfflineExplore: true,
    );
    final data = Map<String, dynamic>.from(res as Map);
    await _saveSession(
      data['token'].toString(),
      Map<String, dynamic>.from(data['user'] as Map),
    );
    return data;
  }

  static const List<Map<String, dynamic>> defaultVehicleOptions = [
    {
      'id': 'motorcycle_two_wheeler',
      'label_en': 'Motorcycle / Two-Wheeler',
      'label_ta': 'மோட்டார் சைக்கிள் / இருசக்கர வாகனம்',
      'label_hi': 'मोटरसाइकिल / दोपहिया वाहन',
      'default_capacity_kg': 40.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': false,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'three_wheeler_cargo',
      'label_en': 'Three-Wheeler Cargo Vehicle',
      'label_ta': 'மூன்று சக்கர சரக்கு வாகனம்',
      'label_hi': 'तिपहिया मालवाहक वाहन',
      'default_capacity_kg': 500.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'auto_rickshaw',
      'label_en': 'Auto-Rickshaw',
      'label_ta': 'ஆட்டோ ரிக்ஷா',
      'label_hi': 'ऑटो-रिक्शा',
      'default_capacity_kg': 350.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'mini_goods_carrier',
      'label_en': 'Mini Goods Carrier',
      'label_ta': 'சிறிய சரக்கு வாகனம் (Mini Carrier)',
      'label_hi': 'मिनी गुड्स कैरियर',
      'default_capacity_kg': 1200.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'pickup_truck',
      'label_en': 'Pickup Truck',
      'label_ta': 'பிக்கப் லாரி (Pickup Truck)',
      'label_hi': 'पिकअप ट्रक',
      'default_capacity_kg': 1500.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'small_commercial_truck',
      'label_en': 'Small Commercial Truck',
      'label_ta': 'சிறிய வணிக சரக்கு லாரி',
      'label_hi': 'छोटा वाणिज्यिक ट्रक',
      'default_capacity_kg': 3000.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': true,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'medium_commercial_truck',
      'label_en': 'Medium Commercial Truck',
      'label_ta': 'நடுத்தர வணிக சரக்கு லாரி',
      'label_hi': 'मध्यम वाणिज्यिक ट्रक',
      'default_capacity_kg': 6000.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': true,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'heavy_goods_truck',
      'label_en': 'Heavy Goods Truck',
      'label_ta': 'கனரக சரக்கு லாரி',
      'label_hi': 'भारी मालवाहक ट्रक',
      'default_capacity_kg': 12000.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': true,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'tractor_with_trailer',
      'label_en': 'Tractor with Trailer',
      'label_ta': 'டிரெய்லர் இணைந்த டிராக்டர்',
      'label_hi': 'ट्रेलर सहित ट्रैक्टर',
      'default_capacity_kg': 4000.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': false,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'refrigerated_reefer_vehicle',
      'label_en': 'Refrigerated / Reefer Vehicle',
      'label_ta': 'குளிர்பதன / ரீஃபர் வாகனம்',
      'label_hi': 'रेफ्रिजरेटेड / रीफर वाहन',
      'default_capacity_kg': 2200.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': true,
      'requires_permit': true,
      'cold_chain_supported': true,
      'requires_custom_description': false,
    },
    {
      'id': 'electric_cargo_vehicle',
      'label_en': 'Electric Cargo Vehicle',
      'label_ta': 'மின்சார சரக்கு வாகனம் (EV)',
      'label_hi': 'इलेक्ट्रिक कार्गो वाहन',
      'default_capacity_kg': 800.0,
      'requires_dl': true,
      'requires_rc': true,
      'requires_insurance': false,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': false,
    },
    {
      'id': 'other',
      'label_en': 'Other',
      'label_ta': 'மற்றவை (குறிப்பிடவும்)',
      'label_hi': 'अन्य (विवरण लिखें)',
      'default_capacity_kg': 1000.0,
      'requires_dl': true,
      'requires_rc': false,
      'requires_insurance': false,
      'requires_permit': false,
      'cold_chain_supported': false,
      'requires_custom_description': true,
    },
  ];

  Future<List<Map<String, dynamic>>> getVehicleOptions() async {
    try {
      final res = await _request('GET', '/api/v1/config/vehicle-options');
      if (res is Map && res['options'] is List) {
        final opts = (res['options'] as List)
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
        if (opts.isNotEmpty) return opts;
      }
    } catch (_) {}
    return defaultVehicleOptions
        .map((e) => Map<String, dynamic>.from(e))
        .toList();
  }

  Future<Map<String, dynamic>> registerUser({
    required String name,
    required String phone,
    required String password,
    required String role,
    String preferredLanguage = 'en',
    String? email,
    String locationId = 'loc_udumalpet',
    String state = 'Tamil Nadu',
    String district = 'Coimbatore',
    String blockTaluk = '',
    String village = 'Ukkadam',
    String address = '',
    String farmName = '',
    double farmSizeAcres = 2.0,
    String landUnit = 'acres',
    String cropsGrown = '',
    String irrigationType = 'Borewell',
    double? gpsLatitude,
    double? gpsLongitude,
    String? bankAccount,
    String? bankIfsc,
    String? upiId,
    String buyerType = 'retailer',
    String buyerTypeOther = '',
    String businessName = '',
    String businessRegNo = '',
    String gstin = '',
    String usualCrops = '',
    double monthlyVolumeKg = 500.0,
    String partnerType = 'own_vehicle',
    String vehicleCategory = 'mini_goods_carrier',
    String vehicleType = 'Mini Goods Carrier',
    String vehicleTypeOther = '',
    String vehicleSpecs = '',
    String plateNumber = '',
    double capacityKg = 1500.0,
    bool hasColdChain = false,
    String drivingLicence = '',
    String rcNumber = '',
    String insurance = '',
    String permitNumber = '',
    int experienceYears = 2,
    String districtsCovered = '',
    String availabilityHours = '06:00 AM - 08:00 PM',
    String idType = 'Aadhaar',
    String idNumberLast4 = '',
    List<Map<String, String>>? documents,
    String emergencyContact = '',
    String? selfieRef,
    bool consentGiven = true,
    String? otpCode,
    String? otpVerificationToken,
    String verificationStage = 'PENDING_VERIFICATION',
  }) async {
    final res = await _request('POST', '/api/v1/auth/register', body: {
      'name': name,
      'phone': phone,
      'password': password,
      'role': role,
      'preferred_language': preferredLanguage,
      if (email != null && email.trim().isNotEmpty) 'email': email.trim(),
      'location_id': locationId,
      'state': state,
      'district': district,
      'block_taluk': blockTaluk,
      'village': village,
      'address': address,
      'farm_name': farmName,
      'farm_size_acres': farmSizeAcres,
      'land_unit': landUnit,
      'crops_grown': cropsGrown,
      'irrigation_type': irrigationType,
      'gps_latitude': gpsLatitude,
      'gps_longitude': gpsLongitude,
      'bank_account': bankAccount,
      'bank_ifsc': bankIfsc,
      'upi_id': upiId,
      'buyer_type': buyerType,
      'buyer_type_other': buyerTypeOther,
      'business_name': businessName,
      'business_reg_no': businessRegNo,
      'gstin': gstin,
      'usual_crops': usualCrops,
      'monthly_volume_kg': monthlyVolumeKg,
      'partner_type': partnerType,
      'vehicle_category': vehicleCategory,
      'vehicle_type': vehicleType,
      'vehicle_type_other': vehicleTypeOther,
      'vehicle_specs': vehicleSpecs,
      'plate_number': plateNumber,
      'capacity_kg': capacityKg,
      'has_cold_chain': hasColdChain,
      'driving_licence': drivingLicence,
      'rc_number': rcNumber,
      'insurance': insurance,
      'permit_number': permitNumber,
      'experience_years': experienceYears,
      'districts_covered': districtsCovered,
      'availability_hours': availabilityHours,
      'id_type': idType,
      'id_number_last4': idNumberLast4,
      if (documents != null) 'documents': documents,
      'emergency_contact': emergencyContact,
      if (selfieRef != null && selfieRef.trim().isNotEmpty) 'selfie_ref': selfieRef.trim(),
      'consent_given': consentGiven,
      if (otpCode != null && otpCode.trim().isNotEmpty) 'otp_code': otpCode.trim(),
      if (otpVerificationToken != null && otpVerificationToken.trim().isNotEmpty)
        'otp_verification_token': otpVerificationToken.trim(),
      'verification_stage': verificationStage,
    }, bypassOfflineExplore: true);
    final data = Map<String, dynamic>.from(res as Map);
    await _saveSession(
      data['token'].toString(),
      Map<String, dynamic>.from(data['user'] as Map),
    );
    return data;
  }

  Future<Map<String, dynamic>> resubmitVerification(
    Map<String, dynamic> payload,
  ) async {
    final res = await _request(
      'POST',
      '/api/v1/auth/resubmit-verification',
      body: {
        if (currentUserId.isNotEmpty) 'user_id': currentUserId,
        ...payload,
      },
    );
    final data = Map<String, dynamic>.from(res as Map);
    if (data['user'] is Map) {
      final user = Map<String, dynamic>.from(data['user'] as Map);
      _currentUser = user;
      userNotifier.value = user;
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString(_userKey, jsonEncode(user));
    } else {
      await refreshCurrentUser();
    }
    return data;
  }

  Future<Map<String, dynamic>> loginWithPassword({
    required String phone,
    required String password,
    String? role,
  }) async {
    final res = await _request(
      'POST',
      '/api/v1/auth/login',
      body: {
        'phone': phone.trim(),
        'password': password,
        if (role != null) 'role': role,
      },
      bypassOfflineExplore: true,
    );
    final data = Map<String, dynamic>.from(res as Map);
    await _saveSession(
      data['token'].toString(),
      Map<String, dynamic>.from(data['user'] as Map),
    );
    return data;
  }

  /// Tries the unified backend first; if the user previously registered on FirebaseAuth
  /// before backend unification (or while cloud server is not yet live), checks FirebaseAuth
  /// and auto-migrates or opens sample explore preview seamlessly.
  Future<Map<String, dynamic>> loginWithPasswordOrRecoverFirebase({
    required String phone,
    required String password,
    required String role,
  }) async {
    try {
      final res = await loginWithPassword(
        phone: phone,
        password: password,
        role: role,
      );
      return {'offline': false, 'migrated': false, ...res};
    } on KisanApiException catch (e) {
      final canTryFirebase = e.isGatewayOrUnreachable || e.statusCode == 404;
      if (!canTryFirebase) {
        rethrow;
      }

      final digits = phone.replaceAll(RegExp(r'[^0-9]'), '');
      final local10 = digits.length > 10 ? digits.substring(digits.length - 10) : digits;
      final candidateEmails = <String>{
        if (phone.contains('@')) phone.trim(),
        '$local10@kisanai.app',
        '$local10@vidhai.app',
        '$local10@kisanlink.app',
      }.toList();

      User? matchedFbUser;
      bool sawWrongPassword = false;
      for (final email in candidateEmails) {
        try {
          final cred = await FirebaseAuth.instance.signInWithEmailAndPassword(
            email: email,
            password: password,
          );
          matchedFbUser = cred.user;
          if (matchedFbUser != null) break;
        } on FirebaseAuthException catch (fbErr) {
          if (fbErr.code == 'wrong-password' || fbErr.code == 'invalid-credential') {
            sawWrongPassword = true;
          }
        } catch (_) {}
      }

      if (matchedFbUser != null) {
        final displayName = (matchedFbUser.displayName ?? '').trim().isNotEmpty
            ? matchedFbUser.displayName!.trim()
            : 'KisanAI User';
        if (!e.isGatewayOrUnreachable) {
          // Backend IS live, just did not have the pre-unification Firebase account yet -> migrate!
          final migrated = await registerUser(
            name: displayName,
            phone: local10,
            password: password,
            role: role,
          );
          return {'offline': false, 'migrated': true, ...migrated};
        }
        // Cloud server offline: let verified Firebase user explore cleanly
        final user = await startOfflineExploreSession(
          role: role,
          phone: local10,
          name: displayName,
        );
        return {'offline': true, 'migrated': false, 'firebase_verified': true, 'user': user};
      }

      if (sawWrongPassword) {
        throw KisanApiException(401, 'Incorrect password for existing account.');
      }
      rethrow;
    }
  }

  Future<Map<String, dynamic>?> refreshCurrentUser() async {
    if (currentUserId.isEmpty) return null;
    final res = await _request('GET', '/api/v1/users/$currentUserId');
    final user = Map<String, dynamic>.from(res as Map);
    _currentUser = user;
    userNotifier.value = user;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_userKey, jsonEncode(user));
    return user;
  }

  Future<void> updateProfile(Map<String, dynamic> fields) async {
    if (currentUserId.isEmpty) return;
    await _request('PUT', '/api/v1/users/$currentUserId/profile', body: fields);
    await refreshCurrentUser();
  }

  Future<Map<String, dynamic>> uploadDocument({
    required String docType,
    required String maskedNumber,
    required String fileRef,
  }) async {
    final res = await _request('POST', '/api/v1/users/$currentUserId/documents', body: {
      'doc_type': docType,
      'masked_number': maskedNumber,
      'file_ref': fileRef,
    });
    await refreshCurrentUser();
    return Map<String, dynamic>.from(res as Map);
  }

  // ============================================================
  // CROPS, LISTINGS & MANDI RATES
  // ============================================================

  Future<List<Map<String, dynamic>>> getCrops() async {
    final res = await _request('GET', '/api/v1/crops');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> getCropMandiRate(String cropId) async {
    final res = await _request('GET', '/api/v1/crops/$cropId/mandi');
    return Map<String, dynamic>.from(res as Map);
  }

  Future<List<Map<String, dynamic>>> listListings({
    String? cropId,
    String? farmerId,
    bool includePaused = false,
  }) async {
    final params = <String>[];
    if (cropId != null) params.add('crop_id=${Uri.encodeComponent(cropId)}');
    if (farmerId != null) params.add('farmer_id=${Uri.encodeComponent(farmerId)}');
    if (includePaused) params.add('include_paused=true');
    final qs = params.isEmpty ? '' : '?${params.join('&')}';
    final res = await _request('GET', '/api/v1/listings$qs');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> createListing({
    required String cropId,
    required double quantity,
    required double price,
    String unit = 'kg',
    String locationId = 'loc_udumalpet',
    String qualityGrade = 'Grade A',
    String variety = '',
    String description = '',
    String? lotId,
    String? certificateId,
  }) async {
    final res = await _request('POST', '/api/v1/listings', body: {
      'farmer_id': currentUserId,
      'crop_id': cropId,
      'quantity': quantity,
      'price': price,
      'unit': unit,
      'location_id': locationId,
      'quality_grade': qualityGrade,
      'variety': variety,
      'description': description,
      if (lotId != null) 'lot_id': lotId,
      if (certificateId != null) 'certificate_id': certificateId,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> updateListing(String listingId, Map<String, dynamic> fields) async {
    final res = await _request('PUT', '/api/v1/listings/$listingId', body: fields);
    return Map<String, dynamic>.from(res as Map);
  }

  Future<void> deleteListing(String listingId) async {
    await _request('DELETE', '/api/v1/listings/$listingId');
  }

  // ============================================================
  // DEMANDS, CHECKOUT, ORDERS & DELIVERY
  // ============================================================

  Future<List<Map<String, dynamic>>> listDemands({String? cropId}) async {
    final qs = cropId != null ? '?crop_id=${Uri.encodeComponent(cropId)}' : '';
    final res = await _request('GET', '/api/v1/demands$qs');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> createDemand({
    required String cropId,
    required double quantity,
    required double targetPrice,
    String destinationLocationId = 'loc_cbe_central',
    String deliveryMode = 'delivery_partner',
    bool coldChainRequired = false,
  }) async {
    final res = await _request('POST', '/api/v1/orders/demand', body: {
      'buyer_id': currentUserId,
      'crop_id': cropId,
      'quantity': quantity,
      'target_price': targetPrice,
      'destination_location_id': destinationLocationId,
      'delivery_mode': deliveryMode,
      'cold_chain_required': coldChainRequired,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> checkoutOrders({
    required List<Map<String, dynamic>> items,
    String fulfillmentMode = 'branch_b_partner',
    String dropLocationId = 'loc_cbe_central',
    String deliveryAddress = '',
  }) async {
    final res = await _request('POST', '/api/v1/orders/checkout', body: {
      'buyer_id': currentUserId,
      'items': items,
      'fulfillment_mode': fulfillmentMode,
      'drop_location_id': dropLocationId,
      'delivery_address': deliveryAddress,
      'payment_method': 'KisanAI Sandbox Escrow',
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<List<Map<String, dynamic>>> listOrders({
    String? buyerId,
    String? farmerId,
    String? partnerId,
    String? status,
  }) async {
    final params = <String>[];
    if (buyerId != null && buyerId.isNotEmpty) params.add('buyer_id=${Uri.encodeComponent(buyerId)}');
    if (farmerId != null && farmerId.isNotEmpty) params.add('farmer_id=${Uri.encodeComponent(farmerId)}');
    if (partnerId != null && partnerId.isNotEmpty) params.add('partner_id=${Uri.encodeComponent(partnerId)}');
    if (status != null && status.isNotEmpty) params.add('status=${Uri.encodeComponent(status)}');
    final qs = params.isEmpty ? '' : '?${params.join('&')}';
    final res = await _request('GET', '/api/v1/orders$qs');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> getOrderDossier(String orderId) async {
    final res = await _request('GET', '/api/v1/orders/$orderId');
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> acceptOrder(String orderId, {String note = ''}) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/accept', body: {
      'actor_id': currentUserId,
      'actor_role': 'farmer',
      'note': note,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> respondToDemand(String orderId) async {
    final res = await _request('POST', '/api/v1/demands/$orderId/respond', body: {
      'farmer_id': currentUserId,
      'note': 'Accepted via KisanAI Farmer Hub',
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> cancelOrRejectOrder(String orderId, {required String actorRole, String reason = ''}) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/status', body: {
      'status': 'CANCELLED',
      'actor_id': currentUserId,
      'actor_role': actorRole,
      'note': reason,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Map<String, dynamic> normalizeBackendOrder(Map<String, dynamic> map) {
    final qty = (map['quantity'] as num?)?.toDouble() ?? 1.0;
    final price = (map['agreed_price'] as num?)?.toDouble() ?? 0.0;
    final produceTotal = (map['produce_total'] as num?)?.toDouble() ?? (qty * price);
    final deliveryFee = (map['delivery_fee'] as num?)?.toDouble() ?? 0.0;
    final totalAmt = (map['total_amount'] as num?)?.toDouble() ?? (produceTotal + deliveryFee);
    final cropName = map['crop_name']?.toString() ?? 'Fresh Produce';
    final uiStatus = OrderModel.mapBackendStatusToUi(map['status']?.toString());
    final isDirect = map['fulfillment_mode']?.toString() == 'branch_a_direct' ||
        map['delivery_mode']?.toString() == 'buyer_self_pickup';
    final fid = map['farmer_id']?.toString() ?? '';

    return <String, dynamic>{
      'id': map['id']?.toString() ?? '',
      'docId': map['id']?.toString() ?? '',
      'orderId': map['order_number']?.toString() ?? map['id']?.toString() ?? '',
      'buyerId': map['buyer_id']?.toString() ?? '',
      'buyerName': map['buyer_name']?.toString() ?? 'Verified Direct Buyer',
      'buyerPhone': map['buyer_phone']?.toString() ?? '',
      'farmerId': fid,
      'farmerName': map['farmer_name']?.toString() ??
          (uiStatus == 'Demand Posted' ? 'Awaiting Farmer Acceptance' : 'Verified Farmer'),
      'farmerPhone': map['farmer_phone']?.toString() ?? '',
      'farmerLocation': map['pickup_location_name']?.toString() ?? 'Udumalpet',
      'deliveryAddress': map['delivery_address']?.toString() ??
          map['drop_location_name']?.toString() ??
          'Coimbatore Hub',
      'pickupLatitude': (map['pickup_lat'] as num?)?.toDouble() ?? 10.5855,
      'pickupLongitude': (map['pickup_lng'] as num?)?.toDouble() ?? 77.2492,
      'dropLatitude': (map['drop_lat'] as num?)?.toDouble() ?? 11.0168,
      'dropLongitude': (map['drop_lng'] as num?)?.toDouble() ?? 76.9558,
      'orderStatus': uiStatus,
      'deliveryStatus': uiStatus,
      'paymentStatus': map['escrow_status']?.toString() ?? 'Escrow Held',
      'paymentMethod': 'KisanAI Direct Escrow',
      'isDirectPickup': isDirect,
      'fulfillmentMethod': isDirect ? 'direct_farm_pickup' : 'branch_b_partner',
      'isDemandBroadcast': map['status']?.toString().toUpperCase() == 'DEMAND_POSTED',
      'coldChainRequired': map['cold_chain_required'] == 1 || map['cold_chain_required'] == true,
      'deliveryOtp': map['delivery_otp']?.toString() ?? '4821',
      'pickupOtp': map['pickup_otp']?.toString() ?? '1923',
      'totalAmount': totalAmt,
      'subtotal': produceTotal,
      'deliveryFee': deliveryFee,
      'deliveryPartnerId': map['delivery_partner_id']?.toString(),
      'assignedPartnerId': map['delivery_partner_id']?.toString(),
      'deliveryPartnerName': map['partner_name']?.toString() ?? map['delivery_partner_name']?.toString(),
      'deliveryPartnerPhone': map['partner_phone']?.toString() ?? '',
      'deliveryPartnerVehicle': map['vehicle_type']?.toString(),
      'deliveryPartnerPlate': map['vehicle_number']?.toString(),
      'createdAt': map['created_at']?.toString(),
      'items': [
        {
          'productId': map['crop_id']?.toString() ?? '',
          'name': cropName,
          'quantity': qty,
          'unit': map['unit']?.toString() ?? 'kg',
          'price': price,
          'itemTotal': produceTotal,
          'farmerId': fid,
          'farmerName': map['farmer_name']?.toString() ?? 'Farmer',
          'location': map['pickup_location_name']?.toString() ?? '',
        }
      ],
    };
  }

  Future<List<Map<String, dynamic>>> fetchNormalizedOrders({
    String? buyerId,
    String? farmerId,
    bool includeOpenDemands = false,
  }) async {
    final orders = await listOrders(buyerId: buyerId, farmerId: farmerId);
    final Map<String, Map<String, dynamic>> merged = {};
    for (final o in orders) {
      final norm = normalizeBackendOrder(o);
      merged[norm['id'].toString()] = norm;
    }
    if (includeOpenDemands) {
      try {
        final demands = await listDemands();
        for (final d in demands) {
          final norm = normalizeBackendOrder(d);
          merged[norm['id'].toString()] = norm;
        }
      } catch (_) {}
    }
    return merged.values.toList();
  }

  Stream<List<Map<String, dynamic>>> streamNormalizedOrders({
    String? buyerId,
    String? farmerId,
    bool includeOpenDemands = false,
  }) async* {
    while (true) {
      try {
        yield await fetchNormalizedOrders(
          buyerId: buyerId,
          farmerId: farmerId,
          includeOpenDemands: includeOpenDemands,
        );
      } catch (_) {
        yield <Map<String, dynamic>>[];
      }
      await Future.delayed(const Duration(seconds: 6));
    }
  }

  Stream<Map<String, dynamic>?> streamSingleOrder(String orderId) async* {
    while (true) {
      try {
        final dossier = await getOrderDossier(orderId);
        final raw = dossier['order'] is Map
            ? Map<String, dynamic>.from(dossier['order'] as Map)
            : dossier;
        yield normalizeBackendOrder(raw);
      } catch (_) {}
      await Future.delayed(const Duration(seconds: 6));
    }
  }

  Future<List<Map<String, dynamic>>> getAvailableDeliveries() async {
    final res = await _request('GET', '/api/v1/deliveries/available');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<List<Map<String, dynamic>>> getDeliveryPartners() async {
    final res = await _request('GET', '/api/v1/deliveries/partners');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> assignOrder(String orderId, String partnerId) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/assign', body: {
      'partner_id': partnerId,
      'actor_id': currentUserId,
      'actor_role': currentUserRole.isEmpty ? 'farmer' : currentUserRole,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> claimDelivery(String orderId) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/assign', body: {
      'partner_id': currentUserId,
      'actor_id': currentUserId,
      'actor_role': 'delivery_partner',
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> updateOrderStatus(
    String orderId,
    String status, {
    String? otp,
    String note = '',
    String? proofPhotoRef,
  }) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/status', body: {
      'status': status,
      'actor_id': currentUserId,
      'actor_role': currentUserRole.isEmpty ? 'delivery_partner' : currentUserRole,
      if (otp != null) 'otp': otp,
      'note': note,
      if (proofPhotoRef != null) 'proof_photo_ref': proofPhotoRef,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> verifyHandoverOtp(String orderId, String otp) async {
    final res = await _request('POST', '/api/v1/orders/$orderId/handover', body: {
      'otp': otp.trim(),
      'actor_id': currentUserId,
      'actor_role': currentUserRole.isEmpty ? 'delivery_partner' : currentUserRole,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<void> sendTelematics(String deliveryId, double lat, double lng, {double speed = 35.0, double? tempC}) async {
    await _request('POST', '/api/v1/deliveries/$deliveryId/telematics', body: {
      'latitude': lat,
      'longitude': lng,
      'speed_kmh': speed,
      if (tempC != null) 'temperature_celsius': tempC,
    });
  }

  // ============================================================
  // WALLETS, QUALITY, AUCTIONS, KISANPOOL, SUPPORT, SYNC
  // ============================================================

  Future<Map<String, dynamic>> getWallet(String userId) async {
    final res = await _request('GET', '/api/v1/wallets/$userId');
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> requestWithdrawal({
    required double amount,
    required String method,
    String? upiId,
    String? bankAccount,
    String? bankIfsc,
  }) async {
    final res = await _request('POST', '/api/v1/wallets/withdraw', body: {
      'user_id': currentUserId,
      'amount': amount,
      'payout_method': method,
      'upi_id': upiId,
      'bank_account': bankAccount,
      'bank_ifsc': bankIfsc,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> submitQualityScan({
    required String declaredCropId,
    String? imageB64,
    double rotPct = 0.0,
    double defectPct = 1.5,
    double uniformityPct = 92.0,
    double ripenessPct = 88.0,
    double aiConfidence = 0.94,
    double quantity = 100.0,
  }) async {
    final res = await _request('POST', '/api/v1/quality/scan', body: {
      'farmer_id': currentUserId,
      'declared_crop_id': declaredCropId,
      if (imageB64 != null) 'image_b64': imageB64,
      'rot_percentage': rotPct,
      'defect_percentage': defectPct,
      'uniformity_percentage': uniformityPct,
      'ripeness_percentage': ripenessPct,
      'ai_confidence': aiConfidence,
      'quantity': quantity,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<void> submitQualityCorrection({
    required String certificateId,
    required String cropName,
    required String detectedCrop,
    required String systemGrade,
    required double defectPct,
    required String userCorrection,
    required String reason,
  }) async {
    await _request('POST', '/api/v1/quality/corrections', body: {
      'certificate_id': certificateId,
      'farmer_id': currentUserId,
      'crop_name': cropName,
      'detected_crop': detectedCrop,
      'system_grade': systemGrade,
      'system_defect_pct': defectPct,
      'user_correction': userCorrection,
      'reason': reason,
    });
  }

  Future<List<Map<String, dynamic>>> listAuctions({String? status}) async {
    final qs = status != null ? '?status=${Uri.encodeComponent(status)}' : '';
    final res = await _request('GET', '/api/v1/auctions$qs');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Map<String, dynamic> normalizeBackendAuction(Map<String, dynamic> map) {
    final mode = (map['mode'] ?? 'ASCENDING').toString().toUpperCase();
    final rawStatus = (map['status'] ?? 'LIVE').toString().toUpperCase();
    final uiStatus = rawStatus == 'LIVE'
        ? 'active'
        : (rawStatus == 'UPCOMING' ? 'upcoming' : 'ended');
    final startPrice = (map['start_price'] as num?)?.toDouble() ?? 20.0;
    final currentBid = (map['live_price'] ?? map['current_bid'] ?? map['start_price'] as num?)?.toDouble() ?? startPrice;
    final cropName = (map['name_en'] ?? map['crop_id'] ?? 'Fresh Produce').toString();

    return <String, dynamic>{
      'id': map['id']?.toString() ?? '',
      'auctionNumber': map['auction_number']?.toString() ?? '',
      'farmerId': map['farmer_id']?.toString() ?? '',
      'farmerName': map['farmer_name']?.toString() ?? 'Verified Farmer',
      'productId': map['crop_id']?.toString() ?? 'crop_001',
      'productName': cropName,
      'category': 'Vegetables',
      'mode': mode,
      'quantity': (map['quantity_kg'] as num?)?.toDouble() ?? 100.0,
      'unit': map['unit']?.toString() ?? 'kg',
      'quality': map['quality_grade']?.toString() ?? 'Grade A',
      'startPrice': startPrice,
      'highestBid': currentBid,
      'currentBid': currentBid,
      'minPrice': (map['min_price'] as num?)?.toDouble() ?? 0.0,
      'bidCount': (map['bid_count'] as num?)?.toInt() ?? 0,
      'status': uiStatus,
      'startTime': map['starts_at']?.toString() ?? map['created_at']?.toString(),
      'endTime': map['ends_at']?.toString(),
      'createdAt': map['created_at']?.toString(),
      'location': map['location_name']?.toString() ?? 'Udumalpet',
      'description': mode == 'DUTCH'
          ? 'Dutch Reverse Auction (${map['variety'] ?? 'Grade A'}). Price drops over time until Buy Now!'
          : 'Ascending Live Auction (${map['variety'] ?? 'Grade A'}) with anti-sniping protection.',
    };
  }

  Stream<List<Map<String, dynamic>>> streamNormalizedAuctions() async* {
    while (true) {
      try {
        final raw = await listAuctions();
        yield raw.map(normalizeBackendAuction).toList();
      } catch (_) {
        yield <Map<String, dynamic>>[];
      }
      await Future.delayed(const Duration(seconds: 6));
    }
  }

  Future<Map<String, dynamic>> createAuction(Map<String, dynamic> payload) async {
    final res = await _request('POST', '/api/v1/auctions', body: {
      ...payload,
      'farmer_id': currentUserId,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> placeAuctionBid(String auctionId, double amount, {double? maxProxy}) async {
    final res = await _request('POST', '/api/v1/auctions/$auctionId/bid', body: {
      'bidder_id': currentUserId,
      'amount': amount,
      if (maxProxy != null) 'max_proxy_amount': maxProxy,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> acceptDutchAuction(String auctionId, {String deliveryMode = 'delivery_partner'}) async {
    final res = await _request('POST', '/api/v1/auctions/$auctionId/buy-now', body: {
      'buyer_id': currentUserId,
      'delivery_mode': deliveryMode,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<List<Map<String, dynamic>>> listPools() async {
    final res = await _request('GET', '/api/v1/pools');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> joinPool(String poolId, {required String cropName, required double quantityKg, required String pickupLocation}) async {
    final res = await _request('POST', '/api/v1/pools/$poolId/join', body: {
      'farmer_id': currentUserId,
      'crop_name': cropName,
      'quantity_kg': quantityKg,
      'pickup_location': pickupLocation,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<List<Map<String, dynamic>>> listNotifications() async {
    if (currentUserId.isEmpty) return [];
    final res = await _request('GET', '/api/v1/notifications/$currentUserId');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<void> markNotificationRead(String notifId) async {
    if (notifId.isEmpty) return;
    await _request('POST', '/api/v1/notifications/$notifId/read');
  }

  Future<List<Map<String, dynamic>>> listTickets() async {
    final qs = currentUserId.isNotEmpty ? '?user_id=${Uri.encodeComponent(currentUserId)}' : '';
    final res = await _request('GET', '/api/v1/support/tickets$qs');
    return (res as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
  }

  Future<Map<String, dynamic>> createTicket(String category, String subject, String description) async {
    final res = await _request('POST', '/api/v1/support/tickets', body: {
      'user_id': currentUserId,
      'user_role': currentUserRole.isEmpty ? 'farmer' : currentUserRole,
      'category': category,
      'priority': category == 'SOS' ? 'URGENT' : 'MEDIUM',
      'subject': subject,
      'description': description,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> triggerSos(double lat, double lng, {String? orderId}) async {
    final res = await _request('POST', '/api/v1/support/sos', body: {
      'partner_id': currentUserId,
      'latitude': lat,
      'longitude': lng,
      if (orderId != null) 'order_id': orderId,
    });
    return Map<String, dynamic>.from(res as Map);
  }

  Future<Map<String, dynamic>> syncOfflineBatch(List<Map<String, dynamic>> items) async {
    final results = await sendOfflineBatch(items);
    return {'status': 'completed', 'results': results};
  }

  Future<List<Map<String, dynamic>>> sendOfflineBatch(List<Map<String, dynamic>> items) async {
    if (_isOfflineExplore) {
      return items
          .map((item) => <String, dynamic>{
                'client_op_id': item['client_op_id']?.toString() ?? '',
                'status': 'synced_sample_preview',
              })
          .toList();
    }
    final base = await resolveBaseUrl();
    final res = await http
        .post(
          Uri.parse('$base/api/v1/sync/batch'),
          headers: _headers(),
          body: jsonEncode(items),
        )
        .timeout(const Duration(seconds: 25));
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw KisanApiException(res.statusCode, res.body);
    }
    final decoded = jsonDecode(res.body) as Map<String, dynamic>;
    return (decoded['results'] as List)
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
  }
}
