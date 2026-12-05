import 'package:flutter/foundation.dart';
import 'kisan_api_service.dart';

class MandiPriceRecord {
  final String cropName;
  final String tamilName;
  final String hindiName;
  final String state;
  final String district;
  final String marketName;
  final double minPrice;
  final double maxPrice;
  final double modalPrice;
  final String unit;
  final DateTime date;
  final String lastUpdatedLabel;
  final double priceChangePercent;
  final String trend;
  final bool isSampleFallback;

  const MandiPriceRecord({
    required this.cropName,
    required this.tamilName,
    required this.hindiName,
    required this.state,
    required this.district,
    required this.marketName,
    required this.minPrice,
    required this.maxPrice,
    required this.modalPrice,
    this.unit = 'kg',
    required this.date,
    required this.lastUpdatedLabel,
    this.priceChangePercent = 0.0,
    this.trend = 'STABLE',
    this.isSampleFallback = false,
  });

  Map<String, dynamic> toMap() {
    return {
      'cropName': cropName,
      'tamilName': tamilName,
      'hindiName': hindiName,
      'state': state,
      'district': district,
      'marketName': marketName,
      'minPrice': minPrice,
      'maxPrice': maxPrice,
      'modalPrice': modalPrice,
      'unit': unit,
      'date': date.toIso8601String(),
      'lastUpdatedLabel': lastUpdatedLabel,
      'priceChangePercent': priceChangePercent,
      'trend': trend,
    };
  }
}

class MandiPriceService {
  static final Map<String, MandiPriceRecord> _cache = {};
  static DateTime? _lastFetchTime;

  static Future<MandiPriceRecord> getMandiPrice({
    required String cropName,
    String district = 'Coimbatore',
  }) async {
    final cacheKey = '${cropName.toLowerCase()}_${district.toLowerCase()}';
    if (_cache.containsKey(cacheKey) && _lastFetchTime != null) {
      if (DateTime.now().difference(_lastFetchTime!).inMinutes < 15) {
        return _cache[cacheKey]!;
      }
    }

    try {
      final crops = await KisanApiService.instance.getCrops();
      final match = crops.firstWhere(
        (c) => (c['name_en']?.toString().toLowerCase() ?? '') == cropName.toLowerCase() ||
            (c['name_en']?.toString().toLowerCase() ?? '').contains(cropName.toLowerCase()),
        orElse: () => crops.isNotEmpty ? crops.first : <String, dynamic>{},
      );
      if (match.isNotEmpty) {
        final modal = (match['base_mandi_price'] as num?)?.toDouble() ?? 28.0;
        final now = DateTime.now();
        final isSample = KisanApiService.instance.dataModeNotifier.value == 'sample';
        final rec = MandiPriceRecord(
          cropName: match['name_en']?.toString() ?? cropName,
          tamilName: match['name_ta']?.toString() ?? '',
          hindiName: match['name_hi']?.toString() ?? '',
          state: 'Tamil Nadu',
          district: district,
          marketName: '$district APMC Benchmark',
          minPrice: double.parse((modal * 0.85).toStringAsFixed(1)),
          maxPrice: double.parse((modal * 1.15).toStringAsFixed(1)),
          modalPrice: modal,
          unit: match['unit']?.toString() ?? 'kg',
          date: now,
          lastUpdatedLabel: isSample
              ? 'Sample Agmarknet Benchmark (${now.day}/${now.month}/${now.year})'
              : 'Synced Backend Benchmark (${now.day}/${now.month}/${now.year})',
          priceChangePercent: 2.1,
          trend: 'UP',
          isSampleFallback: isSample,
        );
        _cache[cacheKey] = rec;
        _lastFetchTime = now;
        return rec;
      }
    } catch (e) {
      debugPrint('[MandiPriceService] Backend fetch failed, using offline benchmark: $e');
    }

    final now = DateTime.now();
    return MandiPriceRecord(
      cropName: cropName,
      tamilName: cropName,
      hindiName: cropName,
      state: 'Tamil Nadu',
      district: district,
      marketName: '$district APMC (Offline Cache)',
      minPrice: 22.0,
      maxPrice: 34.0,
      modalPrice: 28.0,
      unit: 'kg',
      date: now,
      lastUpdatedLabel: 'Stale / Offline Cache (${now.day}/${now.month}/${now.year})',
      priceChangePercent: 0.0,
      trend: 'STABLE',
      isSampleFallback: true,
    );
  }

  static Stream<List<MandiPriceRecord>> streamMandiPrices({String district = 'Coimbatore'}) async* {
    try {
      final crops = await KisanApiService.instance.getCrops();
      final now = DateTime.now();
      yield crops.take(20).map((c) {
        final modal = (c['base_mandi_price'] as num?)?.toDouble() ?? 28.0;
        return MandiPriceRecord(
          cropName: c['name_en']?.toString() ?? '',
          tamilName: c['name_ta']?.toString() ?? '',
          hindiName: c['name_hi']?.toString() ?? '',
          state: 'Tamil Nadu',
          district: district,
          marketName: '$district APMC',
          minPrice: double.parse((modal * 0.85).toStringAsFixed(1)),
          maxPrice: double.parse((modal * 1.15).toStringAsFixed(1)),
          modalPrice: modal,
          unit: c['unit']?.toString() ?? 'kg',
          date: now,
          lastUpdatedLabel: 'KisanAI Shared Catalog',
        );
      }).toList();
    } catch (_) {
      yield [];
    }
  }
}
