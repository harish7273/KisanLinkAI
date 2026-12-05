import 'dart:async';
import 'package:flutter/foundation.dart';

import '../models/product_model.dart';
import 'kisan_api_service.dart';

class ProductService {
  final KisanApiService _api = KisanApiService.instance;
  static final StreamController<void> _refreshSignal = StreamController<void>.broadcast();

  static void notifyChanged() {
    if (!_refreshSignal.isClosed) _refreshSignal.add(null);
  }

  ProductModel _fromBackend(Map<String, dynamic> row) {
    final name = row['crop_name']?.toString() ?? row['variety']?.toString() ?? 'Crop';
    final assetImg = _resolveCropAsset(name);
    return ProductModel(
      id: row['id']?.toString() ?? '',
      farmerId: row['farmer_id']?.toString() ?? '',
      farmerName: row['farmer_name']?.toString() ?? 'Verified Farmer',
      name: row['variety'] != null && row['variety'].toString().isNotEmpty
          ? '$name (${row['variety']})'
          : name,
      category: row['crop_category']?.toString() ?? 'Vegetables',
      price: (row['price'] as num?)?.toDouble() ?? 0.0,
      quantity: ((row['quantity'] as num?)?.toDouble() ?? 0.0).round(),
      unit: row['unit']?.toString() ?? 'kg',
      location: row['location_name']?.toString() ?? row['district']?.toString() ?? 'Tamil Nadu',
      image: row['image_url']?.toString().isNotEmpty == true ? row['image_url'].toString() : assetImg,
      description: row['description']?.toString() ?? 'Direct verified farm harvest',
      available: row['is_available'] == 1 || row['status'] == 'AVAILABLE',
      createdAt: DateTime.tryParse(row['created_at']?.toString() ?? '') ?? DateTime.now(),
      marketPrice: (row['base_mandi_price'] as num?)?.toDouble(),
      suggestedPrice: (row['direct_price'] as num?)?.toDouble(),
      farmerPhone: row['farmer_phone']?.toString(),
      qualityGrade: row['quality_grade']?.toString() ?? 'Grade A',
      certificateId: row['certificate_id']?.toString() ?? row['lot_id']?.toString(),
      organic: true,
      quality: row['quality_grade']?.toString() ?? 'Grade A',
    );
  }

  String _resolveCropAsset(String cropName) {
    final lower = cropName.toLowerCase();
    if (lower.contains('tomato')) return 'assets/crops/tomato.png';
    if (lower.contains('onion')) return 'assets/crops/onion.png';
    if (lower.contains('potato')) return 'assets/crops/potato.png';
    if (lower.contains('banana')) return 'assets/crops/banana.png';
    return 'assets/crops/tomato.png';
  }

  Future<void> addProduct(ProductModel product) async {
    if (_api.currentUserId.isEmpty) {
      throw Exception('Please login as a farmer first.');
    }
    await _api.createListing(
      cropId: product.name.split(' (').first.trim(),
      quantity: product.quantity.toDouble(),
      price: product.price,
      unit: product.unit.isEmpty ? 'kg' : product.unit,
      locationId: 'loc_udumalpet',
      qualityGrade: product.qualityGrade ?? 'Grade A',
      description: product.description,
      certificateId: product.certificateId,
    );
    notifyChanged();
  }

  Future<void> updateListing(String listingId, Map<String, dynamic> fields) async {
    await _api.updateListing(listingId, fields);
    notifyChanged();
  }

  Future<void> deleteProduct(String productId) async {
    await _api.deleteListing(productId);
    notifyChanged();
  }

  Future<void> toggleAvailability(String productId, bool available) async {
    await _api.updateListing(productId, {'status': available ? 'AVAILABLE' : 'PAUSED'});
    notifyChanged();
  }

  Future<void> updateAvailability(String productId, bool available) async {
    await toggleAvailability(productId, available);
  }

  Stream<List<ProductModel>> getProducts() async* {
    yield await fetchAllProducts();
    await for (final _ in Stream.periodic(const Duration(seconds: 6)).asyncMap((_) => 1)) {
      try {
        yield await fetchAllProducts();
      } catch (e) {
        debugPrint('[ProductService] Poll error: $e');
      }
    }
  }

  Future<List<ProductModel>> fetchAllProducts({String? category}) async {
    final rows = await _api.listListings(includePaused: false);
    final list = rows.map(_fromBackend).toList();
    if (category != null && category.isNotEmpty && category != 'All') {
      return list.where((p) => p.category.toLowerCase().contains(category.toLowerCase())).toList();
    }
    return list;
  }

  Stream<List<ProductModel>> getFarmerProducts(String farmerId) async* {
    yield await fetchFarmerProducts(farmerId);
    await for (final _ in Stream.periodic(const Duration(seconds: 5))) {
      try {
        yield await fetchFarmerProducts(farmerId);
      } catch (_) {}
    }
  }

  Future<List<ProductModel>> fetchFarmerProducts(String farmerId) async {
    final targetId = farmerId.isNotEmpty ? farmerId : _api.currentUserId;
    if (targetId.isEmpty) return [];
    final rows = await _api.listListings(farmerId: targetId, includePaused: true);
    return rows.map(_fromBackend).toList();
  }

  Stream<List<ProductModel>> getCurrentFarmerProducts() {
    return getFarmerProducts(_api.currentUserId);
  }
}
