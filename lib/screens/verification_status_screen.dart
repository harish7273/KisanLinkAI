import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../constants/colors.dart';
import '../navigation/bottom_nav_screen.dart';
import '../services/kisan_api_service.dart';
import '../services/language_service.dart';
import '../widgets/language_switch_button.dart';
import 'delivery/delivery_home_screen.dart';
import 'main_screen.dart';
import 'role_screen.dart';

class VerificationStatusScreen extends StatefulWidget {
  const VerificationStatusScreen({super.key});

  /// Navigates after login or registration based on live verification status.
  static Future<void> navigateAfterAuth(
    BuildContext context, {
    String? fallbackRole,
  }) async {
    final api = KisanApiService.instance;
    final role = (api.currentUserRole.isNotEmpty
            ? api.currentUserRole
            : (fallbackRole ?? 'farmer'))
        .toLowerCase();

    if (api.isVerified) {
      if (!context.mounted) return;
      _goToRoleHome(context, role);
      return;
    }

    if (!context.mounted) return;
    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const VerificationStatusScreen()),
      (route) => false,
    );
  }

  /// Blocks unapproved/suspended accounts from executing restricted marketplace
  /// or logistics actions in UI (mirroring backend HTTP 403 enforcement).
  static bool guardVerifiedAction(BuildContext context) {
    final api = KisanApiService.instance;
    if (api.isVerified) return true;

    final status = api.kycStatus;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        backgroundColor: const Color(0xFF92400E),
        behavior: SnackBarBehavior.floating,
        content: Text(
          tr('action_requires_verification_msg')
              .replaceAll('{status}', _localizedStatus(status)),
        ),
        action: SnackBarAction(
          label: tr('view_status'),
          textColor: Colors.amberAccent,
          onPressed: () {
            Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => const VerificationStatusScreen(),
              ),
            );
          },
        ),
      ),
    );
    return false;
  }

  static void _goToRoleHome(BuildContext context, String role) {
    Widget destination;
    if (role == 'buyer') {
      destination = const MainScreen();
    } else if (role == 'delivery' || role == 'delivery_partner') {
      destination = const DeliveryHomeScreen();
    } else {
      destination = const BottomNavScreen();
    }
    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => destination),
      (route) => false,
    );
  }

  static String _localizedStatus(String status) {
    switch (status.toUpperCase()) {
      case 'DRAFT':
        return tr('status_draft');
      case 'OTP_PENDING':
        return tr('status_otp_pending');
      case 'PHONE_VERIFIED':
        return tr('status_phone_verified');
      case 'PENDING_VERIFICATION':
        return tr('status_pending_verification');
      case 'UNDER_REVIEW':
        return tr('status_under_review');
      case 'CORRECTION_REQUIRED':
      case 'NEEDS_INFO':
        return tr('status_correction_required');
      case 'APPROVED':
        return tr('status_approved');
      case 'REJECTED':
        return tr('status_rejected');
      case 'SUSPENDED':
        return tr('status_suspended');
      default:
        return status;
    }
  }

  @override
  State<VerificationStatusScreen> createState() =>
      _VerificationStatusScreenState();
}

class _VerificationStatusScreenState extends State<VerificationStatusScreen> {
  final _otpCtrl = TextEditingController();
  final _nameCtrl = TextEditingController();
  final _districtCtrl = TextEditingController();
  final _villageCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();
  final _farmNameCtrl = TextEditingController();
  final _farmSizeCtrl = TextEditingController();
  final _cropsCtrl = TextEditingController();
  final _businessNameCtrl = TextEditingController();
  final _buyerOtherCtrl = TextEditingController();
  final _gstinCtrl = TextEditingController();
  final _vehicleOtherCtrl = TextEditingController();
  final _plateCtrl = TextEditingController();
  final _dlCtrl = TextEditingController();
  final _rcCtrl = TextEditingController();
  final _insuranceCtrl = TextEditingController();
  final _resubmitNoteCtrl = TextEditingController();

  String _buyerType = 'retailer';
  String _selectedVehicleCategory = 'mini_goods_carrier';
  List<Map<String, dynamic>> _vehicleOptions =
      KisanApiService.defaultVehicleOptions
          .map((e) => Map<String, dynamic>.from(e))
          .toList();

