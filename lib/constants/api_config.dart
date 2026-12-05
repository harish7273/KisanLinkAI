class ApiConfig {
  /// Authoritative production cloud backend URL (Permanent HTTPS, non-localhost)
  static const String hostedCloudApiUrl = String.fromEnvironment(
    'KISANAI_API_URL',
    defaultValue: 'https://kisanlinkai-backend.onrender.com',
  );

  /// Override this when pointing the app to a custom HTTPS cloud deployment
  static String? customBackendUrl;

  /// Razorpay Key ID (Test / Sandbox)
  static const String defaultRazorpayKeyId = 'rzp_test_TOT4ASXnGKXbXF';

  /// Cached working URL
  static String? _workingBackendUrl;

  /// Returns candidate cloud backend URLs in order of priority (single canonical URL unless overridden)
  static List<String> get candidateBackendUrls {
    final List<String> list = [];
    if (customBackendUrl != null && customBackendUrl!.isNotEmpty) {
      list.add(customBackendUrl!);
    }
    if (_workingBackendUrl != null &&
        _workingBackendUrl!.isNotEmpty &&
        !list.contains(_workingBackendUrl)) {
      list.add(_workingBackendUrl!);
    }
    if (!list.contains(hostedCloudApiUrl)) {
      list.add(hostedCloudApiUrl);
    }
    return list;
  }

  static String get paymentBackendUrl {
    if (_workingBackendUrl != null && _workingBackendUrl!.isNotEmpty) {
      return _workingBackendUrl!;
    }
    if (customBackendUrl != null && customBackendUrl!.isNotEmpty) {
      return customBackendUrl!;
    }
    return hostedCloudApiUrl;
  }

  static void setWorkingUrl(String url) {
    _workingBackendUrl = url.replaceAll(RegExp(r'/+$'), '');
  }
}
