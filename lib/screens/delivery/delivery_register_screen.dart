import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../../constants/colors.dart';
import '../../services/kisan_api_service.dart';
import '../../services/language_service.dart';
import '../../widgets/language_switch_button.dart';
import '../verification_status_screen.dart';

class DeliveryRegisterScreen extends StatefulWidget {
  const DeliveryRegisterScreen({super.key});

  @override
  State<DeliveryRegisterScreen> createState() => _DeliveryRegisterScreenState();
}

class _DeliveryRegisterScreenState extends State<DeliveryRegisterScreen> {
  final _formKey = GlobalKey<FormState>();

  int _step = 0; // 0: Personal, 1: Vehicle & Area, 2: Compliance & Docs, 3: Review & Submit
  bool _submitting = false;
  bool _hidePassword = true;
  bool _consentGiven = false;

  // Step 0 Controllers
  final _nameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passwordCtrl = TextEditingController();
  final _confirmPasswordCtrl = TextEditingController();
  final _emergencyCtrl = TextEditingController();
  String _partnerType = 'own_vehicle';

  // Step 1 Controllers
  final _stateCtrl = TextEditingController(text: 'Tamil Nadu');
  final _districtCtrl = TextEditingController(text: 'Coimbatore');
  final _villageCtrl = TextEditingController();
  final _addressCtrl = TextEditingController();
  final _districtsCoveredCtrl = TextEditingController(text: 'Coimbatore, Tiruppur, Erode');
  final _availabilityCtrl = TextEditingController(text: '06:00 AM - 08:00 PM');

  List<Map<String, dynamic>> _vehicleOptions =
      KisanApiService.defaultVehicleOptions
          .map((e) => Map<String, dynamic>.from(e))
          .toList();
  String _selectedVehicleId = 'mini_goods_carrier';
  final _vehicleOtherCtrl = TextEditingController();
  final _vehicleSpecsCtrl = TextEditingController();
  final _capacityCtrl = TextEditingController(text: '1200');
  bool _hasColdChain = false;

  // Step 2 Controllers
  final _plateCtrl = TextEditingController();
  final _dlCtrl = TextEditingController();
  final _rcCtrl = TextEditingController();
  final _insuranceCtrl = TextEditingController();
  final _permitCtrl = TextEditingController();
  final _experienceCtrl = TextEditingController(text: '2');
  String _idType = 'Aadhaar';
  final _idLast4Ctrl = TextEditingController();
  final _otpCtrl = TextEditingController();
  String? _devOtpHint;
  bool _sendingOtp = false;

  static const Color gold = Color(0xFFFFC107);

  @override
  void initState() {
    super.initState();
    LanguageService.currentLocaleNotifier.addListener(_onLangChanged);
    _loadVehicleOptions();
  }

  @override
  void dispose() {
    LanguageService.currentLocaleNotifier.removeListener(_onLangChanged);
    _nameCtrl.dispose();
    _phoneCtrl.dispose();
    _emailCtrl.dispose();
    _passwordCtrl.dispose();
    _confirmPasswordCtrl.dispose();
    _emergencyCtrl.dispose();
    _stateCtrl.dispose();
    _districtCtrl.dispose();
    _villageCtrl.dispose();
    _addressCtrl.dispose();
    _districtsCoveredCtrl.dispose();
    _availabilityCtrl.dispose();
    _vehicleOtherCtrl.dispose();
    _vehicleSpecsCtrl.dispose();
    _capacityCtrl.dispose();
    _plateCtrl.dispose();
    _dlCtrl.dispose();
    _rcCtrl.dispose();
    _insuranceCtrl.dispose();
    _permitCtrl.dispose();
    _experienceCtrl.dispose();
    _idLast4Ctrl.dispose();
    _otpCtrl.dispose();
    super.dispose();
  }

  void _onLangChanged() {
    if (mounted) setState(() {});
  }

  Future<void> _loadVehicleOptions() async {
    final opts = await KisanApiService.instance.getVehicleOptions();
    if (mounted && opts.isNotEmpty) {
      setState(() {
        _vehicleOptions = opts;
        _applySelectedVehicleDefaults(_selectedVehicleId);
      });
    }
  }