  bool _refreshing = false;
  bool _sendingOtp = false;
  bool _verifyingOtp = false;
  bool _resubmitting = false;
  bool _controllersSeeded = false;
  String? _devOtpHint;

  @override
  void initState() {
    super.initState();
    LanguageService.currentLocaleNotifier.addListener(_onStateChanged);
    KisanApiService.instance.userNotifier.addListener(_onUserUpdated);
    _syncControllersFromUser();
    _loadVehicleOptionsAndRefresh();
  }

  @override
  void dispose() {
    LanguageService.currentLocaleNotifier.removeListener(_onStateChanged);
    KisanApiService.instance.userNotifier.removeListener(_onUserUpdated);
    _otpCtrl.dispose();
    _nameCtrl.dispose();
    _districtCtrl.dispose();
    _villageCtrl.dispose();
    _addressCtrl.dispose();
    _farmNameCtrl.dispose();
    _farmSizeCtrl.dispose();
    _cropsCtrl.dispose();
    _businessNameCtrl.dispose();
    _buyerOtherCtrl.dispose();
    _gstinCtrl.dispose();
    _vehicleOtherCtrl.dispose();
    _plateCtrl.dispose();
    _dlCtrl.dispose();
    _rcCtrl.dispose();
    _insuranceCtrl.dispose();
    _resubmitNoteCtrl.dispose();
    super.dispose();
  }

  void _onStateChanged() {
    if (mounted) setState(() {});
  }

  void _onUserUpdated() {
    if (!_controllersSeeded) {
      _syncControllersFromUser();
    }
    if (mounted) setState(() {});
  }

  Future<void> _loadVehicleOptionsAndRefresh() async {
    final opts = await KisanApiService.instance.getVehicleOptions();
    if (mounted && opts.isNotEmpty) {
      setState(() => _vehicleOptions = opts);
    }
    await _refreshStatus(silent: true);
  }

  void _syncControllersFromUser() {
    final user = KisanApiService.instance.currentUser;
    if (user == null) return;
    final profile = user['profile'] is Map
        ? Map<String, dynamic>.from(user['profile'] as Map)
        : <String, dynamic>{};

    _nameCtrl.text = user['name']?.toString() ?? '';
    _districtCtrl.text =
        (profile['district'] ?? user['district'] ?? user['farm_district'] ?? '')
            .toString();
    _villageCtrl.text =
        (profile['village'] ?? user['farm_village'] ?? '').toString();
    _addressCtrl.text = (profile['address'] ?? '').toString();

    _farmNameCtrl.text = (profile['farm_name'] ?? '').toString();
    _farmSizeCtrl.text = (profile['farm_size_acres'] ?? '').toString();
    _cropsCtrl.text = (profile['crops_grown'] ?? '').toString();

    _businessNameCtrl.text = (profile['business_name'] ?? '').toString();
    final bt = (profile['buyer_type'] ?? 'retailer').toString().toLowerCase();
    _buyerType = bt.isEmpty ? 'retailer' : bt;
    _buyerOtherCtrl.text = (profile['buyer_type_other'] ?? '').toString();
    _gstinCtrl.text = (profile['gstin'] ?? '').toString();

    final vc = (profile['vehicle_category'] ?? '').toString();
    if (vc.isNotEmpty && _vehicleOptions.any((o) => o['id'] == vc)) {
      _selectedVehicleCategory = vc;
    }
    _vehicleOtherCtrl.text = (profile['vehicle_type_other'] ?? '').toString();
    _plateCtrl.text =
        (profile['plate_number'] ?? profile['vehicle_number'] ?? '').toString();
    _dlCtrl.text = (profile['driving_licence'] ?? '').toString();
    _rcCtrl.text = (profile['rc_number'] ?? '').toString();
    _insuranceCtrl.text = (profile['insurance'] ?? '').toString();
    _controllersSeeded = true;
  }

