import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'delivery_home_screen.dart';
import 'delivery_register_screen.dart';
import '../verification_status_screen.dart';
import '../../services/kisan_api_service.dart';
import '../../services/language_service.dart';
import '../../widgets/server_config_dialog.dart';

class DeliveryLoginScreen extends StatefulWidget {
  const DeliveryLoginScreen({super.key});

  @override
  State<DeliveryLoginScreen> createState() => _DeliveryLoginScreenState();
}

class _DeliveryLoginScreenState extends State<DeliveryLoginScreen> {
  static const Color yellow = Color(0xFFFFC107);
  static const Color background = Color(0xFF080A08);
  static const Color card = Color(0xFF151515);

  bool isLogin = true;
  bool loading = false;
  bool hidePassword = true;

  final _phoneController = TextEditingController();
  final _passwordController = TextEditingController();
  final _nameController = TextEditingController();
  final _vehicleNumberController = TextEditingController();
  final _dlController = TextEditingController();
  final _rcController = TextEditingController();
  final _insuranceController = TextEditingController();
  final _idLast4Controller = TextEditingController();
  final _capacityController = TextEditingController(text: '500');
  String selectedVehicleType = 'Mini-Truck';
  bool hasColdChain = false;

  final List<String> vehicleTypes = ['Bike', 'Scooter', 'Mini-Truck', 'Reefer Van', 'EV Cargo'];

