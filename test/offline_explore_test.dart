import 'package:flutter_test/flutter_test.dart';
import 'package:sem7_project/constants/api_config.dart';
import 'package:sem7_project/services/offline_explore_store.dart';

void main() {
  group('Cloud Config & Offline Explore Store Tests', () {
    test('ApiConfig prioritizes single canonical cloud HTTPS URL with zero localhost defaults', () {
      ApiConfig.customBackendUrl = null;
      final urls = ApiConfig.candidateBackendUrls;
      expect(urls.first, 'https://kisanlinkai-backend.onrender.com');
      expect(urls.contains('https://kisanai-cloud-api.onrender.com'), isFalse);
      expect(urls.any((u) => u.contains('localhost') || u.contains('127.0.0.1') || u.contains('10.0.2.2')), isFalse);
    });

    test('OfflineExploreStore builds verified users for Farmer, Buyer, and Delivery Partner', () {
      for (final role in ['farmer', 'buyer', 'delivery_partner']) {
        final user = OfflineExploreStore.instance.buildSampleUser(role: role);
        expect(user['role'], role);
        expect(user['is_verified'], 1);
        expect(user['kyc_status'], 'APPROVED');
      }
    });

    test('OfflineExploreStore serves sample crops, listings, demands, orders, and wallet cleanly', () {
      final store = OfflineExploreStore.instance;
      final farmer = store.buildSampleUser(role: 'farmer');

      final crops = store.handleRequest('GET', '/api/v1/crops', currentUser: farmer) as List;
      expect(crops.isNotEmpty, isTrue);

      final listings = store.handleRequest('GET', '/api/v1/listings?farmer_id=demo_farmer_01', currentUser: farmer) as List;
      expect(listings.isNotEmpty, isTrue);

      final orders = store.handleRequest('GET', '/api/v1/orders', currentUser: farmer) as List;
      expect(orders.isNotEmpty, isTrue);

      final wallet = store.handleRequest('GET', '/api/v1/wallets/demo_farmer_01', currentUser: farmer) as Map;
      expect((wallet['balance'] as num) > 0, isTrue);
    });
  });
}