  Future<void> _refreshStatus({bool silent = false}) async {
    if (!silent && mounted) setState(() => _refreshing = true);
    try {
      await KisanApiService.instance.refreshCurrentUser();
      _syncControllersFromUser();
      if (!silent && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(tr('status_refreshed'))),
        );
      }
    } catch (e) {
      if (!silent && mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString()), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _refreshing = false);
    }
  }

  Future<void> _sendOtp() async {
    final phone = KisanApiService.instance.currentUserPhone;
    final role = KisanApiService.instance.currentUserRole;
    if (phone.isEmpty) return;
    setState(() => _sendingOtp = true);
    try {
      final res = await KisanApiService.instance.sendOtp(
        phone: phone,
        role: role.isEmpty ? 'farmer' : role,
      );
      if (mounted) {
        setState(() {
          _devOtpHint = res['dev_otp']?.toString();
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(tr('otp_sent_msg'))),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString()), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _sendingOtp = false);
    }
  }

  Future<void> _verifyOtp() async {
    final otp = _otpCtrl.text.trim();
    if (otp.length < 4) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('enter_valid_otp'))),
      );
      return;
    }
    setState(() => _verifyingOtp = true);
    try {
      await KisanApiService.instance.verifyOtp(
        phone: KisanApiService.instance.currentUserPhone,
        otp: otp,
        role: KisanApiService.instance.currentUserRole,
        name: KisanApiService.instance.currentUserName,
      );
      await _refreshStatus(silent: true);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: Colors.green,
            content: Text(tr('phone_verified_success')),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString()), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _verifyingOtp = false);
    }
  }

  Future<void> _submitCorrections() async {
    final role = KisanApiService.instance.currentUserRole.toLowerCase();
    if (_nameCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('enter_name'))),
      );
      return;
    }
    if (role == 'buyer' &&
        _buyerType == 'other' &&
        _buyerOtherCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('specify_other_buyer_type'))),
      );
      return;
    }
    if ((role == 'delivery_partner' || role == 'delivery') &&
        _selectedVehicleCategory == 'other' &&
        _vehicleOtherCtrl.text.trim().isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(tr('specify_other_vehicle_desc'))),
      );
      return;
    }

    setState(() => _resubmitting = true);
    try {
      final selectedOpt = _vehicleOptions.firstWhere(
        (e) => e['id'] == _selectedVehicleCategory,
        orElse: () => {'label_en': 'Other'},
      );
      final payload = <String, dynamic>{
        'name': _nameCtrl.text.trim(),
        'district': _districtCtrl.text.trim(),
        'village': _villageCtrl.text.trim(),
        'address': _addressCtrl.text.trim(),
        if (_resubmitNoteCtrl.text.trim().isNotEmpty)
          'note': _resubmitNoteCtrl.text.trim(),
        if (role == 'farmer') ...{
          'farm_name': _farmNameCtrl.text.trim(),
          if (double.tryParse(_farmSizeCtrl.text.trim()) != null)
            'farm_size_acres': double.parse(_farmSizeCtrl.text.trim()),
          'crops_grown': _cropsCtrl.text.trim(),
        },
        if (role == 'buyer') ...{
          'business_name': _businessNameCtrl.text.trim(),
          'buyer_type': _buyerType,
          'buyer_type_other': _buyerOtherCtrl.text.trim(),
          'gstin': _gstinCtrl.text.trim(),
        },
        if (role == 'delivery_partner' || role == 'delivery') ...{
          'vehicle_category': _selectedVehicleCategory,
          'vehicle_type': _selectedVehicleCategory == 'other'
              ? _vehicleOtherCtrl.text.trim()
              : (selectedOpt['label_en'] ?? 'Other'),
          'vehicle_type_other': _vehicleOtherCtrl.text.trim(),
          'plate_number': _plateCtrl.text.trim().toUpperCase(),
          'driving_licence': _dlCtrl.text.trim(),
          'rc_number': _rcCtrl.text.trim(),
          'insurance': _insuranceCtrl.text.trim(),
        },
      };

      await KisanApiService.instance.resubmitVerification(payload);
      await _refreshStatus(silent: true);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            backgroundColor: Colors.green,
            content: Text(tr('correction_resubmitted_success')),
          ),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(e.toString()), backgroundColor: Colors.red),
        );
      }
    } finally {
      if (mounted) setState(() => _resubmitting = false);
    }
  }

  Future<void> _logout() async {
    await KisanApiService.instance.logout();
    if (!mounted) return;
    Navigator.pushAndRemoveUntil(
      context,
      MaterialPageRoute(builder: (_) => const RoleScreen()),
      (route) => false,
    );
  }

  @override
  Widget build(BuildContext context) {
    final user = KisanApiService.instance.currentUser ?? <String, dynamic>{};
    final role = (user['role'] ?? 'farmer').toString().toLowerCase();
    final status = (user['kyc_status'] ?? 'PENDING_VERIFICATION').toString().toUpperCase();
    final phoneVerified = KisanApiService.instance.isPhoneVerified;
    final isActive = KisanApiService.instance.isActive;
    final appRef = (user['application_ref'] ?? '').toString();
    final reason = (user['kyc_rejection_reason'] ?? '').toString();
    final correctionFields = user['correction_fields'] is List
        ? List<String>.from(
            (user['correction_fields'] as List).map((e) => e.toString()),
          )
        : <String>[];
    final reviews = user['reviews'] is List
        ? (user['reviews'] as List)
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList()
        : <Map<String, dynamic>>[];
    final profile = user['profile'] is Map
        ? Map<String, dynamic>.from(user['profile'] as Map)
        : <String, dynamic>{};

    final meta = _statusMeta(status, isActive);
    final showCorrectionForm =
        status == 'CORRECTION_REQUIRED' || status == 'NEEDS_INFO';
    final canPreviewReadOnly =
        status != 'REJECTED' && status != 'SUSPENDED' && isActive;

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        backgroundColor: AppColors.surface,
        elevation: 0,
        title: Text(
          tr('verification_status'),
          style: GoogleFonts.poppins(fontSize: 18, fontWeight: FontWeight.w600),
        ),
        actions: [
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 8),
            child: LanguageSwitchButton(compact: true),
          ),
          IconButton(
            tooltip: tr('refresh_status'),
            onPressed: _refreshing ? null : () => _refreshStatus(),
            icon: _refreshing
                ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  )
                : const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: tr('logout'),
            onPressed: _logout,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: () => _refreshStatus(),
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Status Banner Card
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: meta.color.withValues(alpha: 0.5)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      CircleAvatar(
                        radius: 24,
                        backgroundColor: meta.color.withValues(alpha: 0.16),
                        child: Icon(meta.icon, color: meta.color, size: 28),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              VerificationStatusScreen._localizedStatus(status),
                              style: GoogleFonts.poppins(
                                color: meta.color,
                                fontSize: 18,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              meta.description,
                              style: const TextStyle(
                                color: Colors.white70,
                                fontSize: 13,
                                height: 1.35,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      if (appRef.isNotEmpty)
                        _badge(
                          Icons.tag,
                          '${tr('application_ref')}: $appRef',
                          Colors.white70,
                        ),
                      _badge(
                        phoneVerified ? Icons.verified_user : Icons.sms_outlined,
                        phoneVerified
                            ? tr('phone_verified_badge')
                            : tr('phone_otp_pending_badge'),
                        phoneVerified ? Colors.greenAccent : Colors.orangeAccent,
                      ),
                      _badge(
                        Icons.person_outline,
                        '${tr('role_label')}: ${_localizedRole(role)}',
                        Colors.lightBlueAccent,
                      ),
                    ],
                  ),
                ],
              ),
            ),

            // Reviewer Reason / Required Corrections
            if (reason.isNotEmpty || correctionFields.isNotEmpty) ...[
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFF2D1610),
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: Colors.orangeAccent.withValues(alpha: 0.45)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Icon(Icons.feedback_outlined, color: Colors.orangeAccent, size: 18),
                        const SizedBox(width: 8),
                        Text(
                          tr('reviewer_feedback'),
                          style: const TextStyle(
                            color: Colors.orangeAccent,
                            fontWeight: FontWeight.w700,
                            fontSize: 14,
                          ),
                        ),
                      ],
                    ),
                    if (reason.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text(
                        reason,
                        style: const TextStyle(color: Colors.white, fontSize: 13),
                      ),
                    ],
                    if (correctionFields.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 6,
                        runSpacing: 6,
                        children: correctionFields
                            .map(
                              (f) => Chip(
                                backgroundColor: Colors.orangeAccent.withValues(alpha: 0.2),
                                label: Text(
                                  f,
                                  style: const TextStyle(color: Colors.amberAccent, fontSize: 12),
                                ),
                              ),
                            )
                            .toList(),
                      ),
                    ],
                  ],
                ),
              ),
            ],

            if (role == 'farmer' && !['APPROVED','REJECTED','SUSPENDED'].contains(status)) ...[
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: AppColors.surface,
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(color: Colors.green.withValues(alpha: 0.4)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(tr('remote_review_title'), style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.w700)),
                    const SizedBox(height: 8),
                    Text(
                      user['verification_route'] is Map && user['verification_route']['lane'] == 'FIELD_REFERRAL'
                        ? tr('remote_review_field')
                        : tr('remote_review_explanation'),
                      style: const TextStyle(color: Colors.white70, height: 1.4),
                    ),
                  ],
                ),
              ),
            ],
            // Phone OTP Step if not yet phone verified
            if (!phoneVerified || status == 'OTP_PENDING') ...[
              const SizedBox(height: 14),
              _buildOtpSection(),
            ],

            // Correction Resubmission Form
            if (showCorrectionForm) ...[
              const SizedBox(height: 14),
              _buildCorrectionForm(role),
            ],

            // Submitted Application Summary
            const SizedBox(height: 14),
            _buildSubmittedSummaryCard(user, profile, role),

            // Review History Timeline
            if (reviews.isNotEmpty) ...[
              const SizedBox(height: 14),
              _buildReviewTimeline(reviews),
            ],

            const SizedBox(height: 20),

            // Primary Navigation Actions
            if (KisanApiService.instance.isVerified)
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: Colors.green,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                ),
                onPressed: () => VerificationStatusScreen._goToRoleHome(context, role),
                icon: const Icon(Icons.dashboard),
                label: Text(
                  tr('continue_to_dashboard'),
                  style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
              )
            else ...[
              ElevatedButton.icon(
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppColors.primary,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(vertical: 13),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                ),
                onPressed: _refreshing ? null : () => _refreshStatus(),
                icon: const Icon(Icons.sync),
                label: Text(tr('refresh_status')),
              ),
              if (canPreviewReadOnly) ...[
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    foregroundColor: Colors.white70,
                    side: const BorderSide(color: AppColors.border),
                    padding: const EdgeInsets.symmetric(vertical: 13),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  ),
                  onPressed: () => VerificationStatusScreen._goToRoleHome(context, role),
                  icon: const Icon(Icons.visibility_outlined),
                  label: Text(tr('browse_readonly_preview')),
                ),
              ],
            ],

            const SizedBox(height: 10),
            TextButton.icon(
              onPressed: _logout,
              icon: const Icon(Icons.logout, color: Colors.redAccent),
              label: Text(
                tr('logout'),
                style: const TextStyle(color: Colors.redAccent),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildOtpSection() {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            tr('verify_phone_otp_title'),
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.w700,
              fontSize: 15,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            tr('verify_phone_otp_desc'),
            style: const TextStyle(color: Colors.white70, fontSize: 12.5),
          ),
          if (_devOtpHint != null) ...[
            const SizedBox(height: 8),
            Text(
              'Demo/Dev OTP: $_devOtpHint',
              style: const TextStyle(color: Colors.amberAccent, fontWeight: FontWeight.w600),
            ),
          ],
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _otpCtrl,
                  keyboardType: TextInputType.number,
                  style: const TextStyle(color: Colors.white),
                  decoration: InputDecoration(
                    hintText: tr('enter_otp'),
                    hintStyle: const TextStyle(color: Colors.white38),
                    filled: true,
                    fillColor: AppColors.card,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: BorderSide.none,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton(
                onPressed: _sendingOtp ? null : _sendOtp,
                child: Text(_sendingOtp ? '...' : tr('send_otp')),
              ),
              const SizedBox(width: 6),
              ElevatedButton(
                onPressed: _verifyingOtp ? null : _verifyOtp,
                child: Text(_verifyingOtp ? '...' : tr('verify')),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildCorrectionForm(String role) {
    final locale = LanguageService.currentLocaleNotifier.value;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.amberAccent.withValues(alpha: 0.4)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            tr('resubmit_corrections_title'),
            style: GoogleFonts.poppins(
              color: Colors.amberAccent,
              fontSize: 16,
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 12),
          _field(_nameCtrl, tr('full_name')),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(child: _field(_districtCtrl, tr('district'))),
              const SizedBox(width: 10),
              Expanded(child: _field(_villageCtrl, tr('village_town'))),
            ],
          ),
          const SizedBox(height: 10),
          _field(_addressCtrl, tr('address')),

          if (role == 'farmer') ...[
            const SizedBox(height: 10),
            _field(_farmNameCtrl, tr('farm_name')),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: _field(
                    _farmSizeCtrl,
                    tr('farm_size_acres'),
                    keyboardType: TextInputType.number,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(child: _field(_cropsCtrl, tr('crops_grown'))),
              ],
            ),
          ],

          if (role == 'buyer') ...[
            const SizedBox(height: 10),
            _field(_businessNameCtrl, tr('business_name')),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: [
                'retailer',
                'wholesaler',
                'restaurant_hotel',
                'fpo_cooperative',
                'food_processor',
                'exporter',
                'supermarket',
                'other',
              ].contains(_buyerType)
                  ? _buyerType
                  : 'other',
              dropdownColor: AppColors.card,
              style: const TextStyle(color: Colors.white),
              decoration: _inputDeco(tr('buyer_type')),
              items: [
                DropdownMenuItem(value: 'retailer', child: Text(tr('buyer_type_retailer'))),
                DropdownMenuItem(value: 'wholesaler', child: Text(tr('buyer_type_wholesaler'))),
                DropdownMenuItem(value: 'restaurant_hotel', child: Text(tr('buyer_type_hotel'))),
                DropdownMenuItem(value: 'fpo_cooperative', child: Text(tr('buyer_type_fpo'))),
                DropdownMenuItem(value: 'food_processor', child: Text(tr('buyer_type_processor'))),
                DropdownMenuItem(value: 'exporter', child: Text(tr('buyer_type_exporter'))),
                DropdownMenuItem(value: 'supermarket', child: Text(tr('buyer_type_supermarket'))),
                DropdownMenuItem(value: 'other', child: Text(tr('other_specify'))),
              ],
              onChanged: (v) {
                if (v != null) setState(() => _buyerType = v);
              },
            ),
            if (_buyerType == 'other') ...[
              const SizedBox(height: 10),
              _field(_buyerOtherCtrl, tr('specify_other_buyer_type')),
            ],
            const SizedBox(height: 10),
            _field(_gstinCtrl, tr('gstin_optional')),
          ],

          if (role == 'delivery_partner' || role == 'delivery') ...[
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: _vehicleOptions.any((o) => o['id'] == _selectedVehicleCategory)
                  ? _selectedVehicleCategory
                  : 'other',
              dropdownColor: AppColors.card,
              style: const TextStyle(color: Colors.white),
              decoration: _inputDeco(tr('vehicle_type')),
              items: _vehicleOptions.map((opt) {
                final label = opt['label_$locale']?.toString() ??
                    opt['label_en']?.toString() ??
                    opt['id'].toString();
                return DropdownMenuItem<String>(
                  value: opt['id'].toString(),
                  child: Text(label, overflow: TextOverflow.ellipsis),
                );
              }).toList(),
              onChanged: (v) {
                if (v != null) setState(() => _selectedVehicleCategory = v);
              },
            ),
            if (_selectedVehicleCategory == 'other') ...[
              const SizedBox(height: 10),
              _field(_vehicleOtherCtrl, tr('specify_other_vehicle_desc')),
            ],
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(child: _field(_plateCtrl, tr('vehicle_number'))),
                const SizedBox(width: 10),
                Expanded(child: _field(_dlCtrl, tr('driving_licence'))),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(child: _field(_rcCtrl, tr('rc_number'))),
                const SizedBox(width: 10),
                Expanded(child: _field(_insuranceCtrl, tr('insurance_number'))),
              ],
            ),
          ],

          const SizedBox(height: 10),
          _field(_resubmitNoteCtrl, tr('correction_note_optional')),
          const SizedBox(height: 14),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              style: ElevatedButton.styleFrom(
                backgroundColor: Colors.amber,
                foregroundColor: Colors.black,
                padding: const EdgeInsets.symmetric(vertical: 13),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
              ),
              onPressed: _resubmitting ? null : _submitCorrections,
              icon: const Icon(Icons.send),
              label: Text(
                _resubmitting ? tr('submitting') : tr('resubmit_for_verification'),
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSubmittedSummaryCard(
    Map<String, dynamic> user,
    Map<String, dynamic> profile,
    String role,
  ) {
    final rows = <MapEntry<String, String>>[
      MapEntry(tr('full_name'), (user['name'] ?? '-').toString()),
      MapEntry(tr('phone_number'), (user['phone'] ?? '-').toString()),
      if ((user['email'] ?? '').toString().isNotEmpty)
        MapEntry(tr('email'), user['email'].toString()),
      MapEntry(
        tr('district'),
        (profile['district'] ?? user['district'] ?? user['farm_district'] ?? '-')
            .toString(),
      ),
      if (role == 'farmer') ...[
        MapEntry(tr('farm_name'), (profile['farm_name'] ?? '-').toString()),
        MapEntry(
          tr('farm_size_acres'),
          '${profile['farm_size_acres'] ?? '-'} ${profile['land_unit'] ?? 'acres'}',
        ),
        MapEntry(tr('crops_grown'), (profile['crops_grown'] ?? '-').toString()),
      ],
      if (role == 'buyer') ...[
        MapEntry(tr('business_name'), (profile['business_name'] ?? '-').toString()),
        MapEntry(
          tr('buyer_type'),
          (profile['buyer_type'] == 'other' &&
                  (profile['buyer_type_other'] ?? '').toString().isNotEmpty)
              ? 'Other: ${profile['buyer_type_other']}'
              : (profile['buyer_type'] ?? '-').toString(),
        ),
      ],
      if (role == 'delivery_partner' || role == 'delivery') ...[
        MapEntry(
          tr('vehicle_type'),
          ((profile['vehicle_category'] == 'other' ||
                      profile['vehicle_type'] == 'Other') &&
                  (profile['vehicle_type_other'] ?? '').toString().isNotEmpty)
              ? 'Other: ${profile['vehicle_type_other']}'
              : (profile['vehicle_type'] ?? '-').toString(),
        ),
        MapEntry(
          tr('vehicle_number'),
          (profile['plate_number'] ?? profile['vehicle_number'] ?? '-').toString(),
        ),
        MapEntry(
          tr('driving_licence'),
          (profile['driving_licence'] ?? '-').toString(),
        ),
      ],
    ];

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            tr('submitted_application_details'),
            style: GoogleFonts.poppins(
              color: Colors.white,
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 10),
          ...rows.map(
            (r) => Padding(
              padding: const EdgeInsets.symmetric(vertical: 5),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: 130,
                    child: Text(
                      r.key,
                      style: const TextStyle(color: Colors.white54, fontSize: 12.5),
                    ),
                  ),
                  Expanded(
                    child: Text(
                      r.value,
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w500,
                        fontSize: 13,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildReviewTimeline(List<Map<String, dynamic>> reviews) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            tr('verification_history'),
            style: GoogleFonts.poppins(
              color: Colors.white,
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 10),
          ...reviews.map((rev) {
            final decision = (rev['decision'] ?? rev['new_status'] ?? '').toString();
            final notes = (rev['notes'] ?? '').toString();
            final when = (rev['created_at'] ?? '').toString();
            return Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Icon(Icons.history, size: 16, color: Colors.greenAccent),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          decision,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.w600,
                            fontSize: 13,
                          ),
                        ),
                        if (notes.isNotEmpty)
                          Text(
                            notes,
                            style: const TextStyle(color: Colors.white70, fontSize: 12.5),
                          ),
                        if (when.isNotEmpty)
                          Text(
                            when,
                            style: const TextStyle(color: Colors.white38, fontSize: 11),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    );
  }

  Widget _field(
    TextEditingController ctrl,
    String label, {
    TextInputType? keyboardType,
  }) {
    return TextField(
      controller: ctrl,
      keyboardType: keyboardType,
      style: const TextStyle(color: Colors.white, fontSize: 13.5),
      decoration: _inputDeco(label),
    );
  }

  InputDecoration _inputDeco(String label) => InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(color: Colors.white60, fontSize: 12.5),
        filled: true,
        fillColor: AppColors.card,
        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(10),
          borderSide: BorderSide.none,
        ),
      );

  Widget _badge(IconData icon, String text, Color color) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: color.withValues(alpha: 0.35)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 14, color: color),
            const SizedBox(width: 6),
            Text(text, style: TextStyle(color: color, fontSize: 11.5, fontWeight: FontWeight.w600)),
          ],
        ),
      );

  String _localizedRole(String role) {
    if (role == 'buyer') return tr('buyer');
    if (role == 'delivery' || role == 'delivery_partner') {
      return tr('delivery_partner');
    }
    return tr('farmer');
  }

  _StatusMeta _statusMeta(String status, bool isActive) {
    if (!isActive || status == 'SUSPENDED') {
      return _StatusMeta(
        Icons.block,
        Colors.redAccent,
        tr('status_suspended_desc'),
      );
    }
    switch (status) {
      case 'APPROVED':
        return _StatusMeta(
          Icons.verified,
          Colors.greenAccent,
          tr('status_approved_desc'),
        );
      case 'CORRECTION_REQUIRED':
      case 'NEEDS_INFO':
        return _StatusMeta(
          Icons.edit_note,
          Colors.amberAccent,
          tr('status_correction_desc'),
        );
      case 'UNDER_REVIEW':
        return _StatusMeta(
          Icons.manage_search,
          Colors.lightBlueAccent,
          tr('status_under_review_desc'),
        );
      case 'REJECTED':
        return _StatusMeta(
          Icons.cancel,
          Colors.redAccent,
          tr('status_rejected_desc'),
        );
      case 'OTP_PENDING':
        return _StatusMeta(
          Icons.sms,
          Colors.orangeAccent,
          tr('status_otp_pending_desc'),
        );
      case 'PHONE_VERIFIED':
        return _StatusMeta(
          Icons.phonelink_lock,
          Colors.tealAccent,
          tr('status_phone_verified_desc'),
        );
      default:
        return _StatusMeta(
          Icons.hourglass_top,
          Colors.orangeAccent,
          tr('status_pending_desc'),
        );
    }
  }
}