  Map<String, dynamic> get _currentVehicleOption => _vehicleOptions.firstWhere(
        (o) => o['id'] == _selectedVehicleId,
        orElse: () => _vehicleOptions.first,
      );

  void _applySelectedVehicleDefaults(String id) {
    final opt = _vehicleOptions.firstWhere(
      (o) => o['id'] == id,
      orElse: () => _vehicleOptions.first,
    );
    _capacityCtrl.text = (opt['default_capacity_kg'] ?? 1000).toString();
    _hasColdChain = opt['cold_chain_supported'] == true;
  }

  String _vehicleLabel(Map<String, dynamic> opt) {
    final locale = LanguageService.currentLocaleNotifier.value;
    return opt['label_$locale']?.toString() ??
        opt['label_en']?.toString() ??
        opt['id'].toString();
  }

  Future<void> _sendOtp() async {
    final phone = _phoneCtrl.text.trim();
    if (phone.length < 10) {
      _toast(tr('enter_valid_phone'), isError: true);
      return;
    }
    setState(() => _sendingOtp = true);
    try {
      final res = await KisanApiService.instance.sendOtp(
        phone: phone,
        role: 'delivery_partner',
      );
      if (mounted) {
        setState(() => _devOtpHint = res['dev_otp']?.toString());
        _toast(tr('otp_sent_msg'));
      }
    } catch (e) {
      _toast(e.toString(), isError: true);
    } finally {
      if (mounted) setState(() => _sendingOtp = false);
    }
  }

  bool _validateCurrentStep() {
    if (_step == 0) {
      if (_nameCtrl.text.trim().length < 2) {
        _toast(tr('enter_name'), isError: true);
        return false;
      }
      if (_phoneCtrl.text.trim().length < 10) {
        _toast(tr('enter_valid_phone'), isError: true);
        return false;
      }
      if (_passwordCtrl.text.length < 4) {
        _toast(tr('password_min_length'), isError: true);
        return false;
      }
      if (_passwordCtrl.text != _confirmPasswordCtrl.text) {
        _toast(tr('passwords_do_not_match'), isError: true);
        return false;
      }
    } else if (_step == 1) {
      if (_districtCtrl.text.trim().isEmpty || _addressCtrl.text.trim().isEmpty) {
        _toast(tr('enter_location_and_address'), isError: true);
        return false;
      }
      if (_selectedVehicleId == 'other' &&
          _vehicleOtherCtrl.text.trim().isEmpty) {
        _toast(tr('specify_other_vehicle_desc'), isError: true);
        return false;
      }
      if ((double.tryParse(_capacityCtrl.text.trim()) ?? 0) <= 0) {
        _toast(tr('enter_vehicle_capacity'), isError: true);
        return false;
      }
    } else if (_step == 2) {
      final opt = _currentVehicleOption;
      if (opt['requires_dl'] == true && _dlCtrl.text.trim().isEmpty) {
        _toast(tr('enter_driving_licence'), isError: true);
        return false;
      }
      if (opt['requires_rc'] == true && _plateCtrl.text.trim().isEmpty) {
        _toast(tr('enter_vehicle_plate'), isError: true);
        return false;
      }
      if (opt['requires_insurance'] == true && _insuranceCtrl.text.trim().isEmpty) {
        _toast(tr('enter_vehicle_insurance'), isError: true);
        return false;
      }
      if (opt['requires_permit'] == true && _permitCtrl.text.trim().isEmpty) {
        _toast(tr('enter_vehicle_permit'), isError: true);
        return false;
      }
      if (_idLast4Ctrl.text.trim().length != 4) {
        _toast(tr('enter_id_last4'), isError: true);
        return false;
      }
      if (!_consentGiven) {
        _toast(tr('consent_required_error'), isError: true);
        return false;
      }
    }
    return true;
  }

