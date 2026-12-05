import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../services/kisan_api_service.dart';
import '../services/language_service.dart';
import 'server_config_dialog.dart';

/// Prompts the user cleanly when the cloud server is unreachable during registration,
/// allowing Server URL configuration or an immediate retry — never faking local success.
Future<bool> showBackendUnreachableDialog(
  BuildContext context, {
  String? detail,
}) async {
  final api = KisanApiService.instance;
  final action = await showDialog<String>(
    context: context,
    barrierDismissible: true,
    builder: (ctx) => AlertDialog(
      backgroundColor: const Color(0xFF141E17),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: Color(0xFF7F1D1D)),
      ),
      title: Row(
        children: [
          const Icon(Icons.cloud_off_rounded, color: Color(0xFFF87171), size: 22),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              tr('server_unreachable_title'),
              style: GoogleFonts.poppins(
                color: Colors.white,
                fontWeight: FontWeight.w600,
                fontSize: 15.5,
              ),
            ),
          ),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            detail ?? 'Unable to reach ${api.currentBaseUrl}. Check connection or Server URL.',
            style: GoogleFonts.poppins(color: Colors.white70, fontSize: 12.5, height: 1.45),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(ctx, 'config'),
          child: Text(
            tr('configure_url_btn'),
            style: GoogleFonts.poppins(color: Colors.amberAccent, fontWeight: FontWeight.w500),
          ),
        ),
        ElevatedButton(
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF1B8E3E),
            foregroundColor: Colors.white,
          ),
          onPressed: () => Navigator.pop(ctx, 'retry'),
          child: Text(tr('retry_btn')),
        ),
      ],
    ),
  );

  if (action == 'config' && context.mounted) {
    await showKisanServerConfigDialog(context);
    return KisanApiService.instance.isBackendOnlineNotifier.value;
  }
  return action == 'retry';
}

/// Shows an unmistakable confirmation receipt ONLY after backend HTTP 200 creation,
/// displaying the real application_ref, pending KYC status, and OTP mode honestly.
Future<void> showRegistrationSuccessDialog(
  BuildContext context, {
  required Map<String, dynamic> response,
  Color accentColor = const Color(0xFF28B446),
}) async {
  final user = response['user'] is Map
      ? Map<String, dynamic>.from(response['user'] as Map)
      : <String, dynamic>{};
  final appRef = (response['application_ref'] ?? user['application_ref'] ?? '').toString();
  final kycStatus = (user['kyc_status'] ?? 'PENDING_VERIFICATION').toString();
  final phoneMethod = (response['phone_verification_method'] ?? 'unverified').toString();
  final dataMode = (response['data_mode'] ?? 'sample').toString();

  final phoneLabel = phoneMethod == 'sms'
      ? tr('phone_verified_sms_badge')
      : (phoneMethod == 'demo_otp'
          ? tr('phone_verified_demo_badge')
          : tr('phone_otp_pending_badge'));

  await showDialog<void>(
    context: context,
    barrierDismissible: false,
    builder: (ctx) => AlertDialog(
      backgroundColor: const Color(0xFF101912),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: BorderSide(color: accentColor.withValues(alpha: 0.45)),
      ),
      title: Row(
        children: [
          Container(
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: accentColor.withValues(alpha: 0.16),
              shape: BoxShape.circle,
            ),
            child: Icon(Icons.check_circle_rounded, color: accentColor, size: 22),
          ),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              tr('reg_success_title'),
              style: GoogleFonts.poppins(
                color: Colors.white,
                fontWeight: FontWeight.w700,
                fontSize: 15.5,
              ),
            ),
          ),
        ],
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (dataMode != 'real')
            Container(
              width: double.infinity,
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
              decoration: BoxDecoration(
                color: Colors.amber.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(8),
                border: Border.all(color: Colors.amber.withValues(alpha: 0.4)),
              ),
              child: Text(
                'DEMO / SAMPLE SERVER ENVIRONMENT',
                style: GoogleFonts.poppins(
                  color: Colors.amberAccent,
                  fontSize: 10.5,
                  fontWeight: FontWeight.w600,
                  letterSpacing: 0.4,
                ),
              ),
            ),
          _ReceiptRow(
            label: tr('reg_success_ref_label'),
            value: appRef.isEmpty ? 'SAVED' : appRef,
            highlightColor: accentColor,
          ),
          const SizedBox(height: 8),
          _ReceiptRow(
            label: tr('reg_success_status_label'),
            value: kycStatus.replaceAll('_', ' '),
          ),
          const SizedBox(height: 8),
          _ReceiptRow(
            label: tr('reg_success_phone_label'),
            value: phoneLabel,
          ),
          const SizedBox(height: 12),
          Text(
            tr('verification_pending_notice'),
            style: GoogleFonts.poppins(color: Colors.white70, fontSize: 11.5, height: 1.4),
          ),
        ],
      ),
      actions: [
        SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: accentColor,
              foregroundColor: accentColor.computeLuminance() > 0.5 ? Colors.black : Colors.white,
              padding: const EdgeInsets.symmetric(vertical: 12),
              shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
            ),
            onPressed: () => Navigator.pop(ctx),
            child: Text(
              tr('track_verification_btn'),
              style: GoogleFonts.poppins(fontWeight: FontWeight.w600, fontSize: 13),
            ),
          ),
        ),
      ],
    ),
  );
}