class _StatusMeta {
  final IconData icon;
  final Color color;
  final String description;
  const _StatusMeta(this.icon, this.color, this.description);
}

class PendingVerificationBanner extends StatelessWidget {
  const PendingVerificationBanner({super.key});

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<Map<String, dynamic>?>(
      valueListenable: KisanApiService.instance.userNotifier,
      builder: (context, user, _) {
        if (KisanApiService.instance.isVerified) {
          return const SizedBox.shrink();
        }
        final status = KisanApiService.instance.kycStatus;
        final reason = (user?['kyc_rejection_reason'] ?? '').toString();
        return Container(
          margin: const EdgeInsets.only(bottom: 12),
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: const Color(0xFF332006),
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: Colors.amberAccent.withValues(alpha: 0.55)),
          ),
          child: Row(
            children: [
              const Icon(Icons.verified_user_outlined, color: Colors.amberAccent),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${tr('verification_status')}: ${VerificationStatusScreen._localizedStatus(status)}',
                      style: const TextStyle(
                        color: Colors.amberAccent,
                        fontWeight: FontWeight.w700,
                        fontSize: 13,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      reason.isNotEmpty
                          ? reason
                          : tr('pending_banner_limited_access'),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(color: Colors.white70, fontSize: 12),
                    ),
                  ],
                ),
              ),
              TextButton(
                onPressed: () {
                  Navigator.push(
                    context,
                    MaterialPageRoute(
                      builder: (_) => const VerificationStatusScreen(),
                    ),
                  );
                },
                child: Text(
                  tr('view_status'),
                  style: const TextStyle(
                    color: Colors.amberAccent,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
