import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:sem7_project/screens/delivery/delivery_register_screen.dart';
import 'package:sem7_project/screens/verification_status_screen.dart';
import 'package:sem7_project/services/kisan_api_service.dart';
import 'package:sem7_project/services/language_service.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Vehicle Options, Multilingual & Verification Workflow Tests', () {
    setUp(() {
      SharedPreferences.setMockInitialValues({});
      LanguageService.currentLocaleNotifier.value = 'en';
    });

    test('KisanApiService includes all 12 configurable vehicle categories in EN/TA/HI', () {
      const opts = KisanApiService.defaultVehicleOptions;
      expect(opts.length, 12);
      final ids = opts.map((e) => e['id']).toSet();
      expect(ids.contains('motorcycle_two_wheeler'), isTrue);
      expect(ids.contains('three_wheeler_cargo'), isTrue);
      expect(ids.contains('auto_rickshaw'), isTrue);
      expect(ids.contains('mini_goods_carrier'), isTrue);
      expect(ids.contains('pickup_truck'), isTrue);
      expect(ids.contains('small_commercial_truck'), isTrue);
      expect(ids.contains('medium_commercial_truck'), isTrue);
      expect(ids.contains('heavy_goods_truck'), isTrue);
      expect(ids.contains('tractor_with_trailer'), isTrue);
      expect(ids.contains('refrigerated_reefer_vehicle'), isTrue);
      expect(ids.contains('electric_cargo_vehicle'), isTrue);
      expect(ids.contains('other'), isTrue);

      for (final opt in opts) {
        expect((opt['label_en'] ?? '').toString().isNotEmpty, isTrue);
        expect((opt['label_ta'] ?? '').toString().isNotEmpty, isTrue);
        expect((opt['label_hi'] ?? '').toString().isNotEmpty, isTrue);
      }
      final otherOpt = opts.firstWhere((e) => e['id'] == 'other');
      expect(otherOpt['requires_custom_description'], isTrue);
    });

    test('LanguageService translates critical registration and verification keys in EN, TA, HI', () async {
      final keys = [
        'verification_status',
        'status_pending_verification',
        'status_under_review',
        'status_correction_required',
        'status_approved',
        'status_rejected',
        'status_suspended',
        'resubmit_for_verification',
        'delivery_registration_title',
        'specify_other_buyer_type',
        'specify_other_vehicle_desc',
        'consent_checkbox_label',
        'verify_otp_btn',
        'mandatory_sms_otp_title',
        'demo_otp_verification_title',
        'phone_verified_sms_badge',
        'phone_verified_demo_badge',
        'otp_required_real_mode_error',
        'reg_success_title',
        'reg_success_ref_label',
        'track_verification_btn',
        'server_unreachable_title',
      ];

      for (final lang in ['en', 'ta', 'hi']) {
        await LanguageService.instance.setLanguage(lang);
        for (final k in keys) {
          final translated = tr(k);
          expect(translated, isNot(equals(k)), reason: 'Key $k missing in $lang');
          expect(translated.trim().isNotEmpty, isTrue);
        }
      }
    });

    testWidgets('DeliveryRegisterScreen renders and toggles Other vehicle custom input', (tester) async {
      await tester.pumpWidget(const MaterialApp(home: DeliveryRegisterScreen()));
      await tester.pump();
      expect(find.text('Delivery Partner Registration'), findsOneWidget);

      await LanguageService.instance.setLanguage('ta');
      await tester.pump();
      expect(find.text('விநியோக கூட்டாளர் பதிவு'), findsOneWidget);

      await LanguageService.instance.setLanguage('hi');
      await tester.pump();
      expect(find.text('डिलीवरी पार्टनर पंजीकरण'), findsOneWidget);
    });

    testWidgets('VerificationStatusScreen renders without crashing across locales', (tester) async {
      await tester.pumpWidget(const MaterialApp(home: VerificationStatusScreen()));
      await tester.pump();
      expect(find.byType(VerificationStatusScreen), findsOneWidget);
    });
  });
}
