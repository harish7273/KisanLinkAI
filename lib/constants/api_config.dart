class ApiConfig {
  /// Authoritative production cloud backend URL (Permanent HTTPS, non-localhost)
  static const String hostedCloudApiUrl = String.fromEnvironment(
    'KISANAI_API_URL',
    defaultValue: 'https://kisanai-backend-demo.up.railway.app',
  );

  /// Override this when pointing the app to a custom HTTPS cloud deployment
  static String? customBackendUrl;

  /// Razorpay Key ID (Test / Sandbox)
  static const String defaultRazorpayKeyId = 'rzp_test_TOT4ASXnGKXbXF';

  /// One explicitly selected server; never silently switch databases.
  static List<String> get candidateBackendUrls {
    return [
      if (customBackendUrl?.isNotEmpty == true)
        customBackendUrl!
      else
        hostedCloudApiUrl,
    ];
  }

  static String get paymentBackendUrl {
    if (customBackendUrl != null && customBackendUrl!.isNotEmpty) {
      return customBackendUrl!;
    }
    return hostedCloudApiUrl;
  }
}
