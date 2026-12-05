import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import '../constants/api_config.dart';
import '../constants/colors.dart';
import '../services/kisan_api_service.dart';

Future<void> showKisanServerConfigDialog(BuildContext context) async {
  final api = KisanApiService.instance;
  final currentUrl = api.currentBaseUrl;
  final ctrl = TextEditingController(text: currentUrl);
  bool testing = false;

  await showDialog(
    context: context,
    builder: (ctx) => StatefulBuilder(
      builder: (ctx, setModalState) {
        final online = api.isBackendOnlineNotifier.value;
        return AlertDialog(
          backgroundColor: const Color(0xFF0F1A12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(20),
            side: const BorderSide(color: Color(0xFF293A2E)),
          ),
          title: Row(
            children: [
              Icon(
                online ? Icons.cloud_done_rounded : Icons.cloud_off_rounded,
                color: online ? AppColors.secondary : Colors.orangeAccent,
                size: 22,
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Text(
                  'KisanAI Cloud Backend URL',
                  style: GoogleFonts.poppins(
                    color: Colors.white,
                    fontWeight: FontWeight.w600,
                    fontSize: 16,
                  ),
                ),
              ),
            ],
          ),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                online
                    ? 'Connected to live cloud server.'
                    : 'Enter your deployed HTTPS KisanAI backend URL (no localhost required).',
                style: GoogleFonts.poppins(color: Colors.white70, fontSize: 12),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: ctrl,
                style: GoogleFonts.poppins(color: Colors.white, fontSize: 13),
                decoration: InputDecoration(
                  hintText: ApiConfig.hostedCloudApiUrl,
                  hintStyle: GoogleFonts.poppins(color: Colors.white38, fontSize: 12),
                  filled: true,
                  fillColor: Colors.white.withValues(alpha: 0.06),
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: testing
                  ? null
                  : () async {
                      setModalState(() => testing = true);
                      final ok = await api.setCustomServerUrl('');
                      if (ctx.mounted) Navigator.pop(ctx);
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text(
                              ok
                                  ? 'Connected to Cloud Default (${api.currentBaseUrl})'
                                  : 'Cloud Default saved (${api.currentBaseUrl})',
                            ),
                            backgroundColor: ok ? AppColors.primary : Colors.orange.shade800,
                            behavior: SnackBarBehavior.floating,
                          ),
                        );
                      }
                    },
              child: Text(
                'Cloud Default',
                style: GoogleFonts.poppins(color: Colors.white70),
              ),
            ),
            ElevatedButton(
              style: ElevatedButton.styleFrom(backgroundColor: AppColors.primary),
              onPressed: testing
                  ? null
                  : () async {
                      setModalState(() => testing = true);
                      final ok = await api.setCustomServerUrl(ctrl.text.trim());
                      if (ctx.mounted) Navigator.pop(ctx);
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text(
                              ok
                                  ? 'Connected to ${api.currentBaseUrl}'
                                  : 'Saved ${api.currentBaseUrl} (server unreachable right now)',
                            ),
                            backgroundColor: ok ? AppColors.primary : Colors.orange.shade800,
                            behavior: SnackBarBehavior.floating,
                          ),
                        );
                      }
                    },
              child: testing
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(color: Colors.white, strokeWidth: 2),
                    )
                  : Text('Connect & Save', style: GoogleFonts.poppins(color: Colors.white)),
            ),
          ],
        );
      },
    ),
  );
  ctrl.dispose();
}
