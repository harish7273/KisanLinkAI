import 'package:flutter/material.dart';

import '../services/kisan_api_service.dart';
import '../services/language_service.dart';
import '../widgets/language_switch_button.dart';
import 'verification_status_screen.dart';

class BuyerRegistrationScreen extends StatefulWidget {
  const BuyerRegistrationScreen({super.key});

  @override
  State<BuyerRegistrationScreen> createState() =>
      _BuyerRegistrationScreenState();
}

class _BuyerRegistrationScreenState
    extends State<BuyerRegistrationScreen> {
  final _formKey = GlobalKey<FormState>();

  final _nameController = TextEditingController();
  final _shopNameController = TextEditingController();
  final _usernameController = TextEditingController();
  final _emailController = TextEditingController();
  final _buyerOtherController = TextEditingController();
  final _businessRegController = TextEditingController();
  final _gstinController = TextEditingController();
  final _addressController = TextEditingController();
  final _stateController = TextEditingController(text: 'Tamil Nadu');
  final _districtController = TextEditingController(text: 'Coimbatore');
  final _villageController = TextEditingController();
  final _usualCropsController = TextEditingController(text: 'Vegetables, Fruits, Grains');
  final _monthlyVolController = TextEditingController(text: '500');
  final _idLast4Controller = TextEditingController();
  final _otpController = TextEditingController();
  final _passwordController = TextEditingController();
  final _confirmPasswordController = TextEditingController();

  String _buyerType = 'retailer';
  String _idType = 'Aadhaar';
  bool _loading = false;
  bool _sendingOtp = false;
  bool _consentGiven = false;
  String? _devOtpHint;
  bool _hidePassword = true;
  bool _hideConfirmPassword = true;

  static const Color orange = Color(0xFFFF9800);
  static const Color background = Color(0xFF080A08);
  static const Color card = Color(0xFF151515);

  @override
  void initState() {
    super.initState();
    LanguageService.currentLocaleNotifier.addListener(_onLangChanged);
  }

  void _onLangChanged() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    LanguageService.currentLocaleNotifier.removeListener(_onLangChanged);
    _nameController.dispose();
    _shopNameController.dispose();
    _usernameController.dispose();
    _emailController.dispose();
    _buyerOtherController.dispose();
    _businessRegController.dispose();
    _gstinController.dispose();
    _addressController.dispose();
    _stateController.dispose();
    _districtController.dispose();
    _villageController.dispose();
    _usualCropsController.dispose();
    _monthlyVolController.dispose();
    _idLast4Controller.dispose();
    _otpController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    super.dispose();
  }

  Future<void> _sendOtp() async {
    final phone = _usernameController.text.trim();
    if (phone.length < 10) {
      _showError(tr('enter_valid_phone'));
      return;
    }
    setState(() => _sendingOtp = true);
    try {
      final res = await KisanApiService.instance.sendOtp(phone: phone, role: 'buyer');
      if (mounted) {
        setState(() => _devOtpHint = res['dev_otp']?.toString());
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(tr('otp_sent_msg'))),
        );
      }
    } catch (e) {
      _showError(e.toString());
    } finally {
      if (mounted) setState(() => _sendingOtp = false);
    }
  }

  // ============================================================
  // REGISTER
  // ============================================================

  Future<void> _registerBuyer() async {
    if (!_formKey.currentState!.validate()) {
      return;
    }

    FocusScope.of(context).unfocus();

    if (_buyerType == 'other' && _buyerOtherController.text.trim().isEmpty) {
      _showError(tr('specify_other_buyer_type'));
      return;
    }
    if (!_consentGiven) {
      _showError(tr('consent_required_error'));
      return;
    }

    final confirmed = await _showReviewModal();
    if (confirmed != true) return;

    final name = _nameController.text.trim();
    final shopName = _shopNameController.text.trim();
    final phone = _usernameController.text.trim();
    final password = _passwordController.text;
    final state = _stateController.text.trim().isNotEmpty
        ? _stateController.text.trim()
        : 'Tamil Nadu';
    final district = _districtController.text.trim().isNotEmpty
        ? _districtController.text.trim()
        : 'Coimbatore';
    final address = _addressController.text.trim();
    final gstin = _gstinController.text.trim();
    final idLast4 = _idLast4Controller.text.trim();

    if (phone.length < 10) {
      _showError(tr('enter_valid_phone'));
      return;
    }

    setState(() {
      _loading = true;
    });

    try {
      final docs = <Map<String, String>>[
        {
          'doc_type': _idType.toUpperCase().replaceAll(' ', '_'),
          'masked_number': 'XXXX-$idLast4',
          'file_ref': 'buyer_id_${phone}_$idLast4.jpg',
        },
        if (gstin.isNotEmpty)
          {
            'doc_type': 'GST_CERTIFICATE',
            'masked_number': gstin,
            'file_ref': 'gst_$phone.pdf',
          },
        if (_businessRegController.text.trim().isNotEmpty)
          {
            'doc_type': 'BUSINESS_LICENSE',
            'masked_number': _businessRegController.text.trim(),
            'file_ref': 'bizreg_$phone.pdf',
          },
      ];

      await KisanApiService.instance.registerUser(
        name: name,
        phone: phone,
        password: password,
        role: 'buyer',
        preferredLanguage: LanguageService.currentLocaleNotifier.value,
        email: _emailController.text.trim(),
        locationId: 'loc_cbe_central',
        state: state,
        district: district,
        village: _villageController.text.trim(),
        address: address,
        buyerType: _buyerType,
        buyerTypeOther: _buyerOtherController.text.trim(),
        businessName: shopName,
        businessRegNo: _businessRegController.text.trim(),
        gstin: gstin,
        usualCrops: _usualCropsController.text.trim(),
        monthlyVolumeKg: double.tryParse(_monthlyVolController.text.trim()) ?? 500.0,
        idType: _idType,
        idNumberLast4: idLast4,
        documents: docs,
        consentGiven: _consentGiven,
        otpCode: _otpController.text.trim().isNotEmpty ? _otpController.text.trim() : null,
      );

      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'buyer',
      );
    } on KisanApiException catch (e) {
      _showError(e.message);
    } catch (e) {
      _showError(
        e.toString().replaceFirst(
          'Exception: ',
          '',
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
        });
      }
    }
  }

  // ============================================================
  // ERROR
  // ============================================================

  void _showError(String message) {
    if (!mounted) return;

    ScaffoldMessenger.of(context)
        .hideCurrentSnackBar();

    ScaffoldMessenger.of(context)
        .showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.red.shade700,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  // ============================================================
  // BUILD
  // ============================================================

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,

      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(
            24,
            12,
            24,
            30,
          ),

          child: Form(
            key: _formKey,

            child: Column(
              crossAxisAlignment:
                  CrossAxisAlignment.start,

              children: [
                // ==================================================
                // BACK
                // ==================================================

                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    IconButton(
                      onPressed: _loading
                          ? null
                          : () {
                              Navigator.pop(context);
                            },
                      icon: const Icon(
                        Icons.arrow_back_rounded,
                        color: Colors.white,
                      ),
                    ),
                    const LanguageSwitchButton(compact: true),
                  ],
                ),

                const SizedBox(height: 18),

                // ==================================================
                // ICON
                // ==================================================

                Center(
                  child: Container(
                    width: 78,
                    height: 78,

                    decoration: BoxDecoration(
                      color: orange.withValues(
                        alpha: 0.12,
                      ),
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: orange.withValues(
                          alpha: 0.35,
                        ),
                      ),
                    ),

                    child: const Icon(
                      Icons.storefront_rounded,
                      color: orange,
                      size: 40,
                    ),
                  ),
                ),

                const SizedBox(height: 18),

                // ==================================================
                // TITLE
                // ==================================================

                const Center(
                  child: Text(
                    'Create Buyer Account',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 27,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                ),

                const SizedBox(height: 7),

                const Center(
                  child: Text(
                    'Buy fresh produce directly from farmers',
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      color: Colors.white54,
                      fontSize: 12,
                    ),
                  ),
                ),

                const SizedBox(height: 30),

                // ==================================================
                // NAME
                // ==================================================

                _fieldLabel('Your Name'),

                const SizedBox(height: 7),

                TextFormField(
                  controller: _nameController,
                  enabled: !_loading,
                  textCapitalization:
                      TextCapitalization.words,
                  textInputAction:
                      TextInputAction.next,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                  ),
                  cursorColor: orange,
                  validator: (value) {
                    if (value == null ||
                        value.trim().isEmpty) {
                      return 'Enter your name';
                    }

                    if (value.trim().length < 2) {
                      return 'Enter a valid name';
                    }

                    return null;
                  },
                  decoration: _inputDecoration(
                    hint: 'Enter your name',
                    icon: Icons.person_outline_rounded,
                  ),
                ),

                const SizedBox(height: 17),

                // ==================================================
                // SHOP NAME
                // ==================================================

                _fieldLabel('Store / Shop Name'),

                const SizedBox(height: 7),

                TextFormField(
                  controller: _shopNameController,
                  enabled: !_loading,
                  textCapitalization:
                      TextCapitalization.words,
                  textInputAction:
                      TextInputAction.next,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                  ),
                  cursorColor: orange,
                  validator: (value) {
                    if (value == null ||
                        value.trim().isEmpty) {
                      return 'Enter your store or shop name';
                    }

                    return null;
                  },
                  decoration: _inputDecoration(
                    hint: 'Example: Green Valley Store',
                    icon: Icons.storefront_outlined,
                  ),
                ),

                const SizedBox(height: 17),

                // ==================================================
                // USERNAME
                // ==================================================

                _fieldLabel('Mobile Number'),

                const SizedBox(height: 7),

                TextFormField(
                  controller: _usernameController,
                  enabled: !_loading,
                  keyboardType: TextInputType.phone,
                  textInputAction:
                      TextInputAction.next,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                  ),
                  cursorColor: orange,
                  validator: (value) {
                    final phone =
                        value?.trim() ?? '';

                    if (phone.length < 10) {
                      return 'Enter 10-digit mobile number';
                    }

                    return null;
                  },
                  decoration: _inputDecoration(
                    hint: 'e.g. 9876543211',
                    icon: Icons.phone_outlined,
                  ),
                ),

                const SizedBox(height: 17),

                _fieldLabel(tr('buyer_type')),

                const SizedBox(height: 7),

                DropdownButtonFormField<String>(
                  initialValue: _buyerType,
                  dropdownColor: card,
                  isExpanded: true,
                  style: const TextStyle(color: Colors.white, fontSize: 14),
                  decoration: _inputDecoration(
                    hint: tr('select_buyer_type'),
                    icon: Icons.business_center_outlined,
                  ),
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
                  const SizedBox(height: 14),
                  _fieldLabel('${tr('specify_other_buyer_type')} *'),
                  const SizedBox(height: 7),
                  TextFormField(
                    controller: _buyerOtherController,
                    enabled: !_loading,
                    style: const TextStyle(color: Colors.white, fontSize: 14),
                    cursorColor: orange,
                    validator: (v) => (_buyerType == 'other' && (v == null || v.trim().isEmpty))
                        ? tr('specify_other_buyer_type')
                        : null,
                    decoration: _inputDecoration(
                      hint: tr('specify_other_buyer_hint'),
                      icon: Icons.edit_note,
                    ),
                  ),
                ],

                const SizedBox(height: 17),

                _fieldLabel('${tr('email')} (${tr('optional')})'),
                const SizedBox(height: 7),
                TextFormField(
                  controller: _emailController,
                  enabled: !_loading,
                  keyboardType: TextInputType.emailAddress,
                  style: const TextStyle(color: Colors.white, fontSize: 14),
                  cursorColor: orange,
                  decoration: _inputDecoration(
                    hint: 'buyer@business.in',
                    icon: Icons.email_outlined,
                  ),
                ),

                const SizedBox(height: 17),

                _fieldLabel(tr('address')),

                const SizedBox(height: 7),

                TextFormField(
                  controller: _addressController,
                  enabled: !_loading,
                  style: const TextStyle(color: Colors.white, fontSize: 14),
                  cursorColor: orange,
                  validator: (v) => (v == null || v.trim().isEmpty)
                      ? tr('enter_delivery_address')
                      : null,
                  decoration: _inputDecoration(
                    hint: tr('shop_address_hint'),
                    icon: Icons.location_on_outlined,
                  ),
                ),

                const SizedBox(height: 17),

                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel(tr('state_label')),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _stateController,
                            enabled: !_loading,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: tr('state_label'),
                              icon: Icons.public,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel(tr('district')),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _districtController,
                            enabled: !_loading,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: tr('district'),
                              icon: Icons.map_outlined,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 17),

                Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel('${tr('business_reg_no')} (${tr('optional')})'),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _businessRegController,
                            enabled: !_loading,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: 'FSSAI / Udyam / Trade No',
                              icon: Icons.badge_outlined,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel(tr('gstin_optional')),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _gstinController,
                            enabled: !_loading,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: 'GSTIN',
                              icon: Icons.receipt_long_outlined,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 17),

                Row(
                  children: [
                    Expanded(
                      flex: 2,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel(tr('usual_crops_label')),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _usualCropsController,
                            enabled: !_loading,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: 'Vegetables, Fruits',
                              icon: Icons.eco_outlined,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _fieldLabel(tr('monthly_volume_label')),
                          const SizedBox(height: 7),
                          TextFormField(
                            controller: _monthlyVolController,
                            enabled: !_loading,
                            keyboardType: TextInputType.number,
                            style: const TextStyle(color: Colors.white, fontSize: 14),
                            cursorColor: orange,
                            decoration: _inputDecoration(
                              hint: '500',
                              icon: Icons.scale_outlined,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 17),

                _fieldLabel('KYC ID Proof (For Ops Verification)'),

                const SizedBox(height: 7),

                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        value: _idType,
                        dropdownColor: card,
                        style: const TextStyle(color: Colors.white, fontSize: 13),
                        decoration: _inputDecoration(
                          hint: 'ID Type',
                          icon: Icons.badge_outlined,
                        ),
                        items: const ['Aadhaar', 'PAN', 'GST Certificate']
                            .map((t) => DropdownMenuItem(value: t, child: Text(t)))
                            .toList(),
                        onChanged: (v) {
                          if (v != null) setState(() => _idType = v);
                        },
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: TextFormField(
                        controller: _idLast4Controller,
                        enabled: !_loading,
                        keyboardType: TextInputType.number,
                        maxLength: 4,
                        style: const TextStyle(color: Colors.white, fontSize: 14),
                        cursorColor: orange,
                        validator: (v) => (v == null || v.trim().length != 4)
                            ? 'Last 4 digits'
                            : null,
                        decoration: _inputDecoration(
                          hint: 'Last 4 digits',
                          icon: Icons.pin_outlined,
                        ).copyWith(counterText: ''),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 17),

                // ==================================================
                // PASSWORD
                // ==================================================

                _fieldLabel('Password'),

                const SizedBox(height: 7),

                TextFormField(
                  controller: _passwordController,
                  enabled: !_loading,
                  obscureText: _hidePassword,
                  textInputAction:
                      TextInputAction.next,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                  ),
                  cursorColor: orange,
                  validator: (value) {
                    if (value == null ||
                        value.isEmpty) {
                      return 'Create a password';
                    }

                    if (value.length < 6) {
                      return 'Minimum 6 characters';
                    }

                    return null;
                  },
                  decoration: _inputDecoration(
                    hint: 'Create a password',
                    icon:
                        Icons.lock_outline_rounded,
                    suffix: IconButton(
                      onPressed: _loading
                          ? null
                          : () {
                              setState(() {
                                _hidePassword =
                                    !_hidePassword;
                              });
                            },
                      icon: Icon(
                        _hidePassword
                            ? Icons
                                .visibility_off_outlined
                            : Icons
                                .visibility_outlined,
                        color: Colors.white38,
                      ),
                    ),
                  ),
                ),

                const SizedBox(height: 17),

                // ==================================================
                // CONFIRM PASSWORD
                // ==================================================

                _fieldLabel('Confirm Password'),

                const SizedBox(height: 7),

                TextFormField(
                  controller:
                      _confirmPasswordController,
                  enabled: !_loading,
                  obscureText:
                      _hideConfirmPassword,
                  textInputAction:
                      TextInputAction.done,
                  onFieldSubmitted: (_) {
                    if (!_loading) {
                      _registerBuyer();
                    }
                  },
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                  ),
                  cursorColor: orange,
                  validator: (value) {
                    if (value == null ||
                        value.isEmpty) {
                      return 'Confirm your password';
                    }

                    if (value !=
                        _passwordController.text) {
                      return 'Passwords do not match';
                    }

                    return null;
                  },
                  decoration: _inputDecoration(
                    hint: 'Re-enter your password',
                    icon:
                        Icons.lock_reset_rounded,
                    suffix: IconButton(
                      onPressed: _loading
                          ? null
                          : () {
                              setState(() {
                                _hideConfirmPassword =
                                    !_hideConfirmPassword;
                              });
                            },
                      icon: Icon(
                        _hideConfirmPassword
                            ? Icons
                                .visibility_off_outlined
                            : Icons
                                .visibility_outlined,
                        color: Colors.white38,
                      ),
                    ),
                  ),
                ),

                const SizedBox(height: 17),

                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: card,
                    borderRadius: BorderRadius.circular(12),
                    border: Border.all(color: Colors.white12),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        tr('optional_otp_verification'),
                        style: const TextStyle(color: Colors.white70, fontSize: 12),
                      ),
                      if (_devOtpHint != null)
                        Padding(
                          padding: const EdgeInsets.only(top: 4),
                          child: Text(
                            'Dev/Sample OTP: $_devOtpHint',
                            style: const TextStyle(color: orange, fontSize: 12),
                          ),
                        ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Expanded(
                            child: TextFormField(
                              controller: _otpController,
                              enabled: !_loading,
                              keyboardType: TextInputType.number,
                              style: const TextStyle(color: Colors.white, fontSize: 14),
                              decoration: _inputDecoration(
                                hint: tr('enter_otp'),
                                icon: Icons.sms_outlined,
                              ),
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
                  activeColor: orange,
                  onChanged: _loading
                      ? null
                      : (v) => setState(() => _consentGiven = v == true),
                  title: Text(
                    tr('consent_checkbox_label'),
                    style: const TextStyle(color: Colors.white70, fontSize: 12.5),
                  ),
                ),

                const SizedBox(height: 15),

                // ==================================================
                // REGISTER BUTTON
                // ==================================================

                SizedBox(
                  width: double.infinity,
                  height: 55,

                  child: ElevatedButton(
                    onPressed:
                        _loading
                            ? null
                            : _registerBuyer,

                    style:
                        ElevatedButton.styleFrom(
                      backgroundColor: orange,
                      foregroundColor: Colors.black,
                      disabledBackgroundColor:
                          orange.withValues(
                        alpha: 0.45,
                      ),
                      elevation: 0,
                      shape:
                          RoundedRectangleBorder(
                        borderRadius:
                            BorderRadius.circular(
                          15,
                        ),
                      ),
                    ),

                    child: _loading
                        ? const SizedBox(
                            width: 23,
                            height: 23,
                            child:
                                CircularProgressIndicator(
                              color: Colors.black,
                              strokeWidth: 2.5,
                            ),
                          )
                        : const Row(
                            mainAxisAlignment:
                                MainAxisAlignment.center,
                            children: [
                              Icon(
                                Icons
                                    .person_add_alt_1_rounded,
                                size: 20,
                              ),
                              SizedBox(width: 8),
                              Text(
                                'Create Account',
                                style: TextStyle(
                                  fontSize: 15,
                                  fontWeight:
                                      FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                  ),
                ),

                const SizedBox(height: 18),

                // ==================================================
                // LOGIN LINK
                // ==================================================

                Row(
                  mainAxisAlignment:
                      MainAxisAlignment.center,

                  children: [
                    const Text(
                      'Already have an account?',
                      style: TextStyle(
                        color: Colors.white54,
                        fontSize: 12,
                      ),
                    ),

                    TextButton(
                      onPressed: _loading
                          ? null
                          : () {
                              Navigator.pop(
                                context,
                              );
                            },
                      child: const Text(
                        'Login',
                        style: TextStyle(
                          color: orange,
                          fontSize: 13,
                          fontWeight:
                              FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 12),

                const Center(
                  child: Text(
                    'KisanAI • Fresh from Farms',
                    style: TextStyle(
                      color: Colors.white24,
                      fontSize: 10,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  // ============================================================
  // LABEL
  // ============================================================

  Future<bool?> _showReviewModal() {
    final buyerDisplay = _buyerType == 'other'
        ? '${tr('other_specify')}: ${_buyerOtherController.text.trim()}'
        : _buyerType;
    return showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: card,
        title: Text(
          tr('review_before_submit'),
          style: const TextStyle(color: orange, fontWeight: FontWeight.bold),
        ),
        content: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              _reviewRow(tr('full_name'), _nameController.text.trim()),
              _reviewRow(tr('business_name'), _shopNameController.text.trim()),
              _reviewRow(tr('buyer_type'), buyerDisplay),
              _reviewRow(tr('phone_number'), _usernameController.text.trim()),
              _reviewRow(
                tr('district'),
                '${_districtController.text.trim()}, ${_stateController.text.trim()}',
              ),
              _reviewRow(tr('usual_crops_label'), _usualCropsController.text.trim()),
              const SizedBox(height: 8),
              Text(
                tr('verification_pending_notice'),
                style: const TextStyle(color: Colors.white70, fontSize: 12),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(tr('back_button'), style: const TextStyle(color: Colors.white70)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: orange, foregroundColor: Colors.black),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(tr('submit_application')),
          ),
        ],
      ),
    );
  }

  Widget _reviewRow(String label, String val) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 3),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SizedBox(
              width: 110,
              child: Text(label, style: const TextStyle(color: Colors.white54, fontSize: 12)),
            ),
            Expanded(
              child: Text(val, style: const TextStyle(color: Colors.white, fontSize: 12.5)),
            ),
          ],
        ),
      );

  Widget _fieldLabel(String text) {
    return Text(
      text,
      style: const TextStyle(
        color: Colors.white,
        fontSize: 13,
        fontWeight: FontWeight.w600,
      ),
    );
  }

  // ============================================================
  // INPUT
  // ============================================================

  InputDecoration _inputDecoration({
    required String hint,
    required IconData icon,
    Widget? suffix,
  }) {
    return InputDecoration(
      hintText: hint,

      hintStyle: const TextStyle(
        color: Colors.white30,
        fontSize: 13,
      ),

      prefixIcon: Icon(
        icon,
        color: Colors.white38,
        size: 21,
      ),

      suffixIcon: suffix,

      filled: true,
      fillColor: card,

      contentPadding:
          const EdgeInsets.symmetric(
        horizontal: 15,
        vertical: 16,
      ),

      border: OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide: BorderSide.none,
      ),

      enabledBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide: BorderSide(
          color: Colors.white.withValues(
            alpha: 0.06,
          ),
        ),
      ),

      focusedBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide: const BorderSide(
          color: orange,
          width: 1.2,
        ),
      ),

      errorBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide: const BorderSide(
          color: Colors.redAccent,
        ),
      ),

      focusedErrorBorder:
          OutlineInputBorder(
        borderRadius:
            BorderRadius.circular(14),
        borderSide: const BorderSide(
          color: Colors.redAccent,
        ),
      ),
    );
  }
}