class _ReceiptRow extends StatelessWidget {
  final String label;
  final String value;
  final Color? highlightColor;

  const _ReceiptRow({
    required this.label,
    required this.value,
    this.highlightColor,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.04),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: Colors.white12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: GoogleFonts.poppins(color: Colors.white54, fontSize: 10.5),
          ),
          const SizedBox(height: 2),
          Text(
            value,
            style: GoogleFonts.poppins(
              color: highlightColor ?? Colors.white,
              fontWeight: FontWeight.w700,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }
}

/// Shared inline OTP card for Farmer, Buyer, and Delivery Partner registration screens.
/// Enforces real SMS OTP vs labeled Demo OTP, allows inline Check before Create Account,
/// and distinguishes verified method cleanly.
class RegistrationOtpBox extends StatefulWidget {
  final TextEditingController phoneController;
  final TextEditingController otpController;
  final String role;
  final Color accentColor;
  final Color surfaceColor;
  final Color borderColor;
  final void Function(String? verificationToken, String? method) onVerificationChanged;
  final void Function(String message, {required bool isError}) onFeedback;
  final VoidCallback? onRetrySubmit;

  const RegistrationOtpBox({
    super.key,
    required this.phoneController,
    required this.otpController,
    required this.role,
    required this.accentColor,
    required this.surfaceColor,
    required this.borderColor,
    required this.onVerificationChanged,
    required this.onFeedback,
    this.onRetrySubmit,
  });

  @override
  State<RegistrationOtpBox> createState() => _RegistrationOtpBoxState();
}

class _RegistrationOtpBoxState extends State<RegistrationOtpBox> {
  bool _sending = false;
  bool _verifying = false;
  bool _verified = false;
  String? _verifiedMethod;
  String? _devOtpHint;
  String? _lastVerifiedPhone;

  @override
  void initState() {
    super.initState();
    widget.phoneController.addListener(_onPhoneEdited);
    KisanApiService.instance.dataModeNotifier.addListener(_onModeChanged);
  }

  @override
  void dispose() {
    widget.phoneController.removeListener(_onPhoneEdited);
    KisanApiService.instance.dataModeNotifier.removeListener(_onModeChanged);
    super.dispose();
  }

  void _onModeChanged() {
    if (mounted) setState(() {});
  }

  void _onPhoneEdited() {
    final currentPhone = widget.phoneController.text.trim();
    if (_verified && currentPhone != _lastVerifiedPhone) {
      setState(() {
        _verified = false;
        _verifiedMethod = null;
      });
      widget.onVerificationChanged(null, null);
    }
  }