  Future<void> _submitRegistration() async {
    if (!_validateCurrentStep()) return;
    setState(() => _submitting = true);
    try {
      final opt = _currentVehicleOption;
      final vehicleTypeLabel = _selectedVehicleId == 'other'
          ? _vehicleOtherCtrl.text.trim()
          : (opt['label_en']?.toString() ?? 'Other');

      final docs = <Map<String, String>>[
        {
          'doc_type': _idType.toUpperCase().replaceAll(' ', '_'),
          'masked_number': 'XXXX-${_idLast4Ctrl.text.trim()}',
          'file_ref': 'dl_kyc_${_phoneCtrl.text.trim()}',
        },
        if (_dlCtrl.text.trim().isNotEmpty)
          {
            'doc_type': 'DRIVING_LICENCE',
            'masked_number': _dlCtrl.text.trim(),
            'file_ref': 'dl_${_dlCtrl.text.trim()}',
          },
        if (_rcCtrl.text.trim().isNotEmpty)
          {
            'doc_type': 'RC_BOOK',
            'masked_number': _rcCtrl.text.trim(),
            'file_ref': 'rc_${_rcCtrl.text.trim()}',
          },
        if (_insuranceCtrl.text.trim().isNotEmpty)
          {
            'doc_type': 'INSURANCE',
            'masked_number': _insuranceCtrl.text.trim(),
            'file_ref': 'ins_${_insuranceCtrl.text.trim()}',
          },
      ];

      await KisanApiService.instance.registerUser(
        name: _nameCtrl.text.trim(),
        phone: _phoneCtrl.text.trim(),
        password: _passwordCtrl.text,
        role: 'delivery_partner',
        preferredLanguage: LanguageService.currentLocaleNotifier.value,
        email: _emailCtrl.text.trim(),
        locationId: 'loc_cbe_central',
        state: _stateCtrl.text.trim(),
        district: _districtCtrl.text.trim(),
        village: _villageCtrl.text.trim(),
        address: _addressCtrl.text.trim(),
        partnerType: _partnerType,
        vehicleCategory: _selectedVehicleId,
        vehicleType: vehicleTypeLabel,
        vehicleTypeOther: _vehicleOtherCtrl.text.trim(),
        vehicleSpecs: _vehicleSpecsCtrl.text.trim(),
        plateNumber: _plateCtrl.text.trim().toUpperCase(),
        capacityKg: double.tryParse(_capacityCtrl.text.trim()) ?? 1000.0,
        hasColdChain: _hasColdChain,
        drivingLicence: _dlCtrl.text.trim(),
        rcNumber: _rcCtrl.text.trim(),
        insurance: _insuranceCtrl.text.trim(),
        permitNumber: _permitCtrl.text.trim(),
        experienceYears: int.tryParse(_experienceCtrl.text.trim()) ?? 1,
        districtsCovered: _districtsCoveredCtrl.text.trim(),
        availabilityHours: _availabilityCtrl.text.trim(),
        idType: _idType,
        idNumberLast4: _idLast4Ctrl.text.trim(),
        documents: docs,
        emergencyContact: _emergencyCtrl.text.trim(),
        consentGiven: _consentGiven,
        otpCode: _otpCtrl.text.trim().isNotEmpty ? _otpCtrl.text.trim() : null,
      );

      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'delivery_partner',
      );
    } on KisanApiException catch (e) {
      _toast(e.message, isError: true);
    } catch (e) {
      _toast(tr('registration_failed_retry'), isError: true);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  void _toast(String msg, {bool isError = false}) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg),
        backgroundColor: isError ? Colors.red.shade700 : Colors.green.shade700,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final stepTitles = [
      tr('step_personal_details'),
      tr('step_vehicle_location'),
      tr('step_documents_consent'),
      tr('step_review_submit'),
    ];

    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(
        backgroundColor: AppColors.surface,
        elevation: 0,
        title: Text(
          tr('delivery_registration_title'),
          style: GoogleFonts.poppins(fontSize: 16, fontWeight: FontWeight.w600),
        ),
        actions: const [
          Padding(
            padding: EdgeInsets.symmetric(vertical: 8, horizontal: 10),
            child: LanguageSwitchButton(compact: true),
          ),
        ],
      ),
      body: Form(
        key: _formKey,
        child: Column(
          children: [
            // Progress bar
            Container(
              color: AppColors.surface,
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        '${tr('step_label')} ${_step + 1}/4: ${stepTitles[_step]}',
                        style: const TextStyle(
                          color: gold,
                          fontWeight: FontWeight.w700,
                          fontSize: 13,
                        ),
                      ),
                      Text(
                        '${((_step + 1) * 25)}%',
                        style: const TextStyle(color: Colors.white54, fontSize: 12),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  LinearProgressIndicator(
                    value: (_step + 1) / 4,
                    backgroundColor: Colors.white12,
                    color: gold,
                    minHeight: 5,
                    borderRadius: BorderRadius.circular(4),
                  ),
                ],
              ),
            ),

            Expanded(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: _buildStepBody(),
              ),
            ),

