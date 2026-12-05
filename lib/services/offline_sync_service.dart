import 'dart:async';
import 'dart:convert';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'kisan_api_service.dart';

class OfflineSyncService {
  static final OfflineSyncService instance = OfflineSyncService._internal();

  OfflineSyncService._internal() {
    _init();
  }

  static const String _queueKey = 'kisan_offline_queue_items_v2';
  static const String _lastSyncKey = 'kisan_last_sync_timestamp';

  final ValueNotifier<bool> isOnlineNotifier = ValueNotifier<bool>(true);
  final ValueNotifier<int> pendingCountNotifier = ValueNotifier<int>(0);
  final ValueNotifier<bool> isSyncingNotifier = ValueNotifier<bool>(false);
  final ValueNotifier<List<Map<String, dynamic>>> queueItemsNotifier =
      ValueNotifier<List<Map<String, dynamic>>>([]);

  StreamSubscription<List<ConnectivityResult>>? _connectivitySubscription;

  Future<void> _init() async {
    try {
      final results = await Connectivity().checkConnectivity();
      _updateConnectionStatus(results);
    } catch (e) {
      debugPrint('Error checking connectivity: $e');
    }

    _connectivitySubscription = Connectivity().onConnectivityChanged.listen((results) {
      _updateConnectionStatus(results);
      if (isOnlineNotifier.value) {
        syncPendingQueue();
      }
    });

    await refreshQueueCount();
  }

  bool isSimulatedOffline = false;

  void toggleSimulatedOffline(bool offline) {
    isSimulatedOffline = offline;
    if (offline) {
      isOnlineNotifier.value = false;
    } else {
      isOnlineNotifier.value = true;
      syncPendingQueue();
    }
  }

  void _updateConnectionStatus(List<ConnectivityResult> results) {
    if (isSimulatedOffline) return;
    final hasConnection = results.isNotEmpty && !results.contains(ConnectivityResult.none);
    isOnlineNotifier.value = hasConnection;
  }

  Future<int> refreshQueueCount() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getStringList(_queueKey) ?? [];
    final parsed = <Map<String, dynamic>>[];
    int pending = 0;
    for (final s in raw) {
      try {
        final item = jsonDecode(s) as Map<String, dynamic>;
        parsed.add(item);
        if (item['syncStatus'] != 'SYNCHRONIZED') pending++;
      } catch (_) {}
    }
    queueItemsNotifier.value = parsed;
    pendingCountNotifier.value = pending;
    return pending;
  }

  Future<String?> getLastSyncTime() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_lastSyncKey);
  }

  /// Queues a mutation locally (distinguishes LOCALLY_SAVED -> PENDING_SYNC -> SYNCHRONIZED / FAILED).
  Future<void> enqueueOfflineItem({
    required String collection,
    required Map<String, dynamic> data,
    String actionType = 'CREATE_LISTING',
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final queue = prefs.getStringList(_queueKey) ?? [];

    final mutId = 'mut_${DateTime.now().millisecondsSinceEpoch}_${queue.length}';
    final item = {
      'id': mutId,
      'collection': collection,
      'actionType': actionType,
      'userId': KisanApiService.instance.currentUserId,
      'data': data,
      'syncStatus': isOnlineNotifier.value && !isSimulatedOffline ? 'PENDING_SYNC' : 'LOCALLY_SAVED',
      'error': null,
      'queuedAt': DateTime.now().toIso8601String(),
    };

    queue.add(jsonEncode(item));
    await prefs.setStringList(_queueKey, queue);
    await refreshQueueCount();

    if (isOnlineNotifier.value && !isSimulatedOffline) {
      await syncPendingQueue();
    }
  }

  /// Flushes pending items cleanly to the shared KisanAI backend with idempotency keys.
  Future<bool> syncPendingQueue() async {
    if (isSyncingNotifier.value || isSimulatedOffline) return false;
    isSyncingNotifier.value = true;

    try {
      final prefs = await SharedPreferences.getInstance();
      final rawQueue = prefs.getStringList(_queueKey) ?? [];
      if (rawQueue.isEmpty) {
        isSyncingNotifier.value = false;
        return true;
      }

      final parsed = rawQueue
          .map((e) => jsonDecode(e) as Map<String, dynamic>)
          .toList();

      final pendingItems = parsed.where((it) => it['syncStatus'] != 'SYNCHRONIZED').toList();
      if (pendingItems.isEmpty) {
        isSyncingNotifier.value = false;
        return true;
      }

      final batchPayload = pendingItems.map((it) {
        return {
          'client_mutation_id': it['id'],
          'user_id': (it['userId']?.toString().isNotEmpty == true)
              ? it['userId']
              : KisanApiService.instance.currentUserId,
          'action_type': it['actionType'] ?? (it['collection'] == 'products' ? 'CREATE_LISTING' : 'CREATE_DEMAND'),
          'payload': it['data'],
        };
      }).toList();

      final results = await KisanApiService.instance.sendOfflineBatch(batchPayload);
      final Map<String, Map<String, dynamic>> resultById = {
        for (final r in results) r['client_mutation_id'].toString(): r,
      };

      bool allOk = true;
      for (final item in parsed) {
        final r = resultById[item['id']];
        if (r == null) continue;
        final st = r['status']?.toString() ?? '';
        if (st == 'SYNCED' || st == 'ALREADY_SYNCED') {
          item['syncStatus'] = 'SYNCHRONIZED';
          item['serverEntityId'] = r['server_entity_id'];
          item['error'] = null;
        } else {
          item['syncStatus'] = 'FAILED';
          item['error'] = r['error']?.toString() ?? 'Sync failed';
          allOk = false;
        }
      }

      await prefs.setStringList(_queueKey, parsed.map(jsonEncode).toList());
      await prefs.setString(_lastSyncKey, DateTime.now().toIso8601String());
      await refreshQueueCount();

      isSyncingNotifier.value = false;
      return allOk;
    } catch (e) {
      debugPrint('[OfflineSync] Sync error: $e');
      isSyncingNotifier.value = false;
      return false;
    }
  }

  Future<void> clearSyncedHistory() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getStringList(_queueKey) ?? [];
    final remaining = raw.where((s) {
      try {
        final m = jsonDecode(s) as Map<String, dynamic>;
        return m['syncStatus'] != 'SYNCHRONIZED';
      } catch (_) {
        return false;
      }
    }).toList();
    await prefs.setStringList(_queueKey, remaining);
    await refreshQueueCount();
  }

  void dispose() {
    _connectivitySubscription?.cancel();
  }
}