  Future<void> _sendOtp() async {
    final phone = widget.phoneController.text.trim();
    if (phone.length < 10) {
      widget.onFeedback(tr('enter_valid_phone'), isError: true);
      return;
    }
    setState(() => _sending = true);
    try {
      final res = await KisanApiService.instance.sendOtp(
        phone: phone,
        role: widget.role,
      );
      if (!mounted) return;
      setState(() {
        _devOtpHint = res['dev_otp']?.toString();
        _verified = false;
        _verifiedMethod = null;
      });
      widget.onVerificationChanged(null, null);
      widget.onFeedback(tr('otp_sent_msg'), isError: false);
    } on KisanApiException catch (e) {
      if (!mounted) return;
      if (e.isGatewayOrUnreachable) {
        final shouldRetry = await showBackendUnreachableDialog(context, detail: e.message);
        if (shouldRetry && mounted) {
          await _sendOtp();
        }
      } else {
        widget.onFeedback(e.message, isError: true);
      }
    } catch (_) {
      widget.onFeedback(tr('registration_failed_retry'), isError: true);
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  Future<void> _verifyOtp() async {
    final phone = widget.phoneController.text.trim();
    final otp = widget.otpController.text.trim();
    if (phone.length < 10) {
      widget.onFeedback(tr('enter_valid_phone'), isError: true);
      return;
    }
    if (otp.length < 4) {
      widget.onFeedback(tr('enter_valid_otp'), isError: true);
      return;
    }
    setState(() => _verifying = true);
    try {
      final res = await KisanApiService.instance.checkRegistrationOtp(
        phone: phone,
        otp: otp,
        role: widget.role,
      );
      if (!mounted) return;
      final token = res['otp_verification_token']?.toString();
      final method = res['verification_method']?.toString() ?? 'sms';
      setState(() {
        _verified = token != null && token.isNotEmpty;
        _verifiedMethod = method;
        _lastVerifiedPhone = phone;
      });
      widget.onVerificationChanged(token, method);
      widget.onFeedback(
        method == 'sms' ? tr('phone_verified_sms_badge') : tr('phone_verified_demo_badge'),
        isError: false,
      );
    } on KisanApiException catch (e) {
      if (!mounted) return;
      if (e.isGatewayOrUnreachable) {
        final shouldRetry = await showBackendUnreachableDialog(context, detail: e.message);
        if (shouldRetry && mounted) {
          await _verifyOtp();
        }
      } else {
        widget.onFeedback(e.message, isError: true);
      }
    } catch (_) {
      widget.onFeedback(tr('registration_failed_retry'), isError: true);
    } finally {
      if (mounted) setState(() => _verifying = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final isReal = KisanApiService.instance.isRealMode;
    final title = isReal ? tr('mandatory_sms_otp_title') : tr('demo_otp_verification_title');

    return Container(
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: widget.surfaceColor,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(
          color: _verified ? widget.accentColor : widget.borderColor,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  title,
                  style: GoogleFonts.poppins(
                    color: _verified ? widget.accentColor : Colors.white70,
                    fontSize: 11.5,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              if (_verified)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: widget.accentColor.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(Icons.verified_rounded, color: widget.accentColor, size: 13),
                      const SizedBox(width: 4),
                      Text(
                        _verifiedMethod == 'sms' ? 'SMS' : 'Demo',
                        style: GoogleFonts.poppins(
                          color: widget.accentColor,
                          fontSize: 10,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                  ),
                ),
            ],
          ),
          if (!isReal && _devOtpHint != null)
            Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text(
                'Demo OTP: $_devOtpHint (Sample Mode only)',
                style: TextStyle(color: widget.accentColor, fontSize: 11.5, fontWeight: FontWeight.w600),
              ),
            ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: TextFormField(
                  controller: widget.otpController,
                  keyboardType: TextInputType.number,
                  style: GoogleFonts.poppins(color: Colors.white, fontSize: 13),
                  decoration: InputDecoration(
                    hintText: tr('enter_otp'),
                    hintStyle: GoogleFonts.poppins(color: Colors.white38, fontSize: 12),
                    prefixIcon: Icon(Icons.sms_outlined, color: widget.accentColor, size: 18),
                    filled: true,
                    fillColor: Colors.black.withValues(alpha: 0.25),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: BorderSide(color: widget.borderColor),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: BorderSide(color: widget.accentColor),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 6),
              OutlinedButton(
                onPressed: _sending ? null : _sendOtp,
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: widget.accentColor),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                ),
                child: Text(
                  _sending ? '...' : tr('send_otp'),
                  style: TextStyle(color: widget.accentColor, fontSize: 11.5),
                ),
              ),
              const SizedBox(width: 6),
              ElevatedButton(
                onPressed: _verifying ? null : _verifyOtp,
                style: ElevatedButton.styleFrom(
                  backgroundColor: widget.accentColor,
                  foregroundColor: widget.accentColor.computeLuminance() > 0.5 ? Colors.black : Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 12),
                ),
                child: Text(
                  _verifying ? '...' : tr('verify_otp_btn'),
                  style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
          if (_verified)
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                _verifiedMethod == 'sms'
                    ? tr('phone_verified_sms_badge')
                    : tr('phone_verified_demo_badge'),
                style: GoogleFonts.poppins(
                  color: widget.accentColor,
                  fontSize: 11,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
        ],
      ),
    );
  }
}