            // Navigation Footer
            SafeArea(
              child: Container(
                padding: const EdgeInsets.fromLTRB(16, 10, 16, 14),
                decoration: const BoxDecoration(
                  color: AppColors.surface,
                  border: Border(top: BorderSide(color: AppColors.border)),
                ),
                child: Row(
                  children: [
                    if (_step > 0)
                      Expanded(
                        child: OutlinedButton(
                          style: OutlinedButton.styleFrom(
                            foregroundColor: Colors.white,
                            side: const BorderSide(color: AppColors.border),
                            padding: const EdgeInsets.symmetric(vertical: 14),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                          onPressed: _submitting
                              ? null
                              : () => setState(() => _step -= 1),
                          child: Text(tr('back_button')),
                        ),
                      ),
                    if (_step > 0) const SizedBox(width: 12),
                    Expanded(
                      flex: 2,
                      child: ElevatedButton(
                        style: ElevatedButton.styleFrom(
                          backgroundColor: gold,
                          foregroundColor: Colors.black,
                          padding: const EdgeInsets.symmetric(vertical: 14),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12),
                          ),
                        ),
                        onPressed: _submitting
                            ? null
                            : () {
                                if (_step < 3) {
                                  if (_validateCurrentStep()) {
                                    setState(() => _step += 1);
                                  }
                                } else {
                                  _submitRegistration();
                                }
                              },
                        child: _submitting
                            ? const SizedBox(
                                width: 20,
                                height: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2.2,
                                  color: Colors.black,
                                ),
                              )
                            : Text(
                                _step < 3
                                    ? tr('next_step')
                                    : tr('submit_application'),
                                style: const TextStyle(
                                  fontWeight: FontWeight.w700,
                                  fontSize: 15,
                                ),
                              ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStepBody() {
    switch (_step) {
      case 0:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              tr('partner_type_label'),
              style: const TextStyle(color: Colors.white70, fontSize: 13),
            ),
            const SizedBox(height: 8),
            SegmentedButton<String>(
              segments: [
                ButtonSegment(
                  value: 'own_vehicle',
                  label: Text(tr('own_vehicle')),
                  icon: const Icon(Icons.local_shipping_outlined),
                ),
                ButtonSegment(
                  value: 'company_driver',
                  label: Text(tr('company_driver')),
                  icon: const Icon(Icons.badge_outlined),
                ),
              ],
              selected: {_partnerType},
              onSelectionChanged: (s) => setState(() => _partnerType = s.first),
            ),
            const SizedBox(height: 14),
            _input(_nameCtrl, tr('full_name'), Icons.person_outline),
            const SizedBox(height: 12),
            _input(
              _phoneCtrl,
              tr('phone_number'),
              Icons.phone_outlined,
              keyboardType: TextInputType.phone,
            ),
            const SizedBox(height: 12),
            _input(
              _emailCtrl,
              '${tr('email')} (${tr('optional')})',
              Icons.email_outlined,
              keyboardType: TextInputType.emailAddress,
            ),
            const SizedBox(height: 12),
            _input(
              _emergencyCtrl,
              tr('emergency_contact'),
              Icons.contact_phone_outlined,
              keyboardType: TextInputType.phone,
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _passwordCtrl,
              obscureText: _hidePassword,
              style: const TextStyle(color: Colors.white),
              decoration: _deco(tr('password'), Icons.lock_outline).copyWith(
                suffixIcon: IconButton(
                  icon: Icon(
                    _hidePassword ? Icons.visibility_off : Icons.visibility,
                    color: Colors.white54,
                  ),
                  onPressed: () => setState(() => _hidePassword = !_hidePassword),
                ),
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _confirmPasswordCtrl,
              obscureText: _hidePassword,
              style: const TextStyle(color: Colors.white),
              decoration: _deco(tr('confirm_password'), Icons.lock_reset),
            ),
          ],
        );

      case 1:
        final opt = _currentVehicleOption;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            DropdownButtonFormField<String>(
              initialValue: _selectedVehicleId,
              isExpanded: true,
              dropdownColor: AppColors.card,
              style: const TextStyle(color: Colors.white, fontSize: 14),
              decoration: _deco(tr('vehicle_category_label'), Icons.local_shipping),
              items: _vehicleOptions
                  .map(
                    (o) => DropdownMenuItem<String>(
                      value: o['id'].toString(),
                      child: Text(
                        _vehicleLabel(o),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  )
                  .toList(),
              onChanged: (v) {
                if (v != null) {
                  setState(() {
                    _selectedVehicleId = v;
                    _applySelectedVehicleDefaults(v);
                  });
                }
              },
            ),
            if (_selectedVehicleId == 'other') ...[
              const SizedBox(height: 12),
              _input(
                _vehicleOtherCtrl,
                '${tr('specify_other_vehicle_desc')} *',
                Icons.edit_note,
              ),
            ],
            const SizedBox(height: 12),
            _input(
              _vehicleSpecsCtrl,
              tr('vehicle_make_model_optional'),
              Icons.directions_car_filled_outlined,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: _input(
                    _capacityCtrl,
                    tr('capacity_kg_label'),
                    Icons.scale,
                    keyboardType: TextInputType.number,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(
                      tr('cold_chain_label'),
                      style: const TextStyle(color: Colors.white, fontSize: 12.5),
                    ),
                    value: _hasColdChain,
                    activeThumbColor: gold,
                    onChanged: (val) => setState(() => _hasColdChain = val),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(child: _input(_stateCtrl, tr('state_label'), Icons.public)),
                const SizedBox(width: 10),
                Expanded(
                  child: _input(_districtCtrl, tr('district'), Icons.location_city),
                ),
              ],
            ),
            const SizedBox(height: 12),
            _input(_villageCtrl, tr('village_town'), Icons.home_work_outlined),
            const SizedBox(height: 12),
            _input(_addressCtrl, tr('address'), Icons.location_on_outlined),
            const SizedBox(height: 12),
            _input(
              _districtsCoveredCtrl,
              tr('service_districts_label'),
              Icons.alt_route,
            ),
            const SizedBox(height: 12),
            _input(
              _availabilityCtrl,
              tr('availability_hours_label'),
              Icons.schedule,
            ),
            if (opt['requires_permit'] == true) ...[
              const SizedBox(height: 10),
              Text(
                tr('commercial_permit_notice'),
                style: const TextStyle(color: Colors.amberAccent, fontSize: 12),
              ),
            ],
          ],
        );

      case 2:
        final opt = _currentVehicleOption;
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _input(
              _plateCtrl,
              opt['requires_rc'] == true
                  ? '${tr('vehicle_number')} *'
                  : tr('vehicle_number'),
              Icons.confirmation_number_outlined,
            ),
            const SizedBox(height: 12),
            _input(
              _dlCtrl,
              opt['requires_dl'] == true
                  ? '${tr('driving_licence')} *'
                  : tr('driving_licence'),
              Icons.credit_card,
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: _input(
                    _rcCtrl,
                    tr('rc_number'),
                    Icons.assignment_outlined,
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _input(
                    _experienceCtrl,
                    tr('experience_years'),
                    Icons.work_history_outlined,
                    keyboardType: TextInputType.number,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            _input(
              _insuranceCtrl,
              opt['requires_insurance'] == true
                  ? '${tr('insurance_number')} *'
                  : tr('insurance_number'),
              Icons.shield_outlined,
            ),
            if (opt['requires_permit'] == true) ...[
              const SizedBox(height: 12),
              _input(
                _permitCtrl,
                '${tr('permit_number')} *',
                Icons.verified_outlined,
              ),
            ],
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    initialValue: _idType,
                    dropdownColor: AppColors.card,
                    style: const TextStyle(color: Colors.white),
                    decoration: _deco(tr('id_type_label'), Icons.badge),
                    items: const ['Aadhaar', 'PAN', 'Driving Licence']
                        .map((e) => DropdownMenuItem(value: e, child: Text(e)))
                        .toList(),
                    onChanged: (v) {
                      if (v != null) setState(() => _idType = v);
                    },
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: _input(
                    _idLast4Ctrl,
                    tr('id_last4_label'),
                    Icons.pin,
                    keyboardType: TextInputType.number,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            // Optional inline Phone OTP verification
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    tr('optional_otp_verification'),
                    style: const TextStyle(color: Colors.white70, fontSize: 12.5),
                  ),
                  if (_devOtpHint != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Text(
                        'Dev/Sample OTP: $_devOtpHint',
                        style: const TextStyle(color: Colors.amberAccent, fontSize: 12),
                      ),
                    ),
                  const SizedBox(height: 8),
                  Row(
                    children: [
                      Expanded(
                        child: _input(
                          _otpCtrl,
                          tr('enter_otp'),
                          Icons.sms_outlined,
                          keyboardType: TextInputType.number,
                        ),
                      ),
                      const SizedBox(width: 8),
                      OutlinedButton(
                        onPressed: _sendingOtp ? null : _sendOtp,
                        child: Text(_sendingOtp ? '...' : tr('send_otp')),
                      ),
                    ],
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
            CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              value: _consentGiven,
              activeColor: gold,
              onChanged: (val) => setState(() => _consentGiven = val == true),
              title: Text(
                tr('consent_checkbox_label'),
                style: const TextStyle(color: Colors.white, fontSize: 12.5),
              ),
            ),
          ],
        );

      case 3:
      default:
        final opt = _currentVehicleOption;
        final vehicleDisplay = _selectedVehicleId == 'other'
            ? '${_vehicleLabel(opt)}: ${_vehicleOtherCtrl.text.trim()}'
            : _vehicleLabel(opt);
        final rows = <MapEntry<String, String>>[
          MapEntry(tr('full_name'), _nameCtrl.text.trim()),
          MapEntry(tr('phone_number'), _phoneCtrl.text.trim()),
          MapEntry(tr('partner_type_label'), _partnerType),
          MapEntry(tr('vehicle_type'), vehicleDisplay),
          MapEntry(tr('capacity_kg_label'), '${_capacityCtrl.text.trim()} kg'),
          MapEntry(tr('vehicle_number'), _plateCtrl.text.trim().toUpperCase()),
          MapEntry(tr('driving_licence'), _dlCtrl.text.trim()),
          MapEntry(tr('district'), '${_districtCtrl.text.trim()}, ${_stateCtrl.text.trim()}'),
          MapEntry(tr('service_districts_label'), _districtsCoveredCtrl.text.trim()),
        ];
        return Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: AppColors.surface,
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: gold.withValues(alpha: 0.45)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                tr('review_before_submit'),
                style: GoogleFonts.poppins(
                  color: gold,
                  fontWeight: FontWeight.w700,
                  fontSize: 15,
                ),
              ),
              const SizedBox(height: 12),
              ...rows.map(
                (r) => Padding(
                  padding: const EdgeInsets.symmetric(vertical: 5),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      SizedBox(
                        width: 135,
                        child: Text(
                          r.key,
                          style: const TextStyle(color: Colors.white54, fontSize: 12.5),
                        ),
                      ),
                      Expanded(
                        child: Text(
                          r.value.isEmpty ? '-' : r.value,
                          style: const TextStyle(
                            color: Colors.white,
                            fontWeight: FontWeight.w600,
                            fontSize: 13,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Text(
                tr('verification_pending_notice'),
                style: const TextStyle(color: Colors.white70, fontSize: 12.5),
              ),
            ],
          ),
        );
    }
  }

  Widget _input(
    TextEditingController ctrl,
    String label,
    IconData icon, {
    TextInputType? keyboardType,
  }) =>
      TextField(
        controller: ctrl,
        keyboardType: keyboardType,
        style: const TextStyle(color: Colors.white, fontSize: 14),
        decoration: _deco(label, icon),
      );

  InputDecoration _deco(String label, IconData icon) => InputDecoration(
        labelText: label,
        labelStyle: const TextStyle(color: Colors.white60, fontSize: 12.5),
        prefixIcon: Icon(icon, color: gold, size: 19),
        filled: true,
        fillColor: AppColors.card,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(12),
          borderSide: BorderSide.none,
        ),
      );
}