  @override
  void dispose() {
    _phoneController.dispose();
    _passwordController.dispose();
    _nameController.dispose();
    _vehicleNumberController.dispose();
    _dlController.dispose();
    _rcController.dispose();
    _insuranceController.dispose();
    _idLast4Controller.dispose();
    _capacityController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final phone = _phoneController.text.trim();
    final password = _passwordController.text.trim();

    if (phone.length < 10 || password.isEmpty) {
      _snack('Please enter a valid 10-digit phone number and password');
      return;
    }

    setState(() => loading = true);

    try {
      if (isLogin) {
        final result = await KisanApiService.instance.loginWithPasswordOrRecoverFirebase(
          phone: phone,
          password: password,
          role: 'delivery_partner',
        );
        if (mounted && result['offline'] == true) {
          _snack('Cloud server offline — exploring with your saved account in sample mode', isError: false);
        }
      } else {
        final name = _nameController.text.trim();
        final vehicleNum = _vehicleNumberController.text.trim();
        final dl = _dlController.text.trim();
        final rc = _rcController.text.trim();
        final ins = _insuranceController.text.trim();
        final idLast4 = _idLast4Controller.text.trim();

        if (name.isEmpty || vehicleNum.isEmpty || dl.isEmpty || rc.isEmpty) {
          throw Exception('Please fill name, vehicle number, driving licence, and RC number.');
        }

        final docs = <Map<String, String>>[
          {
            'doc_type': 'DRIVING_LICENCE',
            'masked_number': dl,
            'file_ref': 'dl_${phone}_doc.jpg',
          },
          {
            'doc_type': 'VEHICLE_RC',
            'masked_number': rc,
            'file_ref': 'rc_${phone}_doc.jpg',
          },
          if (ins.isNotEmpty)
            {
              'doc_type': 'INSURANCE',
              'masked_number': ins,
              'file_ref': 'ins_${phone}_doc.pdf',
            },
          if (idLast4.length == 4)
            {
              'doc_type': 'AADHAAR',
              'masked_number': 'XXXX-$idLast4',
              'file_ref': 'dl_id_${phone}_$idLast4.jpg',
            },
        ];

        await KisanApiService.instance.registerUser(
          name: name,
          phone: phone,
          password: password,
          role: 'delivery_partner',
          preferredLanguage: LanguageService.currentLocaleNotifier.value,
          locationId: 'loc_cbe_central',
          district: 'Coimbatore',
          vehicleType: selectedVehicleType,
          plateNumber: vehicleNum,
          capacityKg: double.tryParse(_capacityController.text.trim()) ?? 500.0,
          hasColdChain: hasColdChain,
          drivingLicence: dl,
          rcNumber: rc,
          insurance: ins,
          idType: 'Aadhaar',
          idNumberLast4: idLast4,
          documents: docs,
        );
      }

      if (!mounted) return;
      await VerificationStatusScreen.navigateAfterAuth(
        context,
        fallbackRole: 'delivery_partner',
      );
    } on KisanApiException catch (e) {
      _snack(e.message);
    } catch (e) {
      _snack(e.toString().replaceAll('Exception: ', ''));
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> _quickDemoDeliveryLogin() async {
    setState(() => loading = true);
    try {
      final result = await KisanApiService.instance.exploreWithoutLogin(
        role: 'delivery_partner',
        phone: '9876543212',
        name: 'Demo Delivery Partner',
      );
      if (!mounted) return;
      if (result['offline'] == true) {
        _snack('Exploring Delivery Partner Hub in sample preview (cloud server offline)', isError: false);
      }
      Navigator.pushAndRemoveUntil(
        context,
        MaterialPageRoute(builder: (_) => const DeliveryHomeScreen()),
        (route) => false,
      );
    } on KisanApiException catch (e) {
      _snack(e.message);
    } catch (_) {
      await KisanApiService.instance.startOfflineExploreSession(
        role: 'delivery_partner',
        phone: '9876543212',
        name: 'Demo Delivery Partner',
      );
      if (!mounted) return;
      Navigator.pushAndRemoveUntil(
        context,
        MaterialPageRoute(builder: (_) => const DeliveryHomeScreen()),
        (route) => false,
      );
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  void _snack(String msg, {bool isError = true}) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(msg),
        backgroundColor: isError ? Colors.redAccent : Colors.green.shade700,
        behavior: SnackBarBehavior.floating,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: background,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  IconButton(
                    onPressed: () => Navigator.pop(context),
                    icon: const Icon(Icons.arrow_back_ios_new_rounded, color: Colors.white),
                  ),
                  IconButton(
                    tooltip: 'Cloud Server URL',
                    onPressed: () => showKisanServerConfigDialog(context),
                    icon: const Icon(Icons.cloud_queue_rounded, color: Colors.white70),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Center(
                child: Container(
                  width: 80,
                  height: 80,
                  decoration: BoxDecoration(
                    color: yellow.withValues(alpha: 0.15),
                    shape: BoxShape.circle,
                    border: Border.all(color: yellow, width: 2),
                  ),
                  child: ClipOval(
                    child: Image.asset(
                      'assets/images/delivery_partner_truck.jpg',
                      width: 80,
                      height: 80,
                      fit: BoxFit.cover,
                      errorBuilder: (_, _, _) => const Icon(
                        Icons.local_shipping_rounded,
                        color: yellow,
                        size: 42,
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 18),
              Center(
                child: Text(
                  LanguageService.tr('kisanai_delivery', defaultText: 'KisanAI Delivery'),
                  style: GoogleFonts.outfit(
                    color: Colors.white,
                    fontSize: 28,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              Center(
                child: Text(
                  LanguageService.tr('connecting_farms_families', defaultText: 'Connecting Farms to Families'),
                  style: GoogleFonts.poppins(color: Colors.white54, fontSize: 13),
                ),
              ),
              const SizedBox(height: 28),

              // Toggle Tabs
              Container(
                padding: const EdgeInsets.all(4),
                decoration: BoxDecoration(
                  color: card,
                  borderRadius: BorderRadius.circular(14),
                  border: Border.all(color: Colors.white10),
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: GestureDetector(
                        onTap: () => setState(() => isLogin = true),
                        child: Container(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          decoration: BoxDecoration(
                            color: isLogin ? yellow : Colors.transparent,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          alignment: Alignment.center,
                          child: Text(
                            'Sign In',
                            style: TextStyle(
                              color: isLogin ? Colors.black : Colors.white70,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ),
                    ),
                    Expanded(
                      child: GestureDetector(
                        onTap: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => const DeliveryRegisterScreen(),
                            ),
                          );
                        },
                        child: Container(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          decoration: BoxDecoration(
                            color: !isLogin ? yellow : Colors.transparent,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          alignment: Alignment.center,
                          child: Text(
                            'Register',
                            style: TextStyle(
                              color: !isLogin ? Colors.black : Colors.white70,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 24),

              if (!isLogin) ...[
                _buildField(
                  controller: _nameController,
                  label: 'Full Name',
                  icon: Icons.person_rounded,
                  hint: 'e.g. Ravi Kumar',
                ),
                const SizedBox(height: 14),
                // Vehicle Type
                Text('Vehicle Type', style: GoogleFonts.poppins(color: Colors.white70, fontSize: 12)),
                const SizedBox(height: 6),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  decoration: BoxDecoration(
                    color: card,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: Colors.white12),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      value: selectedVehicleType,
                      dropdownColor: card,
                      isExpanded: true,
                      icon: const Icon(Icons.keyboard_arrow_down_rounded, color: yellow),
                      items: vehicleTypes.map((v) {
                        return DropdownMenuItem(
                          value: v,
                          child: Text(v, style: const TextStyle(color: Colors.white)),
                        );
                      }).toList(),
                      onChanged: (val) => setState(() => selectedVehicleType = val!),
                    ),
                  ),
                ),
                const SizedBox(height: 14),
                _buildField(
                  controller: _vehicleNumberController,
                  label: 'Vehicle Number',
                  icon: Icons.confirmation_number_rounded,
                  hint: 'e.g. TN 39 BK 2049',
                ),
                const SizedBox(height: 14),
                _buildField(
                  controller: _dlController,
                  label: 'Driving Licence Number',
                  icon: Icons.credit_card_rounded,
                  hint: 'e.g. TN39-2019-0048210',
                ),
                const SizedBox(height: 14),
                _buildField(
                  controller: _rcController,
                  label: 'Vehicle RC Number',
                  icon: Icons.description_outlined,
                  hint: 'e.g. RC-TN39-88120',
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: _buildField(
                        controller: _insuranceController,
                        label: 'Insurance Policy',
                        icon: Icons.verified_user_outlined,
                        hint: 'Optional ref',
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _buildField(
                        controller: _idLast4Controller,
                        label: 'Aadhaar Last 4',
                        icon: Icons.badge_outlined,
                        hint: '4 digits',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                Row(
                  children: [
                    Expanded(
                      child: _buildField(
                        controller: _capacityController,
                        label: 'Capacity (kg)',
                        icon: Icons.scale_rounded,
                        hint: '500',
                        keyboardType: TextInputType.number,
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: SwitchListTile(
                        dense: true,
                        contentPadding: EdgeInsets.zero,
                        title: Text('Cold Chain', style: GoogleFonts.poppins(color: Colors.white70, fontSize: 12)),
                        activeColor: yellow,
                        value: hasColdChain,
                        onChanged: (v) => setState(() => hasColdChain = v),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
              ],

              _buildField(
                controller: _phoneController,
                label: 'Phone Number',
                icon: Icons.phone_rounded,
                hint: '10-digit mobile number',
                keyboardType: TextInputType.phone,
              ),
              const SizedBox(height: 14),
              _buildField(
                controller: _passwordController,
                label: 'Password',
                icon: Icons.lock_rounded,
                hint: 'Enter your password',
                isPassword: true,
              ),
              const SizedBox(height: 30),

              // Submit Button
              SizedBox(
                width: double.infinity,
                height: 52,
                child: ElevatedButton(
                  onPressed: loading ? null : _submit,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: yellow,
                    foregroundColor: Colors.black,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                  ),
                  child: loading
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(color: Colors.black, strokeWidth: 2.5),
                        )
                      : Text(
                          isLogin ? 'Sign In as Delivery Partner' : 'Complete Registration',
                          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                        ),
                ),
              ),
              const SizedBox(height: 14),
              Center(
                child: TextButton.icon(
                  onPressed: loading ? null : _quickDemoDeliveryLogin,
                  icon: const Icon(
                    Icons.play_circle_outline_rounded,
                    color: yellow,
                    size: 18,
                  ),
                  label: const Text(
                    'Quick Demo / Explore without login',
                    style: TextStyle(
                      color: yellow,
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildField({
    required TextEditingController controller,
    required String label,
    required IconData icon,
    required String hint,
    bool isPassword = false,
    TextInputType keyboardType = TextInputType.text,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: GoogleFonts.poppins(color: Colors.white70, fontSize: 12)),
        const SizedBox(height: 6),
        Container(
          decoration: BoxDecoration(
            color: card,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(color: Colors.white12),
          ),
          child: TextField(
            controller: controller,
            obscureText: isPassword && hidePassword,
            keyboardType: keyboardType,
            style: const TextStyle(color: Colors.white),
            decoration: InputDecoration(
              hintText: hint,
              hintStyle: const TextStyle(color: Colors.white30, fontSize: 13),
              prefixIcon: Icon(icon, color: yellow, size: 20),
              suffixIcon: isPassword
                  ? IconButton(
                      icon: Icon(
                        hidePassword ? Icons.visibility_off_rounded : Icons.visibility_rounded,
                        color: Colors.white38,
                        size: 20,
                      ),
                      onPressed: () => setState(() => hidePassword = !hidePassword),
                    )
                  : null,
              border: InputBorder.none,
              contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
            ),
          ),
        ),
      ],
    );
  }
}
