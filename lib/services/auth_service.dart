import 'package:firebase_auth/firebase_auth.dart';
import 'kisan_api_service.dart';

class AuthService {
  final KisanApiService _api = KisanApiService.instance;

  Future<void> sendOTP({
    required String phoneNumber,
    required Function(String verificationId) codeSent,
    required Function(FirebaseAuthException e) onError,
    String role = 'farmer',
  }) async {
    try {
      await _api.sendOtp(phone: phoneNumber, role: role);
      codeSent('kisan-backend-otp');
    } catch (e) {
      onError(FirebaseAuthException(code: 'otp-send-failed', message: e.toString()));
    }
  }

  Future<Map<String, dynamic>> verifyBackendOTP({
    required String phone,
    required String otp,
    required String role,
    String? name,
  }) async {
    return await _api.verifyOtp(phone: phone, otp: otp, role: role, name: name);
  }

  Future<void> logout() async {
    await _api.logout();
    try {
      await FirebaseAuth.instance.signOut();
    } catch (_) {}
  }

  bool get isLoggedIn => _api.isLoggedIn;
  String get currentUserId => _api.currentUserId;
}
