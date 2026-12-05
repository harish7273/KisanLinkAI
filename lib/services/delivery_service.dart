import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/delivery_partner_model.dart';
import '../models/order_model.dart';
import 'kisan_api_service.dart';
import 'tracking_service.dart';

class DeliveryService {
  DeliveryService._();
  static final DeliveryService instance = DeliveryService._();

  final KisanApiService _api = KisanApiService.instance;

  Future<void> setOnlineStatus({
    required String partnerId,
    required bool isOnline,
  }) async {
    await _api.updateProfile({'is_online': isOnline});
    if (isOnline) {
      await TrackingService.instance.startTracking(deliveryPartnerId: partnerId);
    } else {
      await TrackingService.instance.stopTracking(deliveryPartnerId: partnerId);
    }
  }

  Stream<List<OrderModel>> streamAvailableOrders() async* {
    yield await _fetchAvailable();
    await for (final _ in Stream.periodic(const Duration(seconds: 5))) {
      try {
        yield await _fetchAvailable();
      } catch (e) {
        debugPrint('[DeliveryService] Available poll error: $e');
      }
    }
  }

  Future<List<OrderModel>> _fetchAvailable() async {
    final rows = await _api.getAvailableDeliveries();
    return rows.map(OrderModel.fromBackendMap).toList();
  }

  Stream<List<OrderModel>> streamPartnerActiveOrders(String partnerId) async* {
    yield await _fetchPartnerActive(partnerId);
    await for (final _ in Stream.periodic(const Duration(seconds: 5))) {
      try {
        yield await _fetchPartnerActive(partnerId);
      } catch (_) {}
    }
  }

  Future<List<OrderModel>> _fetchPartnerActive(String partnerId) async {
    final rows = await _api.listOrders(partnerId: partnerId);
    return rows
        .map(OrderModel.fromBackendMap)
        .where((o) => o.orderStatus != 'Delivered' && o.orderStatus != 'Cancelled')
        .toList();
  }

  Stream<List<OrderModel>> streamPartnerCompletedOrders(String partnerId) async* {
    yield await _fetchPartnerCompleted(partnerId);
    await for (final _ in Stream.periodic(const Duration(seconds: 8))) {
      try {
        yield await _fetchPartnerCompleted(partnerId);
      } catch (_) {}
    }
  }

  Future<List<OrderModel>> _fetchPartnerCompleted(String partnerId) async {
    final rows = await _api.listOrders(partnerId: partnerId);
    return rows
        .map(OrderModel.fromBackendMap)
        .where((o) => o.orderStatus == 'Delivered')
        .toList();
  }

  Stream<OrderModel?> streamOrder(String orderId) async* {
    yield await _fetchSingleOrder(orderId);
    await for (final _ in Stream.periodic(const Duration(seconds: 4))) {
      try {
        yield await _fetchSingleOrder(orderId);
      } catch (_) {}
    }
  }

  Future<OrderModel?> _fetchSingleOrder(String orderId) async {
    try {
      final dossier = await _api.getOrderDossier(orderId);
      final orderMap = dossier['order'] as Map<String, dynamic>?;
      return orderMap != null ? OrderModel.fromBackendMap(orderMap) : null;
    } catch (_) {
      return null;
    }
  }

  Future<bool> acceptDelivery({
    required String orderId,
    required DeliveryPartnerModel partner,
  }) async {
    try {
      await _api.claimDelivery(orderId);
      await TrackingService.instance.startTracking(
        deliveryPartnerId: partner.uid,
        activeOrderId: orderId,
      );
      return true;
    } catch (e) {
      debugPrint('ACCEPT DELIVERY ERROR: $e');
      return false;
    }
  }

  Future<void> startPickup(String orderId) async {
    await _api.updateOrderStatus(orderId, 'READY_FOR_PICKUP', note: 'Driver heading to farm');
  }

  Future<void> markArrivedAtFarm(String orderId) async {
    await _api.updateOrderStatus(orderId, 'READY_FOR_PICKUP', note: 'Arrived at Farm Gate');
  }

  Future<void> confirmPickup(String orderId, {String? pickupOtp}) async {
    await _api.updateOrderStatus(
      orderId,
      'IN_TRANSIT',
      otp: pickupOtp,
      note: 'Picked up produce from farm gate',
    );
  }

  Future<void> startDelivery(String orderId) async {
    await _api.updateOrderStatus(orderId, 'IN_TRANSIT', note: 'Out for delivery to buyer');
  }

  Future<Map<String, dynamic>> verifyHandoverAndComplete({
    required String orderId,
    required String otp,
  }) async {
    return await _api.verifyHandoverOtp(orderId, otp);
  }

  Future<void> completeDelivery({
    required String orderId,
    required String partnerId,
    String? otp,
  }) async {
    if (otp != null && otp.isNotEmpty) {
      await _api.verifyHandoverOtp(orderId, otp);
    } else {
      await _api.updateOrderStatus(orderId, 'DELIVERED', note: 'Delivery confirmed');
    }
  }
}
