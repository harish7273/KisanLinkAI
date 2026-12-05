import 'package:flutter/foundation.dart';
import 'kisan_api_service.dart';

class PoolStop {
  final String farmerName;
  final String location;
  final String crop;
  final double quantityKg;
  final String status;
  final String time;

  const PoolStop({
    required this.farmerName,
    required this.location,
    required this.crop,
    required this.quantityKg,
    required this.status,
    required this.time,
  });

  factory PoolStop.fromMap(Map<String, dynamic> map) => PoolStop(
        farmerName: map['farmer_name']?.toString() ?? map['farmerName']?.toString() ?? 'Farmer',
        location: map['pickup_location']?.toString() ?? map['location']?.toString() ?? 'Regional Hub',
        crop: map['crop_name']?.toString() ?? map['crop']?.toString() ?? 'Produce',
        quantityKg: (map['quantity_kg'] as num?)?.toDouble() ?? (map['quantityKg'] as num?)?.toDouble() ?? 0.0,
        status: map['status']?.toString() ?? 'BOOKED',
        time: map['created_at']?.toString().substring(11, 16) ?? 'Scheduled',
      );
}

class PoolCorridor {
  final String corridorId;
  final String name;
  final String highway;
  final String vehicleType;
  final double maxCapacityKg;
  final double currentLoadKg;
  final String departureTime;
  final String destination;
  final double soloFreightCostPerKg;
  final double pooledFreightCostPerKg;
  final List<PoolStop> stops;

  const PoolCorridor({
    required this.corridorId,
    required this.name,
    required this.highway,
    required this.vehicleType,
    required this.maxCapacityKg,
    required this.currentLoadKg,
    required this.departureTime,
    required this.destination,
    this.soloFreightCostPerKg = 6.0,
    this.pooledFreightCostPerKg = 1.8,
    required this.stops,
  });

  double get utilizationPercentage =>
      maxCapacityKg > 0 ? (currentLoadKg / maxCapacityKg * 100).clamp(0.0, 100.0) : 0.0;

  double calculateSavings(double farmerKg) {
    final soloCost = farmerKg * soloFreightCostPerKg;
    final pooledCost = farmerKg * pooledFreightCostPerKg;
    return (soloCost - pooledCost).clamp(0.0, double.infinity);
  }
}

class KisanPoolService {
  static Future<List<PoolCorridor>> fetchActiveCorridors() async {
    try {
      final rows = await KisanApiService.instance.listPools();
      return rows.map((p) {
        final rawStops = (p['stops'] as List?) ?? [];
        return PoolCorridor(
          corridorId: p['id']?.toString() ?? '',
          name: p['corridor_name']?.toString() ?? 'Regional Pool',
          highway: p['highway']?.toString() ?? 'NH Corridor',
          vehicleType: '${p['vehicle_type']} (${p['vehicle_number']})',
          maxCapacityKg: (p['max_capacity_kg'] as num?)?.toDouble() ?? 2000.0,
          currentLoadKg: (p['current_load_kg'] as num?)?.toDouble() ?? 0.0,
          departureTime: p['departure_time']?.toString() ?? 'Today',
          destination: p['destination']?.toString() ?? 'Wholesale Hub',
          soloFreightCostPerKg: (p['solo_cost_per_kg'] as num?)?.toDouble() ?? 6.0,
          pooledFreightCostPerKg: (p['pooled_cost_per_kg'] as num?)?.toDouble() ?? 1.8,
          stops: rawStops.map((s) => PoolStop.fromMap(Map<String, dynamic>.from(s as Map))).toList(),
        );
      }).toList();
    } catch (e) {
      debugPrint('[KisanPoolService] Error fetching pools: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>> bookPoolSlot({
    required String poolId,
    required String cropName,
    required double quantityKg,
    required String pickupLocation,
  }) async {
    return await KisanApiService.instance.joinPool(
      poolId,
      cropName: cropName,
      quantityKg: quantityKg,
      pickupLocation: pickupLocation,
    );
  }

  static List<PoolCorridor> getActiveCorridors({
    String? currentFarmerName,
    String? currentLocation,
    String? currentCrop,
    double? currentQtyKg,
  }) =>
      [];
}